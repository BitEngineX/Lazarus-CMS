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

---
T7.1 facade: the implementation lives in four modules -- blueprint_store
(checkpoint ledger, Budget, queries; no API), blueprint_units (the unit
driver, the prompt kit and the quota wall), blueprint_stages (the nine
build/apply stage pairs, stateless) and blueprint_validate (deterministic
checks, validate, repair). This file re-exports the exact symbol surface the
pre-split module had, so session.py (module-attribute access) and
blueprint_runner.py:36 (explicit names) keep working untouched. The
orchestration itself -- build_blueprint and its reporter -- stays here.
"""

# T7.1 facade. Every re-export below is deliberate: it IS the contract.
# noqa markers only silence pyflakes for names this file does not call.

from __future__ import annotations

import hashlib
import json  # noqa: F401  (surface contract)
import os  # noqa: F401
import re  # noqa: F401
import threading  # noqa: F401
import time
from collections.abc import Callable
from concurrent.futures import (  # noqa: F401  (surface contract)
    ThreadPoolExecutor, as_completed)

from . import paths  # noqa: F401  (surface contract)
from .lib import (AIError, PLACEHOLDERS,  # noqa: F401  (surface contract)
                  STATS, ask_json, atomic_write, contains)
from .proposal_engine import (_Stopped,  # noqa: F401  (surface contract)
                              iter_items, normalize_text)

from .blueprint_store import (  # noqa: F401  (surface contract)
    BLANK_PATH,BLUEPRINT_PATH,METHOD_BATCH,QUOTA_WALL,TABLE_BATCH,USECASE_BATCH,
    MAX_UNIT_ATTEMPTS,_QUOTA_MARKS,_is_quota_error,Budget,blank_blueprint,load_blueprint,
    save_blueprint,is_done,mark_done,mark_failed,attempts_on,forget,
    exhausted_units,clear_attempts,_batches,classes_of,class_by_id,entity_classes,
    all_method_ids,_method_batches,_table_batches,_usecase_batches,unit_for_method,unit_for_table,
    unit_for_usecase)
from .blueprint_units import (  # noqa: F401  (surface contract)
    BudgetSkipped,MAX_WORKERS,_IDENT,_ident,_clean,_as_list,
    _str_list,_context_block,_architecture_block,_class_roster,_enum_roster,_method_roster,
    _notes_block,_TYPE_RULE,_run_units)
from .blueprint_stages import (  # noqa: F401  (surface contract)
    _SYSTEM,_TOKENS,_proposal_digest,_CONTEXT_SHAPE,_ARCH_SHAPE,_INVENTORY_SHAPE,
    _CLASS_SHAPE,_METHOD_SHAPE,_TABLE_SHAPE,_UI_SHAPE,_API_SHAPE,_USECASE_SHAPE,
    _HTTP_METHODS,_VISIBILITY,_REL_KINDS,_STEREOTYPES,build_context,build_architecture,
    build_inventory,_apply_inventory,build_class_detail,_apply_class_detail,build_methods,_apply_methods,
    build_tables,_apply_tables,build_ui,build_api,_apply_api,build_use_cases,
    _apply_use_cases,
    QUICK_MAX_PAGES,QUICK_MAX_ENTITIES,QUICK_MAX_ATTRIBUTES,QUICK_MAX_CAPABILITIES,
    PAGE_TEMPLATES,build_quick_map,apply_quick_map,default_quick_map)
from .blueprint_validate import (  # noqa: F401  (surface contract)
    _CONTAINERS,_PRIMITIVES,_TYPE_TOKEN,_issue,_type_names,_known_types,
    _check_types,_check_references,_check_structure,_check_contracts,_check_data_model,_check_api_and_flows,
    _check_scope,errors_of,validate,_rebuild,_apply_rebuild,repair,
    QUICK_GATE_CHECKS,validate_quick)

MAX_REPAIR_ROUNDS = int(os.environ.get("LAZARUS_BP_REPAIR_ROUNDS", "2"))



# ══════════════════════════════════════════════════════════════════════
#  Reporting
# ══════════════════════════════════════════════════════════════════════


def blueprint_mode(data: dict) -> str:
    """
    The artifact's authoritative mode: "quick" or "standard".

    PB-04: whether a run is Quick used to be inferred from the presence of
    a `data["quick"]` telemetry key -- and a standard run that resumed a
    quick checkpoint kept that key, so a half-built standard design could
    present itself as a complete quick one. Both writers now stamp
    `data["mode"]`; the key-presence heuristic only serves artifacts
    written before the field existed.
    """
    if not isinstance(data, dict):
        return "standard"
    mode = data.get("mode")
    if mode in ("quick", "standard"):
        return mode
    return "quick" if data.get("quick") else "standard"


def blueprint_report(data: dict) -> dict:
    methods = [m for c in classes_of(data) for m in c.get("methods") or []]
    contracted = [m for m in methods if m.get("inputs") is not None]
    validation = data.get("validation") or {}
    report = {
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
    # Quick runs carry their own telemetry block; standard blueprints never
    # grow this key, so nothing downstream has to learn a new shape. The
    # discriminator is the authoritative mode (PB-04), not the historical
    # presence of the key: a standard run that inherited a quick checkpoint
    # must not advertise quick numbers it did not earn.
    if blueprint_mode(data) == "quick":
        quick = data.get("quick")
        if quick:
            report["quick"] = quick
    return report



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

# The quick map's own honest denominator. It really does four things -- one
# model call, the rule-based expansion, the quick gate, validation + save --
# and announcing them with the standard ten's numbers would be the same lie
# in reverse: progress without the work behind it.
QUICK_STAGE_COUNT = 4


def proposal_fingerprint(proposal: dict) -> str:
    """
    A versioned fingerprint of what a blueprint would be built FROM.

    PB-03: resume used to compare only the project name, so a revised
    proposal that kept the name (add payments, change a feature -- the
    normal apply_change outcome) happily resumed a blueprint built from
    the previous text and spent the rest of the run on a stale design.
    The fingerprint is canonical (sorted keys, normalised answers) and
    versioned, so a future schema change can rotate it deliberately.
    """
    brief = proposal.get("project_brief") or {}
    answers: dict[str, str] = {}
    sections = proposal.get("project_proposal")
    if isinstance(sections, dict):
        for items in sections.values():
            if not isinstance(items, list):
                continue
            for item in items:
                if isinstance(item, dict) and item.get("id"):
                    answers[str(item["id"])] = str(item.get("answer") or "")
    payload = {
        "fp_version": 1,
        "brief": {str(k): brief.get(k)
                  for k in sorted(brief, key=str) if k != "assumptions"},
        "answers": {k: answers[k] for k in sorted(answers)},
    }
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                      default=str)
    return "fp1:" + hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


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
    # PB-04: a standard run must not inherit a quick map's state. The quick
    # marker used to survive the transition, so a standard run that stopped
    # early could be announced as a complete quick design. Fresh rebuild is
    # the safe side of the transition (the alternative -- rejecting -- just
    # moves the decision to the caller).
    if resume and blueprint_mode(data) == "quick":
        say("  ! the existing blueprint is a quick map - starting fresh so "
            "the standard design is built on standard state only")
        data = blank_blueprint()
    # The cap applies to this run; the checkpoint records the lifetime cost.
    budget = Budget(max_calls, spent_before=data["progress"].get("calls_used", 0))

    brief = proposal.get("project_brief") or {}
    name = brief.get("project_name") or "(unknown)"
    if not brief:
        say("  ! this proposal has no project_brief - deriving everything from the answers")

    # Resuming onto a blueprint built from a different project would silently
    # blend two designs together; so would resuming onto one built from an
    # older text of the SAME project (PB-03): the fingerprint of the brief
    # and the confirmed answers is stored with the checkpoint and compared
    # here. A checkpoint from before fingerprints existed falls back to the
    # name check only, and carries its fingerprint from its next save on.
    fingerprint = proposal_fingerprint(proposal)
    previous = (data.get("source") or {}).get("project_name")
    previous_fp = (data.get("source") or {}).get("fingerprint")
    stale = previous and data["progress"]["completed"] and (
        previous != name
        or (previous_fp is not None and previous_fp != fingerprint))
    if stale:
        if previous != name:
            say(f'  ! existing blueprint is for "{previous}", not "{name}" '
                f"- starting fresh")
        else:
            say("  ! the proposal changed since this blueprint was started "
                "(same name) - starting fresh so the design matches it")
        data = blank_blueprint()

    data["source"] = {
        "proposal_path": proposal_path,
        "project_name": name,
        "project_type": brief.get("project_type"),
        "proposal_score": (proposal.get("audit") or {}).get("status"),
        "fingerprint": fingerprint,
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    # The authoritative mode stamp (PB-04): consumers branch on this, never
    # on the historical presence of a telemetry key.
    data["mode"] = "standard"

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
            budget, path, say, "modules", retry_failed, should_stop=should_stop,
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
            budget, path, say, "classes", retry_failed, should_stop=should_stop,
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
            budget, path, say, "method batches", retry_failed, should_stop=should_stop,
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
            budget, path, say, "table batches", retry_failed, should_stop=should_stop,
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
            budget, path, say, "ui", retry_failed, should_stop=should_stop,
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
            budget, path, say, "modules", retry_failed, should_stop=should_stop,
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
            budget, path, say, "use case batches", retry_failed, should_stop=should_stop,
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



# ══════════════════════════════════════════════════════════════════════
#  Fast Mode - the quick path (FB)
# ══════════════════════════════════════════════════════════════════════

# The spec's budget line for the quick map: one call is the design, three is
# the hard ceiling when the API misbehaves. The seconds ceiling comes from
# the same table: 420s for the whole blueprint stage.
QUICK_DEFAULT_MAX_CALLS = 3
QUICK_DEFAULT_MAX_SECONDS = 420


def quick_blueprint(
    proposal: dict,
    *,
    path: str = BLUEPRINT_PATH,
    proposal_path: str | None = None,
    max_calls: int = QUICK_DEFAULT_MAX_CALLS,
    max_seconds: float = QUICK_DEFAULT_MAX_SECONDS,
    budget: Budget | None = None,
    progress=None,
    should_stop: Callable[[], bool] | None = None,
) -> dict:
    """
    The Fast Mode blueprint: one model call, at most twelve pages, a site.

    Where `build_blueprint` walks nine stages over ~30 units (40-90 calls,
    60-150 minutes), quick buys the whole design in ONE call with a compact
    schema anchored on the wheel's ten page templates, then expands it
    rule-based into the same blueprint schema the standard stages produce.
    The compiler and the assembler cannot tell a quick run happened - the
    output is just a smaller, valid blueprint.

    Degradation is the design, not a failure mode: whenever the model said
    nothing usable - the call failed, the budget ran out, the reply missed
    pages or entities - the gap is filled from the default profile and the
    fact is recorded in `data["quick"]` with `degraded: true`. There is no
    infinite retry and no complete failure: quick always returns a
    blueprint, either from the model's map or from the template defaults.

    `budget`, when given, is any object with the standard Budget protocol
    (`take()`, `exhausted`, `total`); the session passes the run-wide Budget
    so quick spends from the same purse as every other stage. The seconds
    cap is enforced locally against `max_seconds` (spec: 420s).

    A quick blueprint always starts fresh and overwrites `path`.
    """
    def say(message: str):
        if progress:
            progress(message)

    def stopped() -> bool:
        return bool(should_stop and should_stop())

    started = time.monotonic()
    # The floor only guards a zero or negative caller config; the spec's
    # default is 420s. Tests drive the cap with fractions of a second.
    deadline = started + max(0.05, float(max_seconds))

    data = blank_blueprint()

    brief = proposal.get("project_brief") or {}
    name = brief.get("project_name") or "(unknown)"
    data["source"] = {
        "proposal_path": proposal_path,
        "project_name": name,
        "project_type": brief.get("project_type"),
        "proposal_score": (proposal.get("audit") or {}).get("status"),
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "mode": "quick",
    }
    # The authoritative mode stamp (PB-04).
    data["mode"] = "quick"

    if budget is None:
        budget = Budget(max_calls=max_calls)

    degraded: list[str] = []
    quick_map: dict | None = None
    attempts = 0
    calls_made = 0  # what QUICK spent - the purse may be shared run-wide
    last_error = ""

    # Numbered announcements, same contract as `build_blueprint`: the session
    # parses "[n/m] label" into the stage bar's counter. Without them the bar
    # renders the bare stage name for the whole stage -- the owner reads that
    # as "Lazarus stopped reporting where it is".
    say("[1/4] drawing the quick map (one call)...")

    while quick_map is None:
        if attempts == 0 and stopped():
            degraded.append("stopped by request - filled from the templates")
            break
        if attempts and (stopped() or budget.exhausted or budget.walled
                         or time.monotonic() >= deadline):
            if stopped():
                degraded.append("stopped by request mid-map - filled from "
                                "the templates")
            elif time.monotonic() >= deadline:
                degraded.append(f"seconds budget of {int(max_seconds)}s ran "
                                f"out - filled from the templates")
            elif budget.walled:
                degraded.append("the API is rate limiting - filled from the "
                                "templates")
            else:
                degraded.append(f"call budget of {budget.max_calls} ran out "
                                f"- filled from the templates")
            break
        if not budget.take():
            degraded.append(f"call budget of {budget.max_calls} ran out "
                            f"- filled from the templates")
            break
        attempts += 1
        calls_made += 1
        try:
            quick_map = build_quick_map(proposal)
        except AIError as exc:
            last_error = str(exc)
            say(f"  ! quick map call {attempts} failed: {last_error}")

    if quick_map is None:
        # No usable map from the model - the rule-based path is the whole
        # reason quick never comes back empty-handed.
        if attempts and last_error:
            degraded.append(f"no usable map after {attempts} call(s): "
                            f"{last_error}")
        quick_map = default_quick_map(proposal)

    # This step is where the map's entities become real tables and pages --
    # the quick run's version of the standard loop's sixth stage, so the
    # label deliberately matches what the owner already knows by name.
    say("[2/4] mapping entities onto tables...")
    reasons = apply_quick_map(data, quick_map)
    degraded.extend(reasons)

    say("[3/4] running the quick gate...")
    gate = validate_quick(data)
    if errors_of(gate):
        degraded.append(f"quick gate failed with {gate['error_count']} "
                        f"error(s) - the design needs the standard run")

    say("[4/4] validating and saving the blueprint...")
    result = validate(data)
    if errors_of(result):
        degraded.append(f"validation reports {result['error_count']} "
                        f"error(s) after synthesis")

    elapsed = time.monotonic() - started
    data["quick"] = {
        "mode": "quick",
        "calls": calls_made,
        "budget_total": budget.total,
        "attempts": attempts,
        "seconds": round(elapsed, 1),
        "max_seconds": int(max_seconds),
        "degraded": bool(degraded),
        "degraded_reasons": degraded,
        "pages": len((data.get("ui") or {}).get("screens") or []),
        "entities": len(entity_classes(data)),
        "gate": {
            "status": gate["status"],
            "checks": gate["checks"],
            "error_count": gate["error_count"],
            "warning_count": gate["warning_count"],
        },
    }
    data["progress"]["completed"] = ["quick"]
    data["progress"]["calls_used"] = budget.total
    save_blueprint(data, path)

    say(f'  quick: {data["quick"]["pages"]} pages, '
        f'{data["quick"]["entities"]} entities, '
        f'{calls_made} call(s), {elapsed:.0f}s'
        + (" - degraded" if degraded else ""))
    return data
