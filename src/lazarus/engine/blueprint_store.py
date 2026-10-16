"""
Blueprint checkpoint store: the progress ledger, the call Budget, and the
read-only queries over the parsed blueprint.

Stateless of the model: nothing here talks to the API. Everything above this
layer (units, stages, validate) imports from here; this module imports from
nobody in the blueprint package.
"""

from __future__ import annotations

import json
import os
import threading
import time

from . import paths
from .lib import atomic_write



BLUEPRINT_PATH = paths.artifact("blueprint.json")

BLANK_PATH = paths.template("blueprint_blank.json")


METHOD_BATCH = int(os.environ.get("LAZARUS_BP_METHOD_BATCH", "5"))

TABLE_BATCH = int(os.environ.get("LAZARUS_BP_TABLE_BATCH", "4"))

USECASE_BATCH = int(os.environ.get("LAZARUS_BP_USECASE_BATCH", "3"))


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

    # PB-05: JSON that parses but has the wrong shape used to die here --
    # `progress: []` reached setdefault (AttributeError) and took the CLI,
    # resume and the CMS path down with it. A container-level corruption
    # gets the same forensic `.broken` copy the syntactic case deserves
    # and falls back to the blank template; wrong-typed scalars inside a
    # sane container self-heal below instead of crashing later.
    if not isinstance(data, dict) or not isinstance(data.get("progress"), dict):
        _keep_broken_copy(path)
        return blank_blueprint()

    # Fill in anything a newer schema added, so an old checkpoint still loads.
    template = blank_blueprint()
    for key, value in template.items():
        data.setdefault(key, value)
    progress = data["progress"]
    completed = progress.get("completed")
    progress["completed"] = completed if isinstance(completed, list) else []
    failed = progress.get("failed")
    progress["failed"] = failed if isinstance(failed, dict) else {}
    calls_used = progress.get("calls_used", 0)
    if not isinstance(calls_used, int) or isinstance(calls_used, bool):
        try:
            calls_used = int(calls_used)
        except (TypeError, ValueError):
            calls_used = 0
        progress["calls_used"] = calls_used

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


def _keep_broken_copy(path: str) -> None:
    """A schema-corrupt checkpoint is still the run's history until proven
    otherwise -- keep the bytes readable beside the live file (PB-05), the
    way proposal_engine treats an unparseable proposal."""
    try:
        with open(path, "r", encoding="utf-8") as src:
            text = src.read()
        with open(path + ".broken", "w", encoding="utf-8") as dst:
            dst.write(text)
    except OSError:
        pass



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
