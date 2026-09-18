"""
T7.1 split contract: `blueprint_engine` is a facade over four modules.

The refactor must be invisible to every consumer. Two guarantees are locked
here:

  * Surface -- the pre-split module exported exactly 120 top-level names;
    the facade re-exports all of them, and every moved symbol IS the very
    object of its home module (no copies, no wrappers, no drift).
  * Behavior -- a real cross-module pass through the facade namespace only
    (`bp.`): the store roundtrip, the Budget, the quota wall classifier, the
    unit driver with its stop contract, and deterministic validation plus the
    report over the canonical reference ROM.

If someone later edits the facade and silently drops a re-export, or "helps"
by wrapping a function, these tests go red before any consumer does.
"""

import threading
import time

import pytest

from lazarus.engine import blueprint_engine as bp
from lazarus.engine import blueprint_stages, blueprint_store
from lazarus.engine import blueprint_units, blueprint_validate
from lazarus.engine import reference_rom

# The pre-split surface, frozen. Home modules for every moved symbol.
_STORE = ["BLANK_PATH", "BLUEPRINT_PATH", "METHOD_BATCH", "QUOTA_WALL",
          "TABLE_BATCH", "USECASE_BATCH", "MAX_UNIT_ATTEMPTS", "_QUOTA_MARKS",
          "_is_quota_error", "Budget", "blank_blueprint", "load_blueprint",
          "save_blueprint", "is_done", "mark_done", "mark_failed",
          "attempts_on", "forget", "exhausted_units", "clear_attempts",
          "_batches", "classes_of", "class_by_id", "entity_classes",
          "all_method_ids", "_method_batches", "_table_batches",
          "_usecase_batches", "unit_for_method", "unit_for_table",
          "unit_for_usecase"]
_UNITS = ["BudgetSkipped", "MAX_WORKERS", "_IDENT", "_ident", "_clean",
          "_as_list", "_str_list", "_context_block", "_architecture_block",
          "_class_roster", "_enum_roster", "_method_roster", "_notes_block",
          "_TYPE_RULE", "_run_units"]
_STAGES = ["_SYSTEM", "_TOKENS", "_proposal_digest", "_CONTEXT_SHAPE",
           "_ARCH_SHAPE", "_INVENTORY_SHAPE", "_CLASS_SHAPE", "_METHOD_SHAPE",
           "_TABLE_SHAPE", "_UI_SHAPE", "_API_SHAPE", "_USECASE_SHAPE",
           "_HTTP_METHODS", "_VISIBILITY", "_REL_KINDS", "_STEREOTYPES",
           "build_context", "build_architecture", "build_inventory",
           "_apply_inventory", "build_class_detail", "_apply_class_detail",
           "build_methods", "_apply_methods", "build_tables", "_apply_tables",
           "build_ui", "build_api", "_apply_api", "build_use_cases",
           "_apply_use_cases"]
_VALIDATE = ["_CONTAINERS", "_PRIMITIVES", "_TYPE_TOKEN", "_issue",
             "_type_names", "_known_types", "_check_types",
             "_check_references", "_check_structure", "_check_contracts",
             "_check_data_model", "_check_api_and_flows", "_check_scope",
             "errors_of", "validate", "_rebuild", "_apply_rebuild", "repair"]
_FACADE_OWN = ["MAX_REPAIR_ROUNDS", "STAGES", "STAGE_COUNT",
               "blueprint_report", "remaining_units", "build_blueprint"]
_PASSTHROUGH = ["annotations", "json", "os", "re", "threading", "time",
                "Callable", "ThreadPoolExecutor", "as_completed", "paths",
                "AIError", "PLACEHOLDERS", "STATS", "ask_json",
                "atomic_write", "contains", "_Stopped", "iter_items",
                "normalize_text"]

HOME = ({n: blueprint_store for n in _STORE}
        | {n: blueprint_units for n in _UNITS}
        | {n: blueprint_stages for n in _STAGES}
        | {n: blueprint_validate for n in _VALIDATE})
REQUIRED = sorted(HOME) + _FACADE_OWN + _PASSTHROUGH


# ══════════════════════════════════════════════════════════════════════
#  Surface: the facade IS the old module's namespace
# ══════════════════════════════════════════════════════════════════════

def test_the_facade_exports_the_entire_pre_split_surface():
    missing = [n for n in REQUIRED if not hasattr(bp, n)]
    assert not missing, (f"facade lost {len(missing)} of {len(REQUIRED)} "
                         f"names, first few: {missing[:6]}")


def test_every_moved_symbol_is_the_home_modules_object():
    copies = [n for n, home in HOME.items()
              if getattr(bp, n) is not getattr(home, n)]
    assert not copies, (f"{len(copies)} symbols are re-bound copies, not the "
                        f"home module's object: {copies[:6]}")


def test_the_surface_count_is_frozen_against_silent_shrinkage():
    exported = {n for n in vars(bp) if not n.startswith("__")}
    lost = set(REQUIRED) - exported
    assert not lost, f"surface shrank; lost: {sorted(lost)}"


# ══════════════════════════════════════════════════════════════════════
#  Behavior: one real pass across all four modules, facade namespace only
# ══════════════════════════════════════════════════════════════════════

def test_store_roundtrip_budget_and_quota_wall(tmp_path):
    path = str(tmp_path / "bp.json")
    data = bp.blank_blueprint()
    bp.save_blueprint(data, path)
    loaded = bp.load_blueprint(path)
    assert loaded["progress"]["completed"] == []

    bp.mark_done(loaded, "class:Post")
    bp.mark_failed(loaded, "class:Comment", "bad JSON", transient=False)
    assert bp.attempts_on(loaded, "class:Comment") == 1
    assert bp.is_done(loaded, "class:Post")
    # one failure is not the end: exhaustion means attempts >= MAX_UNIT_ATTEMPTS
    assert bp.exhausted_units(loaded) == {}
    bp.mark_failed(loaded, "class:Comment", "bad JSON again", transient=False)
    assert bp.exhausted_units(loaded) == {"class:Comment": "bad JSON again"}
    # a plain resume unblocks exactly the exhausted units, none else
    assert bp.clear_attempts(loaded) == 1
    assert bp.exhausted_units(loaded) == {}
    bp.save_blueprint(loaded, path)
    assert bp.load_blueprint(path)["progress"]["completed"] == ["class:Post"]

    budget = bp.Budget()
    assert budget.take() and budget.total == 1
    budget.refund(1)
    assert budget.total == 0
    for _ in range(bp.QUOTA_WALL):
        budget.hit_quota()
    assert budget.walled
    budget.clear_quota()
    assert not budget.walled

    assert bp._is_quota_error(bp.AIError("HTTP 429: too many requests"))
    assert not bp._is_quota_error(bp.AIError("reply was not valid JSON"))


def test_the_unit_driver_runs_checkpoints_and_stops_through_the_facade(
        tmp_path):
    path = str(tmp_path / "bp.json")
    data = bp.blank_blueprint()
    units = [(f"m{i}", i) for i in range(4)]
    calls, applied = [], []

    def worker(payload):
        calls.append(payload)
        return {"ok": payload}

    done = bp._run_units(data, units, worker,
                         lambda d, p, r: applied.append(p),
                         bp.Budget(), path)
    assert done == 4 and sorted(calls) == [0, 1, 2, 3]
    # parallel pool -- completion order is the pool's, the set is ours
    assert sorted(bp.load_blueprint(path)["progress"]["completed"]) == [
        f"m{i}" for i in range(4)]

    # a resume must not re-run a checkpointed unit
    again = bp._run_units(bp.load_blueprint(path), units, worker,
                          lambda d, p, r: None, bp.Budget(), path)
    assert again == 0

    # and the stop contract holds through the facade: the first wave runs,
    # nothing queued past the request does (same choreography as the
    # regression lock in test_stop_signal -- block the wave, then stop)
    gate = threading.Event()
    stop = {"on": False}
    calls = []
    fresh = bp.blank_blueprint()
    units6 = [(f"m{i}", i) for i in range(6)]

    def blocking_worker(payload):
        calls.append(payload)
        gate.wait(timeout=5)
        return {"ok": payload}

    box = {}
    th = threading.Thread(target=lambda: box.update(
        done=bp._run_units(fresh, units6, blocking_worker,
                           lambda d, p, r: None, bp.Budget(),
                           str(tmp_path / "bp2.json"), None,
                           should_stop=lambda: stop["on"])))
    th.start()
    deadline = time.time() + 5
    while len(calls) < 3 and th.is_alive() and time.time() < deadline:
        time.sleep(0.005)
    stop["on"] = True
    gate.set()
    th.join(timeout=10)
    assert not th.is_alive(), "the stage hung after the stop"
    assert box["done"] == 3
    assert sorted(calls) == [0, 1, 2], calls  # the payloads of the first wave
    assert not bp.is_done(fresh, "m3"), "a queued unit ran after the stop"
    assert bp.attempts_on(fresh, "m3") == 0


def test_validate_and_report_over_the_reference_rom():
    data = reference_rom.blueprint()
    validation = bp.validate(data)
    assert validation["status"] == "ok"
    assert bp.errors_of(validation) == []

    report = bp.blueprint_report(data)
    assert report["classes"] == len(bp.classes_of(data))
    assert report["errors"] == 0
    assert report["status"] == "ok"
    assert report["modules"] == len(
        (data.get("architecture") or {}).get("modules") or [])


def test_the_prompt_kit_is_reachable_and_pure():
    data = reference_rom.blueprint()
    block = bp._architecture_block(data)
    assert isinstance(block, str) and block.strip()
    digest = bp._proposal_digest({
        "project_proposal": {"overview": [{"id": "ov1",
                                           "answer": "a tiny blog engine"}]},
    })
    assert "ov1" in digest and "a tiny blog engine" in digest
