"""
Lazarus Engine - blueprint generation core.

`proposal_engine` produces prose: 58 questions answered in the client's own
language, meant for a human to read and approve. That document cannot be built
from. This module turns it into a machine-readable object-oriented design model
- layers, modules, classes, attributes, relationships, and for every method a
full contract in the sense Alan Dennis calls a "method specification":
description, inputs, output, exceptions, pre/postconditions, side effects and
the other methods it calls.

The hard constraint is the API quota. One enormous "describe the whole system"
call is the obvious design and the wrong one: it exhausts its token budget
mid-object, returns unparseable JSON, and loses everything. So the work is cut
into many small units, each of which is one narrow call whose answer is small
enough to come back intact, and each of which is checkpointed to disk the
moment it succeeds. A run that dies at unit 47 resumes at unit 47.

    Stage 1  CONTEXT      the whole proposal is distilled once into a compact
                          design context. Every later prompt carries that
                          instead of 32KB of prose.
    Stage 2  ARCHITECTURE layers and modules. Small, and everything hangs off it.
    Stage 3  INVENTORY    per module: class names, stereotypes, enums. Names
                          only - a cheap skeleton to make later calls narrow.
    Stage 4  CLASS        per class: attributes, relationships, method stubs.
    Stage 5  METHODS      per batch of 5 methods: the full contract.
    Stage 6  TABLES       per batch of 4 entity classes: the physical schema.
    Stage 7  UI / API     screens once, endpoints per module.
    Stage 8  USE CASES    per batch of 3 capabilities, steps bound to real methods.
    Stage 9  VALIDATE     local, deterministic, free. Every type, call, handler
                          and foreign key must resolve to something that exists.
    Stage 10 REPAIR       only the units validation flagged, with the reason
                          attached. Fails closed: status never becomes "ok"
                          just because the repair pass ran.

All prose in the output is English regardless of the proposal's language, so
the model stays a stable input for a code generator.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

from . import paths
from .lib import (AIError, PLACEHOLDERS, STATS, ask_json, atomic_write,
                   contains)
from .proposal_engine import _Stopped, iter_items, normalize_text

BLUEPRINT_PATH = paths.artifact("blueprint.json")
BLANK_PATH = paths.template("blueprint_blank.json")

# Lower than the proposal engine's 6: a blueprint run makes an order of
# magnitude more calls, so it hits rate limits far more easily.
MAX_WORKERS = int(os.environ.get("LAZARUS_BP_WORKERS", "3"))

METHOD_BATCH = int(os.environ.get("LAZARUS_BP_METHOD_BATCH", "5"))
TABLE_BATCH = int(os.environ.get("LAZARUS_BP_TABLE_BATCH", "4"))
USECASE_BATCH = int(os.environ.get("LAZARUS_BP_USECASE_BATCH", "3"))
MAX_REPAIR_ROUNDS = int(os.environ.get("LAZARUS_BP_REPAIR_ROUNDS", "2"))

# A unit that has failed this many times is almost never a rate limit any more -
# it is a prompt the model cannot answer. Retrying it on every resume would burn
# quota forever, so it is skipped until --retry-failed asks for it explicitly.
MAX_UNIT_ATTEMPTS = int(os.environ.get("LAZARUS_BP_UNIT_ATTEMPTS", "2"))

# A free-tier quota does not clear in a moment - it clears tomorrow. Once this
# many units in a row have been refused, every further call is a guaranteed
# waste of five retries, so the run stops and waits for the quota instead of
# marching through the backlog collecting identical 429s.
QUOTA_WALL = int(os.environ.get("LAZARUS_BP_QUOTA_WALL", "3"))

_QUOTA_MARKS = ("429", "rate limit", "ratelimit", "usagelimit",
                "quota", "too many requests")


class BudgetSkipped(AIError):
    """
    A unit that never reached the API because the wall was already up.

    It is an AIError so every existing quota handling keeps working, and it
    is its own type so the completion loop can tell "skipped before any call"
    apart from "refused after real retries": only the first gets its charge
    refunded -- the second genuinely spent the attempt.
    """


def _is_quota_error(exc: object) -> bool:
    """
    True when a failure is the API refusing to serve, not a bad prompt.

    The distinction is the whole difference between a unit worth retrying and
    a unit worth giving up on. A malformed reply says the prompt is bad and
    should count against the unit; a 429 says nothing about the unit at all,
    and counting it would write off perfectly good work as hopeless.
    """
    text = str(exc).lower()
    return any(mark in text for mark in _QUOTA_MARKS)

_SYSTEM = (
    "You are a senior software architect producing a precise object-oriented "
    "design model. Reply with one JSON object only, no prose, no code fences. "
    "Your first character is { and your last character is }. Do not reason in "
    "the open before answering - think inside the JSON fields themselves. "
    "All text you write is English."
)

# The free model reasons in plain text before it answers, and that reasoning
# comes out of the same token budget as the JSON. A ceiling that only fits the
# answer produces a reply truncated mid-object, which is unparseable and costs
# three requests before ask_json gives up. Tokens are cheap here; calls are not.
_TOKENS = {
    "context": 5000,
    "architecture": 5000,
    "inventory": 4000,
    "class": 5000,
    "methods": 8000,
    "tables": 8000,
    "ui": 6000,
    "api": 6000,
    "usecases": 6000,
}


# ══════════════════════════════════════════════════════════════════════
#  Storage and checkpointing
# ══════════════════════════════════════════════════════════════════════


def blank_blueprint() -> dict:
    with open(BLANK_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_blueprint(path: str = BLUEPRINT_PATH) -> dict:
    """Load an in-progress blueprint, falling back to the blank template."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return blank_blueprint()

    if not isinstance(data, dict) or "progress" not in data:
        return blank_blueprint()

    # Fill in anything a newer schema added, so an old checkpoint still loads.
    template = blank_blueprint()
    for key, value in template.items():
        data.setdefault(key, value)
    progress = data["progress"]
    progress.setdefault("completed", [])
    progress.setdefault("failed", {})
    progress.setdefault("calls_used", 0)

    # Checkpoints written by older code counted rate-limit refusals against the
    # unit, which permanently wrote off units that were merely waiting on the
    # quota. Reclassify those so they are retried in full instead.
    for record in progress["failed"].values():
        if not isinstance(record, dict) or record.get("transient"):
            continue
        if _is_quota_error(record.get("reason", "")):
            record["transient"] = True
            record["attempts"] = 0
    return data


def save_blueprint(data: dict, path: str = BLUEPRINT_PATH) -> None:
    data["progress"]["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    atomic_write(path, json.dumps(data, indent=2, ensure_ascii=False))


def is_done(data: dict, unit: str) -> bool:
    return unit in data["progress"]["completed"]


def mark_done(data: dict, unit: str) -> None:
    if unit not in data["progress"]["completed"]:
        data["progress"]["completed"].append(unit)
    data["progress"]["failed"].pop(unit, None)


def mark_failed(data: dict, unit: str, reason: str, *, transient: bool = False) -> None:
    """
    Record why a unit did not build.

    `transient` means the API refused to serve rather than the prompt being
    unanswerable, so the attempt counter is deliberately left alone: the unit
    is retried in full on the next run instead of being written off.
    """
    record = data["progress"]["failed"].get(unit) or {}
    if not isinstance(record, dict):
        record = {}
    attempts = int(record.get("attempts", 0))
    data["progress"]["failed"][unit] = {
        "reason": str(reason)[:200],
        "attempts": attempts if transient else attempts + 1,
        "transient": bool(transient),
    }


def attempts_on(data: dict, unit: str) -> int:
    record = data["progress"]["failed"].get(unit)
    return int(record.get("attempts", 0)) if isinstance(record, dict) else 0


def forget(data: dict, unit: str) -> None:
    """Drop a unit from the completed set so it will be rebuilt."""
    if unit in data["progress"]["completed"]:
        data["progress"]["completed"].remove(unit)


def exhausted_units(data: dict) -> dict[str, str]:
    """
    Units the engine has given up on, and why -- `{unit: reason}`.

    `remaining_units` counts these, because they genuinely are not built. But
    a plain resume will not touch them: `_run_units` skips anything at
    `MAX_UNIT_ATTEMPTS`. Nothing exposed that difference, so a caller looking
    only at the count saw "1 unit remains", resumed, and got "1 unit remains"
    again with no call made and nothing to explain it.
    """
    out = {}
    for unit, record in (data["progress"].get("failed") or {}).items():
        if not isinstance(record, dict):
            continue
        if int(record.get("attempts", 0)) >= MAX_UNIT_ATTEMPTS:
            out[unit] = str(record.get("reason", "") or "unknown")
    return out


def clear_attempts(data: dict) -> int:
    """
    Let written-off units be tried again. Returns how many were cleared.

    The programmatic equivalent of `--retry-failed`, for callers that have no
    command line: the web session uses it so that answering the same word twice
    means "try harder" rather than replaying a no-op forever.
    """
    cleared = 0
    for unit, record in list((data["progress"].get("failed") or {}).items()):
        if not isinstance(record, dict):
            continue
        if int(record.get("attempts", 0)) >= MAX_UNIT_ATTEMPTS:
            record["attempts"] = 0
            cleared += 1
    return cleared


# ══════════════════════════════════════════════════════════════════════
#  Budget
# ══════════════════════════════════════════════════════════════════════


class Budget:
    """
    Caps how many model calls a single run may spend.

    When the cap is reached the run stops cleanly rather than erroring: the
    checkpoint on disk stays valid and the next run picks up where this one
    left off. That is the whole point - a quota-limited API should cost you
    time, never work already paid for.

    `spent` counts this run only, because that is what the cap applies to.
    `total` adds what earlier runs already spent, which is the number worth
    writing to the checkpoint - otherwise every resume would report the
    lifetime cost of the blueprint as whatever the last run happened to use.
    """

    def __init__(self, max_calls: int | None = None, spent_before: int = 0):
        self.max_calls = max_calls
        self.spent = 0
        self.spent_before = max(0, int(spent_before))
        self.blocked = 0
        self.quota_hits = 0
        self._lock = threading.Lock()

    @property
    def total(self) -> int:
        """Calls spent on this blueprint across every run so far."""
        return self.spent_before + self.spent

    def take(self) -> bool:
        with self._lock:
            if self.max_calls is not None and self.spent >= self.max_calls:
                self.blocked += 1
                return False
            self.spent += 1
            return True

    def refund(self, calls: int = 1) -> None:
        """
        Give back the charge of a call that never reached the API.

        Charges happen when a unit is submitted, not when its reply lands, so
        a unit the quota wall skips would otherwise stay on the bill: the user
        reads `calls_used` as what the build cost, and a skipped unit is not
        work the build paid for. (Probe: 6 real calls billed as 20.)
        """
        with self._lock:
            self.spent = max(0, self.spent - max(0, int(calls)))

    def hit_quota(self) -> None:
        """Record one call the API refused outright."""
        with self._lock:
            self.quota_hits += 1

    def clear_quota(self) -> None:
        """A call got through, so whatever refusals came before were a blip."""
        with self._lock:
            self.quota_hits = 0

    @property
    def walled(self) -> bool:
        """The API is refusing every call; spending more of them is pointless."""
        return self.quota_hits >= QUOTA_WALL

    @property
    def exhausted(self) -> bool:
        return self.blocked > 0


# ══════════════════════════════════════════════════════════════════════
#  Small helpers
# ══════════════════════════════════════════════════════════════════════


def _clean(value, limit: int = 400) -> str:
    return normalize_text(str(value or ""))[:limit]


def _as_list(value) -> list:
    if isinstance(value, list):
        return value
    if value in (None, ""):
        return []
    return [value]


def _str_list(value, limit: int = 200) -> list[str]:
    return [_clean(v, limit) for v in _as_list(value) if _clean(v, limit)]


_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _ident(value) -> str:
    """Return `value` if it is a usable identifier, else an empty string."""
    text = str(value or "").strip()
    return text if _IDENT.match(text) else ""


def _batches(items: list, size: int) -> list[list]:
    """Deterministic batching - repair relies on reproducing the same split."""
    size = max(1, size)
    return [items[i : i + size] for i in range(0, len(items), size)]


def classes_of(data: dict) -> list[dict]:
    return data.get("classes") or []


def class_by_id(data: dict, class_id: str) -> dict | None:
    for entry in classes_of(data):
        if entry.get("id") == class_id:
            return entry
    return None


def entity_classes(data: dict) -> list[dict]:
    return [c for c in classes_of(data) if c.get("stereotype") == "entity"]


def all_method_ids(data: dict) -> set[str]:
    out = set()
    for entry in classes_of(data):
        for method in entry.get("methods") or []:
            name = method.get("name")
            if name:
                out.add(f'{entry["id"]}.{name}')
    return out


def _method_batches(entry: dict) -> list[list[dict]]:
    return _batches(entry.get("methods") or [], METHOD_BATCH)


def _table_batches(data: dict) -> list[list[dict]]:
    return _batches(entity_classes(data), TABLE_BATCH)


def _usecase_batches(data: dict) -> list[list[dict]]:
    caps = (data.get("design_context") or {}).get("capabilities") or []
    return _batches(caps, USECASE_BATCH)


def unit_for_method(data: dict, class_id: str, method_name: str) -> str:
    entry = class_by_id(data, class_id)
    if entry:
        for index, batch in enumerate(_method_batches(entry)):
            if any(m.get("name") == method_name for m in batch):
                return f"methods:{class_id}:{index}"
    return f"class:{class_id}"


def unit_for_table(data: dict, table_name: str) -> str:
    owner = None
    for table in (data.get("data_model") or {}).get("tables") or []:
        if table.get("name") == table_name:
            owner = table.get("maps_to_class")
            break
    if owner:
        for index, batch in enumerate(_table_batches(data)):
            if any(entry["id"] == owner for entry in batch):
                return f"tables:{index}"
    return "tables:0"


def unit_for_usecase(data: dict, use_case_id: str) -> str:
    capability = None
    for use_case in data.get("use_cases") or []:
        if use_case.get("id") == use_case_id:
            capability = use_case.get("capability")
            break
    if capability:
        for index, batch in enumerate(_usecase_batches(data)):
            if any(c.get("id") == capability for c in batch):
                return f"usecases:{index}"
    return "usecases:0"


# ══════════════════════════════════════════════════════════════════════
#  Prompt building blocks
# ══════════════════════════════════════════════════════════════════════


def _context_block(data: dict) -> str:
    return json.dumps(data.get("design_context") or {}, ensure_ascii=False, indent=2)


def _architecture_block(data: dict) -> str:
    architecture = data.get("architecture") or {}
    lines = [f'style: {architecture.get("style")}']
    for layer in architecture.get("layers") or []:
        lines.append(f'layer {layer.get("id")}: {_clean(layer.get("responsibility"), 110)}')
    for module in architecture.get("modules") or []:
        lines.append(f'module {module.get("id")}: {_clean(module.get("responsibility"), 110)}')
    return "\n".join(lines)


def _class_roster(data: dict, limit: int = 90) -> str:
    """Every class name in one line each, so calls stay consistent with reality."""
    rows = [
        f'{c["id"]} [{c.get("stereotype")}, {c.get("module")}] {_clean(c.get("purpose"), limit)}'
        for c in classes_of(data)
    ]
    return "\n".join(rows) or "(none yet)"


def _enum_roster(data: dict) -> str:
    rows = [
        f'{e.get("id")}: ' + ", ".join(v.get("name", "") for v in e.get("values") or [])
        for e in data.get("enums") or []
    ]
    return "\n".join(rows) or "(none)"


def _method_roster(data: dict) -> str:
    rows = []
    for entry in classes_of(data):
        names = [m.get("name") for m in entry.get("methods") or [] if m.get("name")]
        if names:
            rows.append(f'{entry["id"]}: ' + ", ".join(names))
    return "\n".join(rows) or "(none yet)"


def _notes_block(notes: str) -> str:
    if not notes:
        return ""
    return (
        "\n\nThe previous version of this unit was REJECTED by validation. "
        "Fix exactly these problems and change nothing else:\n"
        f"{notes}\n"
    )


_TYPE_RULE = (
    "Every type must be one of: a class id from the roster above, an enum id, "
    "or a primitive from this exact list - string, int, float, decimal, bool, "
    "datetime, date, time, uuid, json, bytes, void. Containers are written "
    "list<T> and map<K,V>. Never invent a type that is not on the roster."
)


# ══════════════════════════════════════════════════════════════════════
#  Unit driver
# ══════════════════════════════════════════════════════════════════════


def _run_units(
    data: dict,
    units: list[tuple[str, object]],
    worker,
    apply_result,
    budget: Budget,
    path: str,
    progress=None,
    label: str = "",
    retry_failed: bool = False,
    should_stop: Callable[[], bool] | None = None,
) -> int:
    """
    Run a batch of independent work units.

    `worker(payload)` runs in a pool thread and may raise AIError.
    `apply_result` runs on the caller's thread, and that single-writer
    arrangement is what keeps `data` coherent without a lock: the pool
    threads only read, and each unit reads slices disjoint from whatever is
    being applied at that moment. It is not the GIL doing the protecting.
    Every successful unit is checkpointed immediately, so an interrupt costs
    at most one unit of work.

`should_stop`, when given, is polled before each unit is submitted. A stop
request keeps every unit that already finished -- each one is checkpointed
-- and never submits another call: units still queued, submitted but not
yet started, are cancelled, so a stop lands within one wave of workers.
The caller resumes by running the same stage again.
    """
    pending, exhausted = [], []
    for key, payload in units:
        if is_done(data, key):
            continue
        if not retry_failed and attempts_on(data, key) >= MAX_UNIT_ATTEMPTS:
            exhausted.append(key)
            continue
        pending.append((key, payload))

    if progress and exhausted:
        progress(f"      skipping {len(exhausted)} unit(s) that keep failing "
                 f"(--retry-failed to try again)")
    if not pending:
        return 0

    done = 0
    failures = 0
    stalled = 0  # units the quota wall swallowed; reported once, not once each

    def guarded(payload):
        # Once the wall is up every call returns the same 429 after five
        # retries. Failing here costs nothing and keeps the run short; the
        # completion loop refunds the charge taken at submit.
        if budget.walled:
            raise BudgetSkipped("skipped: the API is rate limiting")
        # The pool can start a queued unit between a stop request and the
        # cancel sweep; this check is what makes the stop airtight rather
        # than probabilistic. The charge is returned by the completion loop.
        if stopped():
            raise _Stopped()
        return worker(payload)

    def stopped() -> bool:
        return bool(should_stop and should_stop())

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = {}
        for key, payload in pending:
            if stopped():
                break
            if not budget.take():
                break
            futures[pool.submit(guarded, payload)] = (key, payload)

        if stopped():
            # Units charged at submit but not yet started would burn calls
            # for a run the user has already abandoned: cancel them and give
            # their charges back.
            for future in futures:
                if future.cancel():
                    budget.refund()

        for future in as_completed(futures):
            if future.cancelled():
                continue
            if stopped():
                # A stop that arrived while calls were in flight keeps every
                # unit already finished and cancels the ones still queued.
                for f in futures:
                    if f.cancel():
                        budget.refund()
            key, payload = futures[future]
            try:
                result = future.result()
            except _Stopped:
                # The guard refused real work after a stop; nothing was
                # called and this unit is neither done nor failed -- a rerun
                # picks it up exactly as if it were new.
                budget.refund()
                continue
            except BudgetSkipped:
                # Skipped before any call was made: the submit-time charge
                # comes back off the bill, the attempt counter stays at zero
                # and a later run retries the unit as if it were new.
                budget.refund()
                stalled += 1
                mark_failed(data, key, "skipped: the API is rate limiting",
                            transient=True)
                continue
            except AIError as exc:
                failures += 1
                if _is_quota_error(exc):
                    # Not this unit's fault, so its attempt counter is untouched
                    # and a later run will retry it exactly as if it were new.
                    if budget.walled:
                        stalled += 1
                    else:
                        budget.hit_quota()
                        if progress:
                            progress(f"      {key}: rate limited - {exc}")
                    mark_failed(data, key, str(exc), transient=True)
                else:
                    budget.clear_quota()
                    mark_failed(data, key, str(exc))
                    if progress:
                        progress(f"      {key}: failed - {exc}")
                continue

            try:
                apply_result(data, payload, result)
            except (KeyError, TypeError, ValueError) as exc:
                budget.clear_quota()
                mark_failed(data, key, f"unusable reply: {exc}")
                failures += 1
                if progress:
                    progress(f"      {key}: unusable reply - {exc}")
                continue

            budget.clear_quota()
            mark_done(data, key)
            data["progress"]["calls_used"] = budget.total
            save_blueprint(data, path)
            done += 1

    if stalled and progress:
        progress(f"      {stalled} more unit(s) left untouched - waiting on the "
                 f"quota, not retried")

    if failures:
        # Persist the attempt counters even when nothing succeeded, so the next
        # run knows which units are hopeless rather than retrying them blindly.
        data["progress"]["calls_used"] = budget.total
        save_blueprint(data, path)

    if stopped() and progress:
        progress(f"      stopped by request - {done}/{len(pending)} done, "
                 f"rerun to finish the rest")

    if progress and label:
        progress(f"      {label}: {done}/{len(pending)}")
    return done


# ══════════════════════════════════════════════════════════════════════
#  Stage 1 - design context
# ══════════════════════════════════════════════════════════════════════

_CONTEXT_SHAPE = """{
  "project_name": "...",
  "project_type": "...",
  "one_liner": "one sentence",
  "stack": {"frontend": "...", "backend": "...", "database": "...", "hosting": "..."},
  "actors": [{"id": "visitor", "name": "Visitor", "description": "..."}],
  "capabilities": [{"id": "cap1", "actor": "visitor", "statement": "verb phrase, one thing the actor can do", "source_ids": ["fr2"]}],
  "entity_hints": ["NounInEnglish"],
  "page_hints": ["Home"],
  "integrations": ["service name"],
  "nfr": {"response_time": "...", "concurrent_users": "...", "uptime": "...", "security": "..."},
  "out_of_scope": ["..."]
}"""


def _proposal_digest(proposal: dict, per_answer: int = 260) -> str:
    rows = []
    for section, item in iter_items(proposal):
        answer = str(item.get("answer") or "").strip()
        if answer:
            rows.append(f'[{section}] {item["id"]}: {answer[:per_answer]}')
    return "\n".join(rows)


def build_context(proposal: dict, notes: str = "") -> dict:
    brief = proposal.get("project_brief") or {}
    prompt = f"""Below is an approved software project proposal, written for a
human client. Distil it into a compact design context that an architect will
use to derive classes, a database schema and use cases.

BRIEF (may be empty - if so, derive these facts from the answers):
{json.dumps(brief, ensure_ascii=False, indent=2) if brief else "(missing)"}

PROPOSAL ANSWERS:
{_proposal_digest(proposal)}

Rules:
- Write everything in English even though the proposal may be in another language.
- "capabilities" is the most important field: one entry per distinct thing an
  actor can do. Aim for 10-20. Each is a short verb phrase. These become use cases.
- "entity_hints" are English singular nouns that look like persistent data.
- Every "stack" slot must name one concrete technology, never a list.
- "out_of_scope" must repeat what the proposal excluded, so nothing downstream
  designs a feature the client already declined.
{_notes_block(notes)}
Return ONLY this JSON:
{_CONTEXT_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.25, max_tokens=_TOKENS["context"])
    if not isinstance(raw, dict):
        raise AIError("design context was not a JSON object")

    stack = raw.get("stack") if isinstance(raw.get("stack"), dict) else {}
    context = {
        "project_name": _clean(raw.get("project_name") or brief.get("project_name"), 120)
        or "Untitled Project",
        "project_type": _clean(raw.get("project_type") or brief.get("project_type"), 60),
        "one_liner": _clean(raw.get("one_liner"), 300),
        "stack": {k: _clean(v, 80) for k, v in stack.items()},
        "actors": [],
        "capabilities": [],
        "entity_hints": _str_list(raw.get("entity_hints"), 60),
        "page_hints": _str_list(raw.get("page_hints"), 60),
        "integrations": _str_list(raw.get("integrations"), 80),
        "nfr": raw.get("nfr") if isinstance(raw.get("nfr"), dict) else {},
        "out_of_scope": _str_list(raw.get("out_of_scope"), 120),
    }

    for index, actor in enumerate(_as_list(raw.get("actors")), 1):
        if not isinstance(actor, dict):
            continue
        context["actors"].append(
            {
                "id": _clean(actor.get("id") or f"actor{index}", 40),
                "name": _clean(actor.get("name"), 60),
                "description": _clean(actor.get("description"), 200),
            }
        )

    known_actors = {a["id"] for a in context["actors"]}
    for index, capability in enumerate(_as_list(raw.get("capabilities")), 1):
        if not isinstance(capability, dict):
            continue
        statement = _clean(capability.get("statement"), 200)
        if not statement:
            continue
        actor = _clean(capability.get("actor"), 40)
        context["capabilities"].append(
            {
                "id": _clean(capability.get("id") or f"cap{index}", 40),
                "actor": actor if actor in known_actors else (
                    context["actors"][0]["id"] if context["actors"] else "user"
                ),
                "statement": statement,
                "source_ids": _str_list(capability.get("source_ids"), 20),
            }
        )

    if not context["capabilities"]:
        raise AIError("design context contained no capabilities")
    return context


# ══════════════════════════════════════════════════════════════════════
#  Stage 2 - architecture
# ══════════════════════════════════════════════════════════════════════

_ARCH_SHAPE = """{
  "style": "e.g. layered monolith",
  "layers": [{"id": "presentation", "name": "Presentation", "responsibility": "...", "depends_on": ["application"]}],
  "modules": [{"id": "m_auth", "name": "Authentication", "responsibility": "...", "layer_span": ["presentation", "application", "data"], "depends_on": ["m_core"]}]
}"""


def build_architecture(data: dict, notes: str = "") -> dict:
    prompt = f"""Design the architecture for this system.

DESIGN CONTEXT:
{_context_block(data)}

Rules:
- Use 3 to 5 layers. Layer ids are lowercase single words.
- Use 3 to 7 modules, each a cohesive slice of the product's capabilities.
  Module ids start with "m_". Every capability in the context must plausibly
  belong to exactly one module.
- "depends_on" must only reference ids you defined here, and must not contain
  cycles. A lower layer never depends on a higher one.
- Choose a style that actually fits the stack in the context, not the most
  fashionable one.
{_notes_block(notes)}
Return ONLY this JSON:
{_ARCH_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.25, max_tokens=_TOKENS["architecture"])
    if not isinstance(raw, dict):
        raise AIError("architecture was not a JSON object")

    layers = []
    for layer in _as_list(raw.get("layers")):
        if not isinstance(layer, dict):
            continue
        layer_id = _clean(layer.get("id"), 40).lower().replace(" ", "_")
        if layer_id:
            layers.append(
                {
                    "id": layer_id,
                    "name": _clean(layer.get("name"), 60) or layer_id.title(),
                    "responsibility": _clean(layer.get("responsibility"), 300),
                    "depends_on": _str_list(layer.get("depends_on"), 40),
                }
            )

    modules = []
    for module in _as_list(raw.get("modules")):
        if not isinstance(module, dict):
            continue
        module_id = _clean(module.get("id"), 40).lower().replace(" ", "_")
        if module_id:
            modules.append(
                {
                    "id": module_id,
                    "name": _clean(module.get("name"), 60) or module_id,
                    "responsibility": _clean(module.get("responsibility"), 300),
                    "layer_span": _str_list(module.get("layer_span"), 40),
                    "depends_on": _str_list(module.get("depends_on"), 40),
                }
            )

    if not layers or not modules:
        raise AIError("architecture had no layers or no modules")
    return {"style": _clean(raw.get("style"), 80) or "layered", "layers": layers, "modules": modules}


# ══════════════════════════════════════════════════════════════════════
#  Stage 3 - class inventory, one call per module
# ══════════════════════════════════════════════════════════════════════

_INVENTORY_SHAPE = """{
  "classes": [{"name": "User", "stereotype": "entity", "layer": "application", "purpose": "one sentence"}],
  "enums": [{"name": "UserRole", "description": "...", "values": [{"name": "ADMIN", "description": "..."}]}]
}"""

_STEREOTYPES = {
    "entity", "service", "repository", "controller", "dto", "value_object", "util",
}


def build_inventory(data: dict, module: dict, notes: str = "") -> dict:
    layer_ids = [layer["id"] for layer in data["architecture"]["layers"]]
    prompt = f"""Name the classes that belong to ONE module. Do not design them
yet - names, stereotypes and one-line purposes only.

DESIGN CONTEXT:
{_context_block(data)}

ARCHITECTURE:
{_architecture_block(data)}

THE MODULE YOU ARE FILLING: {module["id"]} - {module.get("name")}
Its responsibility: {_clean(module.get("responsibility"), 300)}

Classes already named in other modules (never duplicate these):
{_class_roster(data)}

Rules:
- 3 to 8 classes. Class names are English PascalCase singular nouns.
- "stereotype" is exactly one of: {", ".join(sorted(_STEREOTYPES))}.
- "layer" is exactly one of: {", ".join(layer_ids)}.
- Every persistent noun this module owns needs an "entity" class. Behaviour that
  spans entities belongs in a "service". Database access belongs in a
  "repository". HTTP handling belongs in a "controller".
- Only declare an enum for a genuinely closed set of values. Enum names are
  PascalCase, member names UPPER_SNAKE_CASE.
- Do not invent classes for anything listed in out_of_scope.
{_notes_block(notes)}
Return ONLY this JSON:
{_INVENTORY_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.3, max_tokens=_TOKENS["inventory"])
    if not isinstance(raw, dict):
        raise AIError("inventory was not a JSON object")

    valid_layers = set(layer_ids)
    classes = []
    for entry in _as_list(raw.get("classes")):
        if not isinstance(entry, dict):
            continue
        name = _ident(entry.get("name"))
        if not name:
            continue
        stereotype = _clean(entry.get("stereotype"), 30).lower()
        layer = _clean(entry.get("layer"), 30).lower()
        classes.append(
            {
                "id": name,
                "name": name,
                "module": module["id"],
                "layer": layer if layer in valid_layers else layer_ids[-1],
                "stereotype": stereotype if stereotype in _STEREOTYPES else "service",
                "purpose": _clean(entry.get("purpose"), 300),
                "extends": None,
                "implements": [],
                "attributes": [],
                "relationships": [],
                "methods": [],
            }
        )

    enums = []
    for entry in _as_list(raw.get("enums")):
        if not isinstance(entry, dict):
            continue
        name = _ident(entry.get("name"))
        if not name:
            continue
        values = []
        for value in _as_list(entry.get("values")):
            if isinstance(value, dict) and _ident(value.get("name")):
                values.append(
                    {
                        "name": _ident(value.get("name")),
                        "description": _clean(value.get("description"), 200),
                    }
                )
            elif _ident(value):
                values.append({"name": _ident(value), "description": ""})
        if values:
            enums.append(
                {
                    "id": name,
                    "name": name,
                    "module": module["id"],
                    "description": _clean(entry.get("description"), 250),
                    "values": values,
                }
            )

    if not classes:
        raise AIError(f'module {module["id"]} produced no classes')
    return {"classes": classes, "enums": enums}


def _apply_inventory(data: dict, module: dict, result: dict) -> None:
    known = {c["id"] for c in classes_of(data)}
    for entry in result["classes"]:
        if entry["id"] not in known:
            data["classes"].append(entry)
            known.add(entry["id"])

    known_enums = {e["id"] for e in data["enums"]}
    for entry in result["enums"]:
        if entry["id"] not in known_enums:
            data["enums"].append(entry)
            known_enums.add(entry["id"])


# ══════════════════════════════════════════════════════════════════════
#  Stage 4 - class detail, one call per class
# ══════════════════════════════════════════════════════════════════════

_CLASS_SHAPE = """{
  "extends": null,
  "implements": [],
  "attributes": [{"name": "email", "type": "string", "visibility": "private", "description": "...", "nullable": false, "default": null, "constraints": ["unique"]}],
  "relationships": [{"kind": "composition", "target": "Profile", "multiplicity": "1..1", "description": "..."}],
  "methods": [{"name": "register", "summary": "one line saying what it does"}]
}"""

_VISIBILITY = {"public", "private", "protected", "internal"}
_REL_KINDS = {"association", "aggregation", "composition", "dependency", "inheritance"}


def build_class_detail(data: dict, class_id: str, notes: str = "") -> dict:
    entry = class_by_id(data, class_id)
    if entry is None:
        raise AIError(f"unknown class {class_id}")

    prompt = f"""Design ONE class in detail: its data and the names of its
methods. Do not write method contracts yet.

DESIGN CONTEXT:
{_context_block(data)}

ALL CLASSES IN THE SYSTEM (reference these, never invent new ones):
{_class_roster(data)}

ENUMS:
{_enum_roster(data)}

THE CLASS YOU ARE DESIGNING: {entry["id"]}
Stereotype: {entry.get("stereotype")}   Module: {entry.get("module")}   Layer: {entry.get("layer")}
Purpose: {_clean(entry.get("purpose"), 300)}

Rules:
- {_TYPE_RULE}
- Attribute names are camelCase. 3 to 12 attributes for an entity; a service or
  controller usually has only its injected collaborators.
- Every entity needs an "id" attribute plus createdAt, and updatedAt if it is
  ever edited.
- "relationships" kind is one of: {", ".join(sorted(_REL_KINDS))}. "target" must
  be a class id from the roster. Leave the list empty rather than inventing one.
- "extends" is null unless a real parent exists on the roster.
- 3 to 10 methods. Method names are camelCase verbs. Include the methods this
  class's stereotype implies: a repository needs findById/save/delete, a
  controller needs one handler per endpoint it owns.
- Every method summary is one line. The full contract comes later.
{_notes_block(notes)}
Return ONLY this JSON:
{_CLASS_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.3, max_tokens=_TOKENS["class"])
    if not isinstance(raw, dict):
        raise AIError(f"class {class_id} detail was not a JSON object")

    attributes = []
    for attribute in _as_list(raw.get("attributes")):
        if not isinstance(attribute, dict):
            continue
        name = _ident(attribute.get("name"))
        if not name:
            continue
        visibility = _clean(attribute.get("visibility"), 20).lower()
        attributes.append(
            {
                "name": name,
                "type": _clean(attribute.get("type"), 80) or "string",
                "visibility": visibility if visibility in _VISIBILITY else "private",
                "description": _clean(attribute.get("description"), 300),
                "nullable": bool(attribute.get("nullable")),
                "default": attribute.get("default"),
                "constraints": _str_list(attribute.get("constraints"), 80),
            }
        )

    relationships = []
    for relationship in _as_list(raw.get("relationships")):
        if not isinstance(relationship, dict):
            continue
        target = _ident(relationship.get("target"))
        if not target:
            continue
        kind = _clean(relationship.get("kind"), 30).lower()
        relationships.append(
            {
                "kind": kind if kind in _REL_KINDS else "association",
                "target": target,
                "multiplicity": _clean(relationship.get("multiplicity"), 20) or "1..1",
                "description": _clean(relationship.get("description"), 250),
            }
        )

    methods = []
    seen = set()
    for method in _as_list(raw.get("methods")):
        if isinstance(method, dict):
            name, summary = _ident(method.get("name")), _clean(method.get("summary"), 250)
        else:
            name, summary = _ident(method), ""
        if name and name not in seen:
            seen.add(name)
            methods.append({"name": name, "summary": summary})

    if not methods:
        raise AIError(f"class {class_id} produced no methods")

    return {
        "extends": _ident(raw.get("extends")) or None,
        "implements": [_ident(x) for x in _as_list(raw.get("implements")) if _ident(x)],
        "attributes": attributes,
        "relationships": relationships,
        "methods": methods,
    }


def _apply_class_detail(data: dict, class_id: str, detail: dict) -> None:
    """
    Merge detail into a class, preserving method contracts already paid for.

    On a repair pass this runs a second time. Rebuilding the method list from
    scratch would throw away every contract stage 5 generated, so methods that
    survive under the same name keep everything they already have.
    """
    entry = class_by_id(data, class_id)
    if entry is None:
        raise KeyError(f"unknown class {class_id}")

    existing = {m["name"]: m for m in entry.get("methods") or [] if m.get("name")}
    merged = []
    for stub in detail["methods"]:
        previous = existing.get(stub["name"])
        if previous and previous.get("inputs") is not None:
            if stub["summary"]:
                previous["summary"] = stub["summary"]
            merged.append(previous)
        else:
            merged.append(dict(stub))

    entry["extends"] = detail["extends"]
    entry["implements"] = detail["implements"]
    entry["attributes"] = detail["attributes"]
    entry["relationships"] = detail["relationships"]
    entry["methods"] = merged


# ══════════════════════════════════════════════════════════════════════
#  Stage 5 - method contracts, batched
# ══════════════════════════════════════════════════════════════════════

_METHOD_SHAPE = """{
  "methods": [{
    "name": "register",
    "visibility": "public",
    "is_static": false,
    "description": "what it does, two sentences at most",
    "inputs": [{"name": "email", "type": "string", "description": "...", "required": true, "default": null}],
    "output": {"type": "User", "description": "what comes back"},
    "raises": [{"type": "DuplicateEmailError", "when": "..."}],
    "preconditions": ["..."],
    "postconditions": ["..."],
    "side_effects": ["INSERT into users"],
    "calls": ["UserRepository.save"]
  }]
}"""


def build_methods(data: dict, class_id: str, batch: list[dict], notes: str = "") -> dict:
    entry = class_by_id(data, class_id)
    if entry is None:
        raise AIError(f"unknown class {class_id}")

    wanted = "\n".join(f'- {m["name"]}: {_clean(m.get("summary"), 200)}' for m in batch)
    attributes = "\n".join(
        f'- {a["name"]}: {a["type"]} - {_clean(a.get("description"), 100)}'
        for a in entry.get("attributes") or []
    ) or "(none)"

    prompt = f"""Write the full contract for {len(batch)} methods of one class.

DESIGN CONTEXT:
{_context_block(data)}

ALL CLASSES:
{_class_roster(data, 60)}

ENUMS:
{_enum_roster(data)}

METHODS THAT EXIST ELSEWHERE (the only things "calls" may reference):
{_method_roster(data)}

THE CLASS: {entry["id"]} ({entry.get("stereotype")}) - {_clean(entry.get("purpose"), 200)}
Its attributes:
{attributes}

WRITE CONTRACTS FOR EXACTLY THESE METHODS, no others:
{wanted}

Rules:
- {_TYPE_RULE}
- A method that returns nothing has output type "void" and still needs a
  description of its effect.
- "calls" lists other methods this one invokes, written Class.method, and every
  entry must appear in the roster above. Use an empty list rather than guessing.
- "preconditions" are what must already be true when the method is entered.
  "postconditions" are what is guaranteed true when it returns normally.
- "side_effects" name concrete effects: rows written, emails sent, files stored.
  A pure method has an empty list.
- "raises" covers real failure modes. Exception type names are PascalCase and
  end in Error.
- Be specific. No placeholder wording, no "depends on requirements".
{_notes_block(notes)}
Return ONLY this JSON:
{_METHOD_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.3, max_tokens=_TOKENS["methods"])
    if not isinstance(raw, dict):
        raise AIError(f"method batch for {class_id} was not a JSON object")

    wanted_names = {m["name"] for m in batch}
    contracts = {}
    for method in _as_list(raw.get("methods")):
        if not isinstance(method, dict):
            continue
        name = _ident(method.get("name"))
        if name not in wanted_names:
            continue

        inputs = []
        for parameter in _as_list(method.get("inputs")):
            if not isinstance(parameter, dict) or not _ident(parameter.get("name")):
                continue
            inputs.append(
                {
                    "name": _ident(parameter.get("name")),
                    "type": _clean(parameter.get("type"), 80) or "string",
                    "description": _clean(parameter.get("description"), 300),
                    "required": bool(parameter.get("required", True)),
                    "default": parameter.get("default"),
                }
            )

        output = method.get("output")
        if not isinstance(output, dict):
            output = {"type": "void", "description": ""}

        raises = []
        for failure in _as_list(method.get("raises")):
            if isinstance(failure, dict) and _clean(failure.get("type"), 60):
                raises.append(
                    {
                        "type": _clean(failure.get("type"), 60),
                        "when": _clean(failure.get("when"), 250),
                    }
                )

        visibility = _clean(method.get("visibility"), 20).lower()
        contracts[name] = {
            "id": f"{class_id}.{name}",
            "name": name,
            "visibility": visibility if visibility in _VISIBILITY else "public",
            "is_static": bool(method.get("is_static")),
            "summary": "",
            "description": _clean(method.get("description"), 700),
            "inputs": inputs,
            "output": {
                "type": _clean(output.get("type"), 80) or "void",
                "description": _clean(output.get("description"), 300),
            },
            "raises": raises,
            "preconditions": _str_list(method.get("preconditions"), 250),
            "postconditions": _str_list(method.get("postconditions"), 250),
            "side_effects": _str_list(method.get("side_effects"), 250),
            "calls": _str_list(method.get("calls"), 120),
        }

    if not contracts:
        raise AIError(f"no usable contracts for {class_id}")
    return contracts


def _apply_methods(data: dict, class_id: str, contracts: dict) -> None:
    entry = class_by_id(data, class_id)
    if entry is None:
        raise KeyError(f"unknown class {class_id}")
    for index, method in enumerate(entry["methods"]):
        contract = contracts.get(method.get("name"))
        if contract:
            contract["summary"] = method.get("summary", "")
            entry["methods"][index] = contract


# ══════════════════════════════════════════════════════════════════════
#  Stage 6 - physical data model
# ══════════════════════════════════════════════════════════════════════

_TABLE_SHAPE = """{
  "tables": [{
    "name": "users",
    "maps_to_class": "User",
    "description": "...",
    "columns": [{"name": "id", "sql_type": "BIGSERIAL", "nullable": false, "primary_key": true, "unique": false, "default": null, "description": "..."}],
    "foreign_keys": [{"column": "profile_id", "references": "profiles.id", "on_delete": "CASCADE"}],
    "indexes": [{"name": "idx_users_email", "columns": ["email"], "unique": true}],
    "validations": ["email matches RFC 5322"]
  }]
}"""


def build_tables(data: dict, batch: list[dict], notes: str = "") -> dict:
    database = (data["design_context"].get("stack") or {}).get("database") or "PostgreSQL"
    described = []
    for entry in batch:
        attributes = "\n".join(
            f'    {a["name"]}: {a["type"]}'
            + (" nullable" if a.get("nullable") else "")
            + (f' [{", ".join(a["constraints"])}]' if a.get("constraints") else "")
            for a in entry.get("attributes") or []
        )
        relationships = "\n".join(
            f'    {r["kind"]} -> {r["target"]} ({r["multiplicity"]})'
            for r in entry.get("relationships") or []
        )
        described.append(
            f'{entry["id"]}: {_clean(entry.get("purpose"), 150)}\n'
            f"  attributes:\n{attributes or '    (none)'}\n"
            f"  relationships:\n{relationships or '    (none)'}"
        )

    prompt = f"""Map these classes onto physical {database} tables.

TARGET DATABASE: {database}

ALL ENTITY CLASSES IN THE SYSTEM (for resolving foreign keys):
{", ".join(c["id"] for c in entity_classes(data))}

ENUMS:
{_enum_roster(data)}

CLASSES TO MAP (produce exactly one table for each):
{chr(10).join(described)}

Rules:
- Table names are snake_case plural. Column names are snake_case.
- Use real {database} types, not generic ones.
- Every table has a primary key. Every foreign key column ends in _id and its
  "references" is written table.column pointing at a table that exists or will
  exist for one of the entity classes listed above.
- "on_delete" is one of CASCADE, RESTRICT, SET NULL.
- Index anything that will be filtered or joined on, and every unique business
  key such as an email or slug.
- "validations" are rules the application enforces, not SQL constraints.
{_notes_block(notes)}
Return ONLY this JSON:
{_TABLE_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.25, max_tokens=_TOKENS["tables"])
    if not isinstance(raw, dict):
        raise AIError("table batch was not a JSON object")

    wanted = {entry["id"] for entry in batch}
    tables = []
    for table in _as_list(raw.get("tables")):
        if not isinstance(table, dict):
            continue
        name = _clean(table.get("name"), 60)
        maps_to = _ident(table.get("maps_to_class"))
        if not name or maps_to not in wanted:
            continue

        columns = []
        for column in _as_list(table.get("columns")):
            if not isinstance(column, dict) or not _clean(column.get("name"), 60):
                continue
            columns.append(
                {
                    "name": _clean(column.get("name"), 60),
                    "sql_type": _clean(column.get("sql_type"), 60) or "TEXT",
                    "nullable": bool(column.get("nullable")),
                    "primary_key": bool(column.get("primary_key")),
                    "unique": bool(column.get("unique")),
                    "default": column.get("default"),
                    "description": _clean(column.get("description"), 250),
                }
            )
        if not columns:
            continue

        foreign_keys = [
            {
                "column": _clean(fk.get("column"), 60),
                "references": _clean(fk.get("references"), 120),
                "on_delete": _clean(fk.get("on_delete"), 20).upper() or "RESTRICT",
            }
            for fk in _as_list(table.get("foreign_keys"))
            if isinstance(fk, dict) and _clean(fk.get("column"), 60)
        ]
        indexes = [
            {
                "name": _clean(index.get("name"), 80),
                "columns": _str_list(index.get("columns"), 60),
                "unique": bool(index.get("unique")),
            }
            for index in _as_list(table.get("indexes"))
            if isinstance(index, dict) and _str_list(index.get("columns"), 60)
        ]

        tables.append(
            {
                "name": name,
                "maps_to_class": maps_to,
                "description": _clean(table.get("description"), 300),
                "columns": columns,
                "foreign_keys": foreign_keys,
                "indexes": indexes,
                "validations": _str_list(table.get("validations"), 200),
            }
        )

    if not tables:
        raise AIError("table batch produced no usable tables")
    return {"tables": tables}


def _apply_tables(data: dict, batch: list[dict], result: dict) -> None:
    existing = data["data_model"]["tables"]
    replacing = {entry["id"] for entry in batch}
    data["data_model"]["tables"] = [
        table for table in existing if table.get("maps_to_class") not in replacing
    ] + result["tables"]


# ══════════════════════════════════════════════════════════════════════
#  Stage 7 - screens and endpoints
# ══════════════════════════════════════════════════════════════════════

_UI_SHAPE = """{
  "screens": [{"id": "scr_contact", "name": "Contact", "route": "/contact", "actor": "visitor", "purpose": "...", "components": ["ContactForm"], "calls": ["POST /api/contact"]}]
}"""

_API_SHAPE = """{
  "endpoints": [{
    "id": "ep_contact_create",
    "method": "POST",
    "path": "/api/contact",
    "purpose": "...",
    "auth": "public",
    "handler": "ContactController.create",
    "request": {"fields": [{"name": "email", "type": "string", "required": true, "description": "..."}]},
    "response": {"type": "ContactMessage", "description": "..."},
    "status_codes": [{"code": 201, "when": "created"}, {"code": 422, "when": "validation failed"}]
  }]
}"""

_HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE"}


def build_ui(data: dict, notes: str = "") -> dict:
    actors = ", ".join(a["id"] for a in data["design_context"].get("actors") or []) or "user"
    prompt = f"""Design the screens of this product.

DESIGN CONTEXT:
{_context_block(data)}

Rules:
- One screen per distinct thing an actor does. Cover every capability in the
  context; nothing in out_of_scope gets a screen.
- "route" is a real URL path starting with /. "actor" is one of: {actors}.
- "components" are PascalCase UI component names, 2 to 6 per screen.
- "calls" lists the endpoints the screen hits, written "METHOD /path". Leave it
  empty for a purely static screen.
{_notes_block(notes)}
Return ONLY this JSON:
{_UI_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.3, max_tokens=_TOKENS["ui"])
    if not isinstance(raw, dict):
        raise AIError("ui was not a JSON object")

    screens = []
    for index, screen in enumerate(_as_list(raw.get("screens")), 1):
        if not isinstance(screen, dict) or not _clean(screen.get("name"), 80):
            continue
        screens.append(
            {
                "id": _clean(screen.get("id") or f"scr{index}", 60),
                "name": _clean(screen.get("name"), 80),
                "route": _clean(screen.get("route"), 120) or "/",
                "actor": _clean(screen.get("actor"), 40),
                "purpose": _clean(screen.get("purpose"), 300),
                "components": _str_list(screen.get("components"), 60),
                "calls": _str_list(screen.get("calls"), 120),
            }
        )
    if not screens:
        raise AIError("ui produced no screens")
    return {"screens": screens}


def build_api(data: dict, module: dict, notes: str = "") -> dict:
    controllers = [
        c for c in classes_of(data)
        if c.get("module") == module["id"] and c.get("stereotype") in ("controller", "service")
    ]
    handlers = []
    for entry in controllers:
        for method in entry.get("methods") or []:
            if method.get("name"):
                handlers.append(f'{entry["id"]}.{method["name"]}: {_clean(method.get("description") or method.get("summary"), 100)}')

    prompt = f"""Design the HTTP endpoints owned by ONE module.

DESIGN CONTEXT:
{_context_block(data)}

MODULE: {module["id"]} - {_clean(module.get("responsibility"), 250)}

THE ONLY METHODS THAT MAY BE A HANDLER:
{chr(10).join(handlers) or "(none - return an empty endpoint list)"}

ALL CLASSES (for response types):
{_class_roster(data, 50)}

Rules:
- {_TYPE_RULE}
- "method" is one of {", ".join(sorted(_HTTP_METHODS))}. "path" starts with /api/.
- "handler" must be exactly one of the methods listed above.
- "auth" is one of: public, authenticated, admin.
- Always include the failure status codes, not just the happy path.
- A GET endpoint has no request fields; put filters in the path or leave the
  field list empty.
{_notes_block(notes)}
Return ONLY this JSON:
{_API_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.25, max_tokens=_TOKENS["api"])
    if not isinstance(raw, dict):
        raise AIError(f'api for {module["id"]} was not a JSON object')

    endpoints = []
    for index, endpoint in enumerate(_as_list(raw.get("endpoints")), 1):
        if not isinstance(endpoint, dict):
            continue
        http_method = _clean(endpoint.get("method"), 10).upper()
        path = _clean(endpoint.get("path"), 200)
        if http_method not in _HTTP_METHODS or not path:
            continue

        request = endpoint.get("request") if isinstance(endpoint.get("request"), dict) else {}
        fields = [
            {
                "name": _ident(field.get("name")),
                "type": _clean(field.get("type"), 80) or "string",
                "required": bool(field.get("required", True)),
                "description": _clean(field.get("description"), 250),
            }
            for field in _as_list(request.get("fields"))
            if isinstance(field, dict) and _ident(field.get("name"))
        ]

        response = endpoint.get("response") if isinstance(endpoint.get("response"), dict) else {}
        codes = [
            {"code": int(code.get("code")), "when": _clean(code.get("when"), 200)}
            for code in _as_list(endpoint.get("status_codes"))
            if isinstance(code, dict) and str(code.get("code", "")).isdigit()
        ]

        endpoints.append(
            {
                "id": _clean(endpoint.get("id") or f'ep_{module["id"]}_{index}', 80),
                "module": module["id"],
                "method": http_method,
                "path": path,
                "purpose": _clean(endpoint.get("purpose"), 300),
                "auth": _clean(endpoint.get("auth"), 30).lower() or "public",
                "handler": _clean(endpoint.get("handler"), 120),
                "request": {"fields": fields},
                "response": {
                    "type": _clean(response.get("type"), 80) or "void",
                    "description": _clean(response.get("description"), 300),
                },
                "status_codes": codes,
            }
        )
    return {"endpoints": endpoints}


def _apply_api(data: dict, module: dict, result: dict) -> None:
    data["api"]["endpoints"] = [
        endpoint for endpoint in data["api"]["endpoints"]
        if endpoint.get("module") != module["id"]
    ] + result["endpoints"]


# ══════════════════════════════════════════════════════════════════════
#  Stage 8 - use cases
# ══════════════════════════════════════════════════════════════════════

_USECASE_SHAPE = """{
  "use_cases": [{
    "id": "uc_submit_contact",
    "capability": "cap1",
    "name": "Submit contact form",
    "actor": "visitor",
    "trigger": "...",
    "preconditions": ["..."],
    "main_flow": [{"step": 1, "by": "actor", "action": "...", "calls": []}, {"step": 2, "by": "system", "action": "...", "calls": ["ContactController.create"]}],
    "alternate_flows": [{"condition": "email invalid", "steps": ["..."]}],
    "postconditions": ["..."]
  }]
}"""


def build_use_cases(data: dict, batch: list[dict], notes: str = "") -> dict:
    listed = "\n".join(f'- {c["id"]} ({c["actor"]}): {c["statement"]}' for c in batch)
    endpoints = "\n".join(
        f'{e["method"]} {e["path"]} -> {e.get("handler")}' for e in data["api"]["endpoints"]
    ) or "(none)"

    prompt = f"""Write the use cases for {len(batch)} capabilities, in the style
of a UML sequence: every system step names the method it invokes.

DESIGN CONTEXT:
{_context_block(data)}

METHODS THAT EXIST (the only things "calls" may reference):
{_method_roster(data)}

ENDPOINTS:
{endpoints}

CAPABILITIES TO COVER (exactly one use case each):
{listed}

Rules:
- "by" is either "actor" or "system". Actor steps have an empty "calls" list.
- Every entry in "calls" must be written Class.method and must appear in the
  method roster above. Never invent one.
- The main flow is the success path only, 4 to 9 steps, numbered from 1.
- "alternate_flows" covers the realistic failures: invalid input, not found,
  not authorised, external service down.
- "postconditions" state what is true afterwards, in terms of stored data.
{_notes_block(notes)}
Return ONLY this JSON:
{_USECASE_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.3, max_tokens=_TOKENS["usecases"])
    if not isinstance(raw, dict):
        raise AIError("use case batch was not a JSON object")

    wanted = {c["id"] for c in batch}
    use_cases = []
    for index, use_case in enumerate(_as_list(raw.get("use_cases")), 1):
        if not isinstance(use_case, dict) or not _clean(use_case.get("name"), 120):
            continue
        capability = _clean(use_case.get("capability"), 40)

        flow = []
        for step_number, step in enumerate(_as_list(use_case.get("main_flow")), 1):
            if not isinstance(step, dict) or not _clean(step.get("action"), 400):
                continue
            by = _clean(step.get("by"), 20).lower()
            flow.append(
                {
                    "step": step_number,
                    "by": by if by in ("actor", "system") else "system",
                    "action": _clean(step.get("action"), 400),
                    "calls": _str_list(step.get("calls"), 120),
                }
            )
        if not flow:
            continue

        alternates = [
            {
                "condition": _clean(alternate.get("condition"), 200),
                "steps": _str_list(alternate.get("steps"), 300),
            }
            for alternate in _as_list(use_case.get("alternate_flows"))
            if isinstance(alternate, dict) and _clean(alternate.get("condition"), 200)
        ]

        use_cases.append(
            {
                "id": _clean(use_case.get("id") or f"uc{index}", 60),
                "capability": capability if capability in wanted else (batch[0]["id"] if batch else ""),
                "name": _clean(use_case.get("name"), 120),
                "actor": _clean(use_case.get("actor"), 40),
                "trigger": _clean(use_case.get("trigger"), 250),
                "preconditions": _str_list(use_case.get("preconditions"), 250),
                "main_flow": flow,
                "alternate_flows": alternates,
                "postconditions": _str_list(use_case.get("postconditions"), 250),
            }
        )

    if not use_cases:
        raise AIError("use case batch produced nothing usable")
    return {"use_cases": use_cases}


def _apply_use_cases(data: dict, batch: list[dict], result: dict) -> None:
    replacing = {c["id"] for c in batch}
    data["use_cases"] = [
        use_case for use_case in data["use_cases"]
        if use_case.get("capability") not in replacing
    ] + result["use_cases"]


# ══════════════════════════════════════════════════════════════════════
#  Stage 9 - local validation (deterministic, no API cost)
# ══════════════════════════════════════════════════════════════════════

_PRIMITIVES = {
    "string", "str", "text", "int", "integer", "long", "float", "double",
    "decimal", "number", "bool", "boolean", "datetime", "date", "time",
    "timestamp", "uuid", "json", "bytes", "binary", "void", "null", "none",
    "any", "object",
}
_CONTAINERS = {"list", "array", "set", "map", "dict", "tuple", "optional", "nullable"}
_TYPE_TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _type_names(expression) -> list[str]:
    """Base type names inside a type expression such as list<map<string, User>>."""
    if not expression:
        return []
    return [
        token
        for token in _TYPE_TOKEN.findall(str(expression))
        if token.lower() not in _CONTAINERS
    ]


def _known_types(data: dict) -> set[str]:
    names = {c["id"] for c in classes_of(data)}
    names |= {e["id"] for e in data.get("enums") or []}
    names |= _PRIMITIVES
    return names


def _issue(issues: list, unit: str, kind: str, detail: str, severity: str = "error") -> None:
    """
    Record one consistency problem.

    Errors are references that do not resolve - the model is not buildable
    until they are fixed, and stage 10 rewrites the unit that owns them.
    Warnings are judgement calls a human should look at; auto-repairing them
    would burn calls without being able to decide anything.
    """
    issues.append({"unit": unit, "kind": kind, "detail": detail[:300], "severity": severity})


def _check_types(data: dict, issues: list) -> None:
    known = _known_types(data)
    lowered = {n.lower() for n in known}

    def unknown(expression) -> list[str]:
        return [n for n in _type_names(expression) if n.lower() not in lowered]

    for entry in classes_of(data):
        unit = f'class:{entry["id"]}'
        for attribute in entry.get("attributes") or []:
            for name in unknown(attribute.get("type")):
                _issue(issues, unit, "unknown_type",
                       f'attribute {entry["id"]}.{attribute["name"]} has unknown type "{name}"')
        for method in entry.get("methods") or []:
            if method.get("inputs") is None:
                continue
            method_unit = unit_for_method(data, entry["id"], method["name"])
            for parameter in method.get("inputs") or []:
                for name in unknown(parameter.get("type")):
                    _issue(issues, method_unit, "unknown_type",
                           f'input {entry["id"]}.{method["name"]}({parameter["name"]}) '
                           f'has unknown type "{name}"')
            for name in unknown((method.get("output") or {}).get("type")):
                _issue(issues, method_unit, "unknown_type",
                       f'return type of {entry["id"]}.{method["name"]} is unknown: "{name}"')


def _check_references(data: dict, issues: list) -> None:
    class_ids = {c["id"] for c in classes_of(data)}
    method_ids = all_method_ids(data)

    for entry in classes_of(data):
        unit = f'class:{entry["id"]}'
        if entry.get("extends") and entry["extends"] not in class_ids:
            _issue(issues, unit, "unknown_class",
                   f'{entry["id"]} extends "{entry["extends"]}", which does not exist')
        for relationship in entry.get("relationships") or []:
            if relationship.get("target") not in class_ids:
                _issue(issues, unit, "unknown_class",
                       f'{entry["id"]} has a {relationship.get("kind")} to '
                       f'"{relationship.get("target")}", which does not exist')

        for method in entry.get("methods") or []:
            if method.get("inputs") is None:
                continue
            method_unit = unit_for_method(data, entry["id"], method["name"])
            for target in method.get("calls") or []:
                if target not in method_ids:
                    _issue(issues, method_unit, "unknown_call",
                           f'{entry["id"]}.{method["name"]} calls "{target}", '
                           f"which is not a method in this design")


def _check_structure(data: dict, issues: list) -> None:
    architecture = data.get("architecture") or {}
    layer_ids = {layer["id"] for layer in architecture.get("layers") or []}
    module_ids = {module["id"] for module in architecture.get("modules") or []}

    seen_classes = set()
    for entry in classes_of(data):
        unit = f'class:{entry["id"]}'
        if entry["id"] in seen_classes:
            _issue(issues, unit, "duplicate", f'class {entry["id"]} is defined twice')
        seen_classes.add(entry["id"])

        if entry.get("layer") not in layer_ids:
            _issue(issues, unit, "unknown_layer",
                   f'{entry["id"]} sits in layer "{entry.get("layer")}", which is not defined')
        if entry.get("module") not in module_ids:
            _issue(issues, unit, "unknown_module",
                   f'{entry["id"]} belongs to module "{entry.get("module")}", '
                   f"which is not defined")

        seen_methods = set()
        for method in entry.get("methods") or []:
            name = method.get("name")
            if name in seen_methods:
                _issue(issues, unit_for_method(data, entry["id"], name), "duplicate",
                       f'{entry["id"]}.{name} is defined twice')
            seen_methods.add(name)


def _check_contracts(data: dict, issues: list) -> None:
    for entry in classes_of(data):
        for method in entry.get("methods") or []:
            name = method.get("name")
            unit = unit_for_method(data, entry["id"], name)

            if method.get("inputs") is None:
                _issue(issues, unit, "missing_contract",
                       f'{entry["id"]}.{name} has no contract - stage 5 never ran for it')
                continue

            description = str(method.get("description") or "")
            if len(description.strip()) < 20:
                _issue(issues, unit, "empty_description",
                       f'{entry["id"]}.{name} has no real description')
            hit = contains(description, PLACEHOLDERS)
            if hit:
                _issue(issues, unit, "placeholder",
                       f'{entry["id"]}.{name} description says "{hit}" instead of deciding')

            output = method.get("output") or {}
            if str(output.get("type", "void")).lower() != "void" and not str(
                output.get("description") or ""
            ).strip():
                _issue(issues, unit, "incomplete_contract",
                       f'{entry["id"]}.{name} returns {output.get("type")} '
                       f"but never says what it is")

            for parameter in method.get("inputs") or []:
                if not str(parameter.get("description") or "").strip():
                    _issue(issues, unit, "incomplete_contract",
                           f'input {entry["id"]}.{name}({parameter.get("name")}) '
                           f"has no description")


def _check_data_model(data: dict, issues: list) -> None:
    tables = (data.get("data_model") or {}).get("tables") or []
    by_class = {table.get("maps_to_class") for table in tables}
    columns_by_table = {
        table.get("name"): {column.get("name") for column in table.get("columns") or []}
        for table in tables
    }

    for entry in entity_classes(data):
        if entry["id"] not in by_class:
            # Filed against the batch that should have produced it, not against
            # the class - rebuilding the class would never create a table.
            unit = "tables:0"
            for index, batch in enumerate(_table_batches(data)):
                if any(item["id"] == entry["id"] for item in batch):
                    unit = f"tables:{index}"
                    break
            _issue(issues, unit, "missing_table",
                   f'entity {entry["id"]} has no table in the data model')

    for table in tables:
        unit = unit_for_table(data, table.get("name", ""))
        if not any(column.get("primary_key") for column in table.get("columns") or []):
            _issue(issues, unit, "no_primary_key",
                   f'table {table.get("name")} has no primary key')

        for foreign_key in table.get("foreign_keys") or []:
            reference = str(foreign_key.get("references") or "")
            target_table, _, target_column = reference.partition(".")
            if target_table not in columns_by_table:
                _issue(issues, unit, "bad_foreign_key",
                       f'{table.get("name")}.{foreign_key.get("column")} references '
                       f'"{reference}", but table {target_table} does not exist')
            elif target_column not in columns_by_table[target_table]:
                _issue(issues, unit, "bad_foreign_key",
                       f'{table.get("name")}.{foreign_key.get("column")} references '
                       f'"{reference}", but that column does not exist')


def _check_api_and_flows(data: dict, issues: list) -> None:
    method_ids = all_method_ids(data)

    seen_endpoints = set()
    for endpoint in (data.get("api") or {}).get("endpoints") or []:
        unit = f'api:{endpoint.get("module")}'
        signature = (endpoint.get("method"), endpoint.get("path"))
        if signature in seen_endpoints:
            _issue(issues, unit, "duplicate",
                   f'{endpoint.get("method")} {endpoint.get("path")} is defined twice')
        seen_endpoints.add(signature)

        handler = endpoint.get("handler")
        if handler not in method_ids:
            _issue(issues, unit, "unknown_handler",
                   f'{endpoint.get("method")} {endpoint.get("path")} is handled by '
                   f'"{handler}", which is not a method in this design')

    for use_case in data.get("use_cases") or []:
        unit = unit_for_usecase(data, use_case.get("id", ""))
        for step in use_case.get("main_flow") or []:
            for target in step.get("calls") or []:
                if target not in method_ids:
                    _issue(issues, unit, "unknown_call",
                           f'use case {use_case.get("id")} step {step.get("step")} '
                           f'calls "{target}", which does not exist')


def _check_scope(data: dict, issues: list) -> None:
    """A design must not quietly build what the client explicitly excluded."""
    excluded = (data.get("design_context") or {}).get("out_of_scope") or []
    keywords = set()
    for phrase in excluded:
        for word in re.findall(r"[A-Za-z][A-Za-z0-9]{4,}", str(phrase)):
            if word.lower() not in {"functionality", "features", "feature", "system",
                                    "support", "custom", "development", "service",
                                    "services", "beyond", "party", "third", "ongoing"}:
                keywords.add(word.lower())

    for entry in classes_of(data):
        haystack = f'{entry["id"]} {entry.get("purpose", "")}'.lower()
        for keyword in keywords:
            if re.search(rf"\b{re.escape(keyword)}", haystack):
                # A warning, not an error: keyword overlap is a hint, and only a
                # human can tell "no online payments" from a Payment audit log.
                _issue(issues, f'class:{entry["id"]}', "out_of_scope",
                       f'{entry["id"]} looks like "{keyword}", which the proposal '
                       f"placed out of scope", "warning")
                break


def errors_of(validation: dict) -> list[dict]:
    return [i for i in validation.get("issues") or [] if i.get("severity") != "warning"]


def validate(data: dict) -> dict:
    """
    Whole-model consistency check. Local, deterministic, free.

    Every check answers one question: does this reference point at something
    that actually exists? A design model whose types and calls do not resolve
    is worse than no model at all, because it looks buildable.
    """
    issues: list[dict] = []
    _check_structure(data, issues)
    _check_types(data, issues)
    _check_references(data, issues)
    _check_contracts(data, issues)
    _check_data_model(data, issues)
    _check_api_and_flows(data, issues)
    _check_scope(data, issues)

    errors = [i for i in issues if i["severity"] != "warning"]
    result = {
        "status": "ok" if not errors else "failed",
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "issue_count": len(issues),
        "error_count": len(errors),
        "warning_count": len(issues) - len(errors),
        "issues": issues,
    }
    data["validation"] = result
    return result


# ══════════════════════════════════════════════════════════════════════
#  Stage 10 - targeted repair
# ══════════════════════════════════════════════════════════════════════


def _rebuild(data: dict, unit: str, notes: str):
    """Re-run the one builder that owns `unit`, with the failure reasons attached."""
    kind, _, rest = unit.partition(":")

    if kind == "class":
        return build_class_detail(data, rest, notes)

    if kind == "methods":
        class_id, _, index = rest.rpartition(":")
        entry = class_by_id(data, class_id)
        if entry is None:
            raise AIError(f"unknown class {class_id}")
        batches = _method_batches(entry)
        return build_methods(data, class_id, batches[int(index)], notes)

    if kind == "tables":
        return build_tables(data, _table_batches(data)[int(rest)], notes)

    if kind == "api":
        # A bare next() that exhausts its iterator raises StopIteration, which
        # sails past every `except AIError` net on the way up. Say what broke.
        module = next((m for m in data["architecture"]["modules"]
                       if m["id"] == rest), None)
        if module is None:
            raise AIError(f"unknown module {rest}")
        return build_api(data, module, notes)

    if kind == "usecases":
        return build_use_cases(data, _usecase_batches(data)[int(rest)], notes)

    if kind == "ui":
        return build_ui(data, notes)

    raise AIError(f"no repair path for unit {unit}")


def _apply_rebuild(data: dict, unit: str, result) -> None:
    kind, _, rest = unit.partition(":")

    if kind == "class":
        _apply_class_detail(data, rest, result)
    elif kind == "methods":
        class_id, _, _index = rest.rpartition(":")
        _apply_methods(data, class_id, result)
    elif kind == "tables":
        _apply_tables(data, _table_batches(data)[int(rest)], result)
    elif kind == "api":
        module = next((m for m in data["architecture"]["modules"]
                       if m["id"] == rest), None)
        if module is None:
            # Lands in _run_units' unusable-reply net, not StopIteration.
            raise KeyError(f"unknown module {rest}")
        _apply_api(data, module, result)
    elif kind == "usecases":
        _apply_use_cases(data, _usecase_batches(data)[int(rest)], result)
    elif kind == "ui":
        data["ui"] = result


def repair(data: dict, budget: Budget, path: str, progress=None,
           should_stop: Callable[[], bool] | None = None) -> int:
    """Rewrite only the units validation flagged, telling each one exactly why."""
    issues = errors_of(data.get("validation") or {})
    if not issues:
        return 0

    grouped: dict[str, list[str]] = {}
    for issue in issues:
        grouped.setdefault(issue["unit"], []).append(f'- {issue["kind"]}: {issue["detail"]}')

    # A missing contract is not a defect to argue with, it is work stage 5 never
    # finished. Reopening the unit makes the normal pipeline redo it.
    repairable = []
    for unit, reasons in grouped.items():
        if unit.partition(":")[0] not in ("class", "methods", "tables", "api", "usecases", "ui"):
            continue
        forget(data, unit)
        repairable.append((unit, "\n".join(reasons[:8])))

    if not repairable:
        return 0

    def worker(payload):
        unit, notes = payload
        return _rebuild(data, unit, notes)

    def apply_result(target: dict, payload, result):
        unit, _notes = payload
        _apply_rebuild(target, unit, result)

    units = [(unit, (unit, notes)) for unit, notes in repairable]
    return _run_units(data, units, worker, apply_result, budget, path, progress,
                      "repaired", retry_failed=True, should_stop=should_stop)


# ══════════════════════════════════════════════════════════════════════
#  Reporting
# ══════════════════════════════════════════════════════════════════════


def blueprint_report(data: dict) -> dict:
    methods = [m for c in classes_of(data) for m in c.get("methods") or []]
    contracted = [m for m in methods if m.get("inputs") is not None]
    validation = data.get("validation") or {}
    return {
        "modules": len((data.get("architecture") or {}).get("modules") or []),
        "classes": len(classes_of(data)),
        "enums": len(data.get("enums") or []),
        "methods": len(methods),
        "contracted": len(contracted),
        "tables": len((data.get("data_model") or {}).get("tables") or []),
        "screens": len((data.get("ui") or {}).get("screens") or []),
        "endpoints": len((data.get("api") or {}).get("endpoints") or []),
        "use_cases": len(data.get("use_cases") or []),
        "issues": len(validation.get("issues") or []),
        "errors": len(errors_of(validation)),
        "status": validation.get("status", "not run"),
        "calls_used": data["progress"]["calls_used"],
        "units_done": len(data["progress"]["completed"]),
        "units_failed": len(data["progress"]["failed"]),
    }


def remaining_units(data: dict) -> int:
    """How many units a resumed run would still have to build."""
    planned = 2  # context + architecture
    modules = (data.get("architecture") or {}).get("modules") or []
    planned += len(modules) * 2 + 1  # inventory + api per module, plus ui
    for entry in classes_of(data):
        planned += 1 + len(_method_batches(entry))
    planned += len(_table_batches(data)) + len(_usecase_batches(data))
    return max(0, planned - len(data["progress"]["completed"]))


# ══════════════════════════════════════════════════════════════════════
#  Orchestration
# ══════════════════════════════════════════════════════════════════════

STAGES = ("context", "architecture", "inventory", "classes", "methods",
          "tables", "ui", "api", "usecases", "validate", "repair")

# How many steps a caller should show in a progress bar. Not `len(STAGES)`:
# `--only` accepts eleven names, but a full run announces ten because validate
# and repair are both step 10 -- repair only ever runs on what validate flagged.
# A bar built from eleven would stall one short of the end on every clean run.
STAGE_COUNT = 10


def build_blueprint(
    proposal: dict,
    *,
    path: str = BLUEPRINT_PATH,
    proposal_path: str | None = None,
    resume: bool = True,
    retry_failed: bool = False,
    max_calls: int | None = None,
    only: str | None = None,
    progress=None,
    should_stop: Callable[[], bool] | None = None,
) -> dict:
    """
    Turn an approved proposal into a design model.

    Resumable by default: every unit already in `progress.completed` is skipped,
    so re-running after a quota failure costs only the work that is left.

    `should_stop`, when given, is polled between stages, before each unit is
    submitted and between repair rounds. A stop request returns the design as
    it stands -- every finished unit is already checkpointed -- with whatever
    units remain marked partial, so a rerun resumes instead of starting over.
    """
    def say(message: str):
        if progress:
            progress(message)

    data = load_blueprint(path) if resume else blank_blueprint()
    # The cap applies to this run; the checkpoint records the lifetime cost.
    budget = Budget(max_calls, spent_before=data["progress"].get("calls_used", 0))

    brief = proposal.get("project_brief") or {}
    name = brief.get("project_name") or "(unknown)"
    if not brief:
        say("  ! this proposal has no project_brief - deriving everything from the answers")

    # Resuming onto a blueprint built from a different project would silently
    # blend two designs together.
    previous = (data.get("source") or {}).get("project_name")
    if previous and data["progress"]["completed"] and previous != name:
        say(f'  ! existing blueprint is for "{previous}", not "{name}" - starting fresh')
        data = blank_blueprint()

    data["source"] = {
        "proposal_path": proposal_path,
        "project_name": name,
        "project_type": brief.get("project_type"),
        "proposal_score": (proposal.get("audit") or {}).get("status"),
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    def wanted(stage: str) -> bool:
        return only is None or only == stage

    def stopped() -> bool:
        return bool(should_stop and should_stop())

    def halted() -> bool:
        if stopped():
            say(f"\n  Stopped by request. {remaining_units(data)} unit(s) left "
                f"- rerun to continue; nothing built so far is lost.")
            return True
        if budget.walled:
            say(f"\n  The API is refusing every call. Stopped with "
                f"{remaining_units(data)} units left - rerun when the quota "
                f"resets and nothing built so far is lost.")
            return True
        if budget.exhausted:
            say(f"\n  Budget of {budget.max_calls} calls reached. "
                f"{remaining_units(data)} units left - rerun to continue.")
            return True
        return False

    # ── Stage 1: design context ───────────────────────────────────────
    if wanted("context") and not is_done(data, "context") \
            and not stopped():
        # The same gate `_run_units` applies to every batch stage: a unit that
        # has failed MAX_UNIT_ATTEMPTS times is a prompt the model cannot
        # answer, and retrying it on every resume burns calls without
        # changing anything. `exhausted_units` reports it, so the caller sees
        # "keeps failing" instead of mistaking it for a quota wall, and a
        # forced retry (--retry-failed, or answering again on the web) still
        # clears the counter.
        if attempts_on(data, "context") >= MAX_UNIT_ATTEMPTS:
            say(f"  ! context keeps failing ({attempts_on(data, 'context')} "
                f"attempts) - skipped; --retry-failed to force another try")
            return data
        say("  [1/10] distilling the proposal into a design context...")
        if budget.take():
            try:
                data["design_context"] = build_context(proposal)
                mark_done(data, "context")
                data["progress"]["calls_used"] = budget.total
                save_blueprint(data, path)
                context = data["design_context"]
                say(f'         {context["project_name"]} | '
                    f'{len(context["actors"])} actors | '
                    f'{len(context["capabilities"])} capabilities')
            except AIError as exc:
                mark_failed(data, "context", str(exc), transient=_is_quota_error(exc))
                save_blueprint(data, path)
                raise

    if not data.get("design_context"):
        if stopped():
            return data
        if only in (None, "context"):
            if budget.exhausted:
                # The context was never built because the cap was reached
                # before its call -- not because the model returned nothing.
                raise AIError(
                    f"budget of {budget.max_calls} calls was spent before the "
                    f"design context could be built - rerun to continue")
            raise AIError("no design context - nothing downstream can be built")
        say("  ! no design context yet; run without --only first")
        return data

    # ── Stage 2: architecture ─────────────────────────────────────────
    if wanted("architecture") and not is_done(data, "architecture") \
            and not stopped():
        # Same gate as stage 1: a hopeless architecture prompt must not be
        # re-bought on every resume.
        if attempts_on(data, "architecture") >= MAX_UNIT_ATTEMPTS:
            say(f"  ! architecture keeps failing "
                f"({attempts_on(data, 'architecture')} attempts) - skipped; "
                f"--retry-failed to force another try")
            return data
        say("  [2/10] laying out layers and modules...")
        if budget.take():
            try:
                data["architecture"] = build_architecture(data)
                mark_done(data, "architecture")
                data["progress"]["calls_used"] = budget.total
                save_blueprint(data, path)
                say(f'         {len(data["architecture"]["layers"])} layers, '
                    f'{len(data["architecture"]["modules"])} modules')
            except AIError as exc:
                mark_failed(data, "architecture", str(exc),
                            transient=_is_quota_error(exc))
                save_blueprint(data, path)
                raise

    modules = (data.get("architecture") or {}).get("modules") or []
    if not modules:
        say("  ! no architecture yet - stopping here")
        return data
    if halted():
        return data

    # ── Stage 3: class inventory ──────────────────────────────────────
    if wanted("inventory"):
        say("  [3/10] naming classes, one call per module...")
        _run_units(
            data,
            [(f'inventory:{m["id"]}', m) for m in modules],
            lambda module: build_inventory(data, module),
            lambda target, module, result: _apply_inventory(target, module, result),
            budget, path, say, "modules", retry_failed,
        )
        say(f'         {len(classes_of(data))} classes, {len(data["enums"])} enums')
        if halted():
            return data

    # ── Stage 4: class detail ─────────────────────────────────────────
    if wanted("classes"):
        say("  [4/10] designing each class...")
        _run_units(
            data,
            [(f'class:{c["id"]}', c["id"]) for c in classes_of(data)],
            lambda class_id: build_class_detail(data, class_id),
            lambda target, class_id, result: _apply_class_detail(target, class_id, result),
            budget, path, say, "classes", retry_failed,
        )
        if halted():
            return data

    # ── Stage 5: method contracts ─────────────────────────────────────
    if wanted("methods"):
        say("  [5/10] writing method contracts...")
        units = []
        for entry in classes_of(data):
            for index, batch in enumerate(_method_batches(entry)):
                units.append((f'methods:{entry["id"]}:{index}', (entry["id"], batch)))
        _run_units(
            data, units,
            lambda payload: build_methods(data, payload[0], payload[1]),
            lambda target, payload, result: _apply_methods(target, payload[0], result),
            budget, path, say, "method batches", retry_failed,
        )
        report = blueprint_report(data)
        say(f'         {report["contracted"]}/{report["methods"]} methods contracted')
        if halted():
            return data

    # ── Stage 6: physical tables ──────────────────────────────────────
    if wanted("tables"):
        say("  [6/10] mapping entities onto tables...")
        _run_units(
            data,
            [(f"tables:{i}", batch) for i, batch in enumerate(_table_batches(data))],
            lambda batch: build_tables(data, batch),
            lambda target, batch, result: _apply_tables(target, batch, result),
            budget, path, say, "table batches", retry_failed,
        )
        if halted():
            return data

    # ── Stage 7: screens and endpoints ────────────────────────────────
    if wanted("ui"):
        say("  [7/10] screens...")
        _run_units(
            data, [("ui", None)],
            lambda _payload: build_ui(data),
            lambda target, _payload, result: target.update({"ui": result}),
            budget, path, say, "ui", retry_failed,
        )
        if halted():
            return data

    if wanted("api"):
        say("  [8/10] endpoints, one call per module...")
        _run_units(
            data,
            [(f'api:{m["id"]}', m) for m in modules],
            lambda module: build_api(data, module),
            lambda target, module, result: _apply_api(target, module, result),
            budget, path, say, "modules", retry_failed,
        )
        if halted():
            return data

    # ── Stage 8: use cases ────────────────────────────────────────────
    if wanted("usecases"):
        say("  [9/10] use cases bound to real methods...")
        _run_units(
            data,
            [(f"usecases:{i}", batch) for i, batch in enumerate(_usecase_batches(data))],
            lambda batch: build_use_cases(data, batch),
            lambda target, batch, result: _apply_use_cases(target, batch, result),
            budget, path, say, "use case batches", retry_failed,
        )
        if halted():
            return data

    # ── Stage 9 and 10: validate, then repair only what failed ────────
    say("  [10/10] validating references...")
    result = validate(data)
    save_blueprint(data, path)
    say(f'         {result["error_count"]} errors, {result["warning_count"]} warnings')

    if wanted("repair"):
        for round_number in range(1, MAX_REPAIR_ROUNDS + 1):
            if not errors_of(result) or budget.exhausted or budget.walled:
                break
            if stopped():
                break
            say(f"          repair round {round_number}...")
            if repair(data, budget, path, say, should_stop) == 0:
                break
            result = validate(data)
            save_blueprint(data, path)
            say(f'         {result["error_count"]} errors remain')

    # Fail closed. A run that stopped early has not been fully checked, so it
    # must never present itself as clean.
    if errors_of(result):
        result["status"] = "failed"
    elif (budget.exhausted or budget.walled or data["progress"]["failed"]
          or remaining_units(data)):
        result["status"] = "partial"
    else:
        result["status"] = "ok"

    data["progress"]["calls_used"] = budget.total
    save_blueprint(data, path)
    return data
