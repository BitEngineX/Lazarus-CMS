#!/usr/bin/env python3
"""
Lazarus Engine test suite.

Two layers:

  OFFLINE   deterministic checks of parsing, storage and the quality gates.
            No API calls, runs in under a second.

  SCENARIOS 12 different user requests driven end to end through the real
            pipeline, then inspected for the faults the old engine produced:
            unanswered questions, placeholder wording, mixed languages,
            scope contradictions and stack drift.

Usage -- as a module, from `src/`, because the engine's imports are relative:

    python -m lazarus.engine.test_runner --offline      only the fast checks
    python -m lazarus.engine.test_runner                everything (needs network)
    python -m lazarus.engine.test_runner --only 1,4,12  selected scenarios

The offline layer is also the one place the CMS test suite does not cover: it
checks the engine on its own terms, while `lazarus-cms/tests/` checks what the
CMS does with it. Both are expected to be green.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time

# The Windows console defaults to cp1252, which raises UnicodeEncodeError the
# moment Persian or Arabic text is printed. Force UTF-8 so non-Latin proposals
# can be displayed at all.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except (AttributeError, OSError):
        pass

# Scratch space for the harness's artifacts. It used to live next to this
# file -- inside the package -- so a run littered src/, and installed, wrote
# into site-packages. The tempdir is outside both worlds.
OUTPUT_DIR = os.path.join(tempfile.gettempdir(), "lazarus_engine_test_output")

results: list[tuple[str, bool, str]] = []


def record(name: str, passed: bool, detail: str = "") -> bool:
    results.append((name, passed, detail))
    tag = "PASS" if passed else "FAIL"
    print(f"  [{tag}] {name}" + (f" - {detail}" if detail else ""), flush=True)
    return passed


def banner(text: str) -> None:
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70, flush=True)


# ══════════════════════════════════════════════════════════════════════
#  OFFLINE
# ══════════════════════════════════════════════════════════════════════


def test_offline() -> None:
    banner("OFFLINE CHECKS (no API calls)")

    from .lib import extract_json, extract_json_array
    from .proposal_engine import (
        blank_proposal, count_questions, count_unanswered, gate_answer,
        item_by_id, load_proposal, normalize_text, quality_report,
        render_markdown, save_proposal,
    )

    # ── JSON extraction ───────────────────────────────────────────────
    print("\n  -- JSON extraction --")
    cases = [
        ("plain array", '[{"a":1}]', "array", [{"a": 1}]),
        ("fenced", '```json\n[{"a":1}]\n```', "array", [{"a": 1}]),
        ("prose around", 'Sure! Here you go:\n[{"a":1}]\nHope that helps.', "array", [{"a": 1}]),
        ("trailing comma", '[{"a":1},]', "array", [{"a": 1}]),
        ("object", '{"answers":[{"id":"x"}]}', "object", {"answers": [{"id": "x"}]}),
        ("nested brackets in string",
         '{"answer":"use arr[0] and list[1]"}', "object",
         {"answer": "use arr[0] and list[1]"}),
    ]
    for label, raw, want, expected in cases:
        got = extract_json(raw, want=want)
        record(f"extract_json: {label}", got == expected, f"got {got!r}")

    # This is the case the original parser got wrong: find('[') .. rfind(']')
    # spans from the bracket inside the string to the very last bracket.
    tricky = 'Here: [{"answer":"see items[2] below"}] done'
    record(
        "extract_json: bracket inside a string value",
        extract_json_array(tricky) == [{"answer": "see items[2] below"}],
        f"got {extract_json_array(tricky)!r}",
    )
    record("extract_json: garbage returns None", extract_json("no json here") is None)
    record("extract_json: empty returns None", extract_json("") is None)

    # ── Schema ────────────────────────────────────────────────────────
    print("\n  -- Schema --")
    blank = blank_proposal()
    total = count_questions(blank)
    record("blank template has 58 questions", total == 58, f"got {total}")
    record("blank has 58 unanswered", count_unanswered(blank) == 58)

    from . import proposal_engine
    ids = [i["id"] for _, i in proposal_engine.iter_items(blank)]
    record("every question has an id", all(ids), f"{len(ids)} ids")
    record("ids are unique", len(set(ids)) == len(ids), f"{len(set(ids))} unique")
    record("lookup by id works", item_by_id(blank, "ts3") is not None)

    # ── Text normalisation ────────────────────────────────────────────
    print("\n  -- Normalisation --")
    record(
        "Arabic yeh becomes Persian yeh",
        normalize_text("\u064a\u0643") == "\u06cc\u06a9",
    )
    record(
        "Arabic-Indic digits become Persian digits",
        normalize_text("\u0661\u0662") == "\u06f1\u06f2",
    )
    record("whitespace collapses", normalize_text("a   b\n\n\n\nc") == "a b\n\nc")

    # ── Quality gates ─────────────────────────────────────────────────
    print("\n  -- Quality gates --")
    long_ok = "We will use PostgreSQL 16 as the primary datastore because it gives us transactional integrity for orders."

    gate_cases = [
        ("empty answer flagged", "dm1", "", {}, True),
        ("short answer flagged", "ov1", "A blog.", {}, True),
        ("placeholder flagged", "tb1",
         "No specific deadline provided. Please share your target date so we can plan.", {}, True),
        ("question-back flagged", "tb2",
         "We would need to understand your needs better. What budget did you have in mind?", {}, True),
        ("indecision flagged", "ts2",
         "You could use Next.js or Astro or plain HTML, whichever suits the team best today.",
         {}, True),
        ("good answer passes", "ts3", long_ok,
         {"stack": {"database": "PostgreSQL"}}, False),
    ]
    for label, qid, answer, brief, should_flag in gate_cases:
        issues = gate_answer("technology_stack", {"id": qid, "answer": answer}, brief)
        record(f"gate: {label}", bool(issues) == should_flag, "; ".join(issues)[:60])

    # The exact contradiction the old engine shipped: payments promised in the
    # stack section while the brief says there are none.
    issues = gate_answer(
        "technology_stack",
        {"id": "ts5", "answer": "We will integrate the Zarinpal payment gateway for online payments and Google Analytics for traffic."},
        {"has_payments": False},
    )
    record("gate: payment/scope contradiction caught", bool(issues), "; ".join(issues)[:70])

    issues = gate_answer(
        "constraints",
        {"id": "con4", "answer": "Out of scope includes e-commerce functionality, branding work and mobile app development entirely."},
        {"has_payments": True},
    )
    record("gate: 'e-commerce out of scope' vs payments caught", bool(issues), "; ".join(issues)[:70])

    issues = gate_answer(
        "technology_stack",
        {"id": "ts3", "answer": "We will store everything in MongoDB because the document model fits our content nicely here."},
        {"stack": {"database": "PostgreSQL"}},
    )
    record("gate: stack drift caught", bool(issues), "; ".join(issues)[:70])

    issues = gate_answer(
        "overview",
        {"id": "ov2", "answer": "This project solves the lack of a proper online presence for the business and its customers today."},
        {"content_language": "Persian"},
    )
    record("gate: wrong language caught", bool(issues), "; ".join(issues)[:70])

    issues = gate_answer(
        "data_model",
        {"id": "dm2", "answer": "جدول Product شامل id, title, slug, price, created_at و updated_at است."},
        {"content_language": "Persian"},
    )
    record("gate: Latin identifiers in Persian text allowed", not issues, "; ".join(issues)[:70])

    # ── Storage ───────────────────────────────────────────────────────
    print("\n  -- Storage --")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    tmp_path = os.path.join(OUTPUT_DIR, "_storage_test.json")

    data = blank_proposal()
    data["project_brief"] = {"project_name": "Storage Test", "stack": {}}
    item = item_by_id(data, "ov1")
    assert item is not None
    item["answer"] = "A test project used purely to verify that saving and loading works correctly."
    save_proposal(data, tmp_path, markdown=False)

    reloaded = load_proposal(tmp_path)
    got = item_by_id(reloaded, "ov1")
    record("save/load round-trip", got is not None and got["answer"] == item["answer"])
    record("brief survives round-trip",
           (reloaded.get("project_brief") or {}).get("project_name") == "Storage Test")

    # Corrupt file must not crash the loader.
    with open(tmp_path, "w", encoding="utf-8") as fh:
        fh.write('{"project_proposal": {"broken')
    recovered = load_proposal(tmp_path)
    record("corrupt JSON falls back to blank", count_questions(recovered) == 58)

    # Old v1 schema (no ids) must upgrade cleanly.
    legacy = {
        "project_proposal": {
            "overview": [{"question": "What is the name of the project?",
                          "answer": "Legacy Answer"}]
        },
        "confirmed": False,
    }
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(legacy, fh)
    upgraded = load_proposal(tmp_path)
    migrated = item_by_id(upgraded, "ov1")
    record("v1 schema migrates by question text",
           migrated is not None and migrated["answer"] == "Legacy Answer")
    record("migration restores all 58 questions", count_questions(upgraded) == 58)

    os.remove(tmp_path)

    # ── Markdown ──────────────────────────────────────────────────────
    print("\n  -- Markdown --")
    md_path = os.path.join(OUTPUT_DIR, "_render_test.md")
    text = render_markdown(data, md_path)
    record("markdown renders", len(text) > 200, f"{len(text)} chars")
    record("markdown shows the project name", "Storage Test" in text)
    record("markdown marks unanswered questions", "_Not answered yet_" in text)
    os.remove(md_path)

    report = quality_report(data)
    record("quality report counts 58", report["total"] == 58)
    record("quality report scores an empty proposal low", report["score"] < 20,
           f"score {report['score']}")


# ══════════════════════════════════════════════════════════════════════
#  BLUEPRINT (offline - checkpointing and validation must work with no API)
# ══════════════════════════════════════════════════════════════════════


def _broken_blueprint() -> dict:
    """
    A design model with exactly one instance of every fault the validator
    looks for. Hand-built rather than generated, so the expected issue set is
    known and a check that silently stops firing is caught.
    """
    return {
        "schema_version": 1,
        "source": {"project_name": "Broken"},
        "progress": {"completed": [], "failed": {}, "calls_used": 0, "updated_at": None},
        "design_context": {
            "project_name": "Broken",
            "capabilities": [{"id": "cap1", "actor": "user", "statement": "do a thing"}],
            "out_of_scope": ["no newsletter subscriptions"],
        },
        "architecture": {
            "style": "layered",
            "layers": [{"id": "application", "name": "App", "responsibility": "x",
                        "depends_on": []}],
            "modules": [{"id": "m_core", "name": "Core", "responsibility": "x",
                         "layer_span": ["application"], "depends_on": []}],
        },
        "enums": [],
        "classes": [
            {
                "id": "User", "name": "User", "module": "m_core",
                "layer": "application", "stereotype": "entity", "purpose": "a user",
                "extends": "BaseModel",                      # unknown_class
                "implements": [],
                "attributes": [
                    {"name": "id", "type": "int", "visibility": "private",
                     "description": "pk", "nullable": False, "default": None,
                     "constraints": []},
                    {"name": "wallet", "type": "Money", "visibility": "private",
                     "description": "balance", "nullable": False, "default": None,
                     "constraints": []},                      # unknown_type
                ],
                "relationships": [
                    {"kind": "association", "target": "Ghost",  # unknown_class
                     "multiplicity": "1..1", "description": "x"},
                ],
                "methods": [
                    {
                        "id": "User.save", "name": "save", "visibility": "public",
                        "is_static": False, "summary": "", "description": "Persist the user row.",
                        "inputs": [{"name": "flush", "type": "bool", "description": "",
                                    "required": True, "default": None}],  # incomplete_contract
                        "output": {"type": "User", "description": ""},     # incomplete_contract
                        "raises": [], "preconditions": [], "postconditions": [],
                        "side_effects": [], "calls": ["Nowhere.save"],     # unknown_call
                    },
                    {
                        "id": "User.touch", "name": "touch", "visibility": "public",
                        "is_static": False, "summary": "", "description": "tbd",  # placeholder
                        "inputs": [], "output": {"type": "void", "description": "none"},
                        "raises": [], "preconditions": [], "postconditions": [],
                        "side_effects": [], "calls": [],
                    },
                    {"name": "orphan", "summary": "never contracted"},   # missing_contract
                ],
            },
            {
                "id": "Newsletter", "name": "Newsletter", "module": "m_ghost",
                "layer": "nowhere", "stereotype": "entity",              # unknown_module + layer
                "purpose": "handles newsletter subscriptions",           # out_of_scope (warning)
                "extends": None, "implements": [],
                "attributes": [], "relationships": [],
                "methods": [
                    {"id": "Newsletter.send", "name": "send", "visibility": "public",
                     "is_static": False, "summary": "", "description": "Send the newsletter out.",
                     "inputs": [], "output": {"type": "void", "description": "nothing"},
                     "raises": [], "preconditions": [], "postconditions": [],
                     "side_effects": [], "calls": []},
                ],
            },
        ],
        "data_model": {
            "tables": [
                {
                    "name": "users", "maps_to_class": "User", "description": "x",
                    "columns": [{"name": "id", "sql_type": "BIGSERIAL", "nullable": False,
                                 "primary_key": True, "unique": False, "default": None,
                                 "description": "pk"}],
                    "foreign_keys": [{"column": "team_id", "references": "teams.id",
                                      "on_delete": "CASCADE"}],   # bad_foreign_key
                    "indexes": [], "validations": [],
                },
                # Newsletter has no table                              -> missing_table
            ],
        },
        "ui": {"screens": []},
        "api": {
            "endpoints": [
                {"id": "ep1", "module": "m_core", "method": "GET", "path": "/api/users",
                 "purpose": "list", "auth": "public",
                 "handler": "User.listAll",                            # unknown_handler
                 "request": {"fields": []},
                 "response": {"type": "void", "description": "x"}, "status_codes": []},
            ],
        },
        "use_cases": [
            {"id": "uc1", "capability": "cap1", "name": "Do a thing", "actor": "user",
             "trigger": "x", "preconditions": [],
             "main_flow": [{"step": 1, "by": "system", "action": "save",
                            "calls": ["User.vanish"]}],                # unknown_call
             "alternate_flows": [], "postconditions": []},
        ],
        "validation": {"status": "not run", "checked_at": None, "issues": []},
    }


def test_blueprint_offline() -> None:
    banner("BLUEPRINT CHECKS (no API calls)")

    from . import blueprint_engine as bp

    # ── the blank template ────────────────────────────────────────────
    blank = bp.blank_blueprint()
    record("blank blueprint has every section",
           all(k in blank for k in ("design_context", "architecture", "classes",
                                    "data_model", "ui", "api", "use_cases",
                                    "validation", "progress")))
    record("blank blueprint starts with nothing built",
           blank["progress"]["completed"] == [] and blank["progress"]["calls_used"] == 0)
    record("a blank blueprint validates clean",
           bp.validate(bp.blank_blueprint())["error_count"] == 0)

    # ── checkpoint round trip ─────────────────────────────────────────
    path = os.path.join(OUTPUT_DIR, "_blueprint_checkpoint.json")
    data = bp.blank_blueprint()
    for unit in ("context", "architecture", "class:User"):
        bp.mark_done(data, unit)
    bp.save_blueprint(data, path)

    reloaded = bp.load_blueprint(path)
    record("checkpoint survives a save and load",
           all(bp.is_done(reloaded, u) for u in ("context", "architecture", "class:User")))
    record("units not yet built are not marked done", not bp.is_done(reloaded, "class:Order"))

    # A resumed run must skip completed units without spending a single call.
    budget = bp.Budget()
    ran = bp._run_units(
        reloaded,
        [("context", None), ("architecture", None), ("class:User", None)],
        lambda _p: (_ for _ in ()).throw(AssertionError("a completed unit was rebuilt")),
        lambda *_: None,
        budget, path,
    )
    record("resume skips completed units", ran == 0 and budget.spent == 0,
           f"{budget.spent} calls spent")

    # A unit that keeps failing must stop costing calls.
    bp.mark_failed(reloaded, "class:Order", "boom")
    bp.mark_failed(reloaded, "class:Order", "boom again")
    record("repeated failures are counted", bp.attempts_on(reloaded, "class:Order") == 2)
    budget = bp.Budget()
    bp._run_units(
        reloaded, [("class:Order", None)],
        lambda _p: (_ for _ in ()).throw(AssertionError("a burnt-out unit was retried")),
        lambda *_: None, budget, path,
    )
    record("a unit that keeps failing is skipped", budget.spent == 0)
    os.remove(path)

    # ── a rate limit is not the unit's fault ──────────────────────────
    # This is the difference between "the model cannot answer this prompt" and
    # "the API is closed today". Counting the second as the first writes off
    # good units permanently, which is exactly what a resumable design must not do.
    record("a 429 reads as a quota refusal",
           bp._is_quota_error("HTTP 429: FreeUsageLimitError"))
    record("a bad reply does not read as a quota refusal",
           not bp._is_quota_error("class CatalogService produced no methods"))

    walled = bp.blank_blueprint()
    bp.mark_failed(walled, "class:User", "HTTP 429: rate limit exceeded", transient=True)
    bp.mark_failed(walled, "class:User", "HTTP 429: rate limit exceeded", transient=True)
    bp.mark_failed(walled, "class:User", "HTTP 429: rate limit exceeded", transient=True)
    record("quota refusals never burn a unit's attempts",
           bp.attempts_on(walled, "class:User") == 0)

    quota_path = os.path.join(OUTPUT_DIR, "_blueprint_walled.json")
    bp.save_blueprint(walled, quota_path)
    budget = bp.Budget()
    calls = []

    def _refuse(_payload):
        calls.append(1)
        raise bp.AIError("HTTP 429: rate limit exceeded")

    bp._run_units(
        walled, [(f"class:C{i}", None) for i in range(20)],
        _refuse, lambda *_: None, budget, quota_path,
    )
    # The wall rises on the main thread, so calls already dispatched to the
    # other workers still land. The overshoot is bounded by the pool size -
    # what matters is that it is a handful, not all 20.
    ceiling = bp.QUOTA_WALL + bp.MAX_WORKERS
    record("the run stops calling once the API walls it off",
           len(calls) <= ceiling,
           f"{len(calls)} calls made of 20 units (ceiling {ceiling})")
    record("a walled run reports itself walled", budget.walled)
    record("units refused by the wall keep a zero attempt count",
           all(bp.attempts_on(walled, f"class:C{i}") == 0 for i in range(20)))

    # And a resume must therefore retry every one of them.
    retried = []
    budget = bp.Budget()
    bp._run_units(
        bp.load_blueprint(quota_path), [(f"class:C{i}", None) for i in range(20)],
        lambda _p: retried.append(1) or {}, lambda *_: None, budget, quota_path,
    )
    record("a later run retries everything the quota refused",
           len(retried) == 20, f"{len(retried)} of 20 retried")

    # An old checkpoint written before this distinction existed must heal itself.
    poisoned = bp.blank_blueprint()
    poisoned["progress"]["failed"]["class:Old"] = {
        "reason": "failed after 5 attempts: HTTP 429: rate limit exceeded",
        "attempts": 2,
    }
    bp.save_blueprint(poisoned, quota_path)
    healed = bp.load_blueprint(quota_path)
    record("an old checkpoint's quota failures are reclassified on load",
           bp.attempts_on(healed, "class:Old") == 0
           and healed["progress"]["failed"]["class:Old"]["transient"])
    os.remove(quota_path)

    # A genuine content failure still counts, or nothing ever gives up.
    budget = bp.Budget()
    content_path = os.path.join(OUTPUT_DIR, "_blueprint_content.json")
    bad = bp.blank_blueprint()
    bp._run_units(
        bad, [("class:Empty", None)],
        lambda _p: (_ for _ in ()).throw(bp.AIError("class Empty produced no methods")),
        lambda *_: None, budget, content_path,
    )
    record("a content failure still counts against the unit",
           bp.attempts_on(bad, "class:Empty") == 1 and not budget.walled)
    os.remove(content_path)

    # ── budget ────────────────────────────────────────────────────────
    budget = bp.Budget(3)
    taken = [budget.take() for _ in range(5)]
    record("budget stops at the cap", taken == [True, True, True, False, False])
    record("budget reports being exhausted", budget.exhausted and budget.spent == 3)

    # The cap is per run, but the cost written to the checkpoint is cumulative -
    # otherwise a resume would report the whole blueprint as costing whatever
    # the last run happened to spend, and the resume saving could not be measured.
    budget = bp.Budget(3, spent_before=75)
    budget.take()
    record("the cap counts this run only", budget.spent == 1)
    record("the checkpoint counts every run", budget.total == 76)

    # ── resuming must not re-buy work ─────────────────────────────────
    # The promise of the checkpoint is that N capped runs cost exactly what one
    # uncapped run costs. Driving _run_units with a counting worker proves the
    # accounting without spending a call on it.
    units = [(f"class:U{i}", i) for i in range(12)]

    def _count(seen):
        def worker(payload):
            seen.append(payload)
            return {"ok": payload}
        return worker

    one_shot, one_path = [], os.path.join(OUTPUT_DIR, "_blueprint_oneshot.json")
    whole = bp.blank_blueprint()
    budget = bp.Budget()
    bp._run_units(whole, units, _count(one_shot), lambda *_: None, budget, one_path)
    uncapped_cost = budget.total

    staged, staged_path = [], os.path.join(OUTPUT_DIR, "_blueprint_staged.json")
    piecemeal = bp.blank_blueprint()
    runs = 0
    while not all(bp.is_done(piecemeal, key) for key, _ in units) and runs < 20:
        runs += 1
        carried = bp.Budget(4, spent_before=piecemeal["progress"]["calls_used"])
        bp._run_units(piecemeal, units, _count(staged), lambda *_: None,
                      carried, staged_path)
        piecemeal = bp.load_blueprint(staged_path)
        if not carried.spent:
            break

    record("capped runs cost exactly what one uncapped run costs",
           len(staged) == len(one_shot) == 12,
           f"{len(staged)} calls staged over {runs} runs vs {len(one_shot)} in one go")
    record("no unit is ever built twice across resumes",
           sorted(staged) == sorted(one_shot) == list(range(12)))
    record("the checkpoint totals every run's calls",
           piecemeal["progress"]["calls_used"] == uncapped_cost == 12,
           f'{piecemeal["progress"]["calls_used"]} recorded vs {uncapped_cost}')
    for leftover in (one_path, staged_path):
        if os.path.exists(leftover):
            os.remove(leftover)

    record("type parser unwraps containers",
           bp._type_names("list<map<string, User>>") == ["string", "User"])
    record("type parser handles a bare type", bp._type_names("Order") == ["Order"])

    # ── validation catches every planted fault ────────────────────────
    broken = _broken_blueprint()
    result = bp.validate(broken)
    kinds = {}
    for issue in result["issues"]:
        kinds[issue["kind"]] = kinds.get(issue["kind"], 0) + 1

    expected = ["unknown_type", "unknown_class", "unknown_call", "unknown_layer",
                "unknown_module", "unknown_handler", "missing_table",
                "bad_foreign_key", "missing_contract", "incomplete_contract",
                "placeholder", "out_of_scope", "no_primary_key"]
    for kind in expected:
        if kind == "no_primary_key":
            continue  # the planted table has one; covered separately below
        record(f"validation catches {kind}", kinds.get(kind, 0) >= 1,
               f"{kinds.get(kind, 0)} found")

    record("validation reports failed when references do not resolve",
           result["status"] == "failed")
    record("scope overlap is a warning, not a blocking error",
           all(i["severity"] == "warning" for i in result["issues"]
               if i["kind"] == "out_of_scope"))
    record("errors_of drops warnings",
           len(bp.errors_of(result)) == result["error_count"] < result["issue_count"])

    # A missing primary key is its own check, so give it its own table.
    pkless = _broken_blueprint()
    pkless["data_model"]["tables"][0]["columns"][0]["primary_key"] = False
    record("validation catches no_primary_key",
           any(i["kind"] == "no_primary_key" for i in bp.validate(pkless)["issues"]))

    # ── issues point at a unit that can actually be rebuilt ───────────
    rebuildable = {"class", "methods", "tables", "api", "usecases", "ui"}
    misfiled = [i["unit"] for i in bp.errors_of(result)
                if i["unit"].partition(":")[0] not in rebuildable]
    record("every error names a repairable unit", not misfiled, "; ".join(misfiled[:3]))

    fixed = _broken_blueprint()
    fixed["classes"][0]["extends"] = None
    fixed["classes"][0]["attributes"][1]["type"] = "decimal"
    fixed["classes"][0]["relationships"] = []
    fixed["classes"][0]["methods"][0]["calls"] = []
    fixed["classes"][0]["methods"][0]["inputs"][0]["description"] = "flush immediately"
    fixed["classes"][0]["methods"][0]["output"]["description"] = "the saved user"
    fixed["classes"][0]["methods"][1]["description"] = "Update the modified timestamp."
    fixed["classes"][0]["methods"].pop()
    fixed["classes"][1]["module"] = "m_core"
    fixed["classes"][1]["layer"] = "application"
    fixed["classes"][1]["purpose"] = "a broadcast message"
    fixed["data_model"]["tables"][0]["foreign_keys"] = []
    fixed["data_model"]["tables"].append({
        "name": "newsletters", "maps_to_class": "Newsletter", "description": "x",
        "columns": [{"name": "id", "sql_type": "BIGSERIAL", "nullable": False,
                     "primary_key": True, "unique": False, "default": None,
                     "description": "pk"}],
        "foreign_keys": [], "indexes": [], "validations": [],
    })
    fixed["api"]["endpoints"][0]["handler"] = "User.save"
    fixed["use_cases"][0]["main_flow"][0]["calls"] = ["User.save"]
    clean = bp.validate(fixed)
    record("a consistent model validates ok", clean["status"] == "ok",
           f'{clean["error_count"]} errors: '
           + "; ".join(i["detail"] for i in bp.errors_of(clean)[:2]))

    # ── fail closed ───────────────────────────────────────────────────
    half_built = bp.blank_blueprint()
    half_built["classes"] = [{
        "id": "User", "name": "User", "module": "m_core", "layer": "application",
        "stereotype": "service", "purpose": "x", "extends": None, "implements": [],
        "attributes": [], "relationships": [],
        "methods": [{"name": "save", "summary": "not contracted yet"}],
    }]
    half_built["architecture"] = {
        "style": "layered",
        "layers": [{"id": "application", "name": "App", "responsibility": "x",
                    "depends_on": []}],
        "modules": [{"id": "m_core", "name": "Core", "responsibility": "x",
                     "layer_span": [], "depends_on": []}],
    }
    record("a model with uncontracted methods never reports ok",
           bp.validate(half_built)["status"] != "ok")

    stub = bp.blank_blueprint()
    stub["architecture"] = {"style": "layered", "layers": [],
                            "modules": [{"id": "m_core"}, {"id": "m_shop"}]}
    record("remaining_units counts work still to do", bp.remaining_units(stub) > 0,
           f"{bp.remaining_units(stub)} left")


# ══════════════════════════════════════════════════════════════════════
#  COMPILER (offline - the compiler makes no API calls, so all of it)
# ══════════════════════════════════════════════════════════════════════

_MISSING = object()


def _resolve(doc: object, pointer: str) -> object:
    """
    RFC 6901 lookup, returning _MISSING rather than raising when it does not
    land. A symbol table whose pointers miss is worse than no symbol table:
    every reader would silently substitute nothing for a class definition.
    """
    node = doc
    for raw in pointer.lstrip("/").split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, list):
            if not token.isdigit() or int(token) >= len(node):
                return _MISSING
            node = node[int(token)]
        elif isinstance(node, dict):
            if token not in node:
                return _MISSING
            node = node[token]
        else:
            return _MISSING
    return node


def _stable(program: dict) -> str:
    """
    A program as comparable text, with the two clocks removed.

    Compiling is meant to be a pure function of the blueprint. `compiled_at`
    and `checked_at` are the only fields that are not, so they are the only
    ones nulled - blanking anything else would be hiding the failure this
    check exists to find.
    """
    clone = json.loads(json.dumps(program, ensure_ascii=False))
    clone.get("source", {})["compiled_at"] = None
    clone.get("validation", {})["checked_at"] = None
    return json.dumps(clone, ensure_ascii=False, sort_keys=True)


def test_compiler_offline() -> None:
    """
    Everything the compiler claims, checked for free.

    The blueprint stage needs the API and dies with the quota. The compiler
    deliberately does not: it is arithmetic over a blueprint, so the whole of
    it can be proven here, today, with the quota at zero.
    """
    banner("COMPILER CHECKS (no API calls)")

    from . import blueprint_engine as be
    from . import compiler_engine as ce
    from . import isa
    from . import reference_rom

    # ── the fixture ───────────────────────────────────────────────────
    bp = reference_rom.blueprint()
    report = be.validate(bp)
    record("reference ROM validates clean", report["status"] == "ok",
           f'{report["error_count"]} errors: '
           + "; ".join(i["detail"] for i in be.errors_of(report)[:2]))

    # Tests mutate what they are handed. A shared module-level dict would
    # carry one test's edit into the next as a phantom failure.
    count = len(bp["classes"])
    bp["classes"].pop()
    record("reference ROM hands out a fresh copy each time",
           len(reference_rom.blueprint()["classes"]) == count)
    bp = reference_rom.blueprint()

    # ── compiling ─────────────────────────────────────────────────────
    program = ce.compile_blueprint(bp)
    ins = program["instructions"]
    record("the reference ROM compiles", bool(ins),
           f'{len(ins)} instructions, {program["stats"]["files"]} files')
    record("the compiled program is legal",
           program["validation"]["status"] == "ok",
           "; ".join(program["validation"]["issues"][:2]))
    record("compiling twice gives byte-identical programs",
           _stable(program) == _stable(ce.compile_blueprint(reference_rom.blueprint())))
    record("addresses are contiguous from zero",
           [i["addr"] for i in ins] == list(range(len(ins))))
    record("every instruction carries a token estimate",
           all(i["est_tokens"] > 0 for i in ins),
           f'~{program["stats"]["est_tokens"]:,} tokens for the whole build')

    # ── load/store discipline ─────────────────────────────────────────
    # reads and writes are the only source of truth for ordering. If that
    # holds, the schedule is derived; if it does not, it is a guess wearing a
    # topological sort as a costume.
    writers: dict[str, list[int]] = {}
    for i in ins:
        for address in i["writes"]:
            writers.setdefault(address, []).append(i["addr"])

    late = [f'{i["label"]} reads {a}, written later at {w}'
            for i in ins for a in i["reads"] for w in writers.get(a, [])
            if w > i["addr"]]
    record("nothing is read before it is written", not late, "; ".join(late[:2]))

    missing, invented = [], []
    for i in ins:
        expected = {w for a in i["reads"] for w in writers.get(a, [])}
        # An EXTEND adds no reads of its own: it continues a file the previous
        # part opened, and names that predecessor in its operands instead.
        if i["operands"].get("continues") is not None:
            expected.add(i["operands"]["continues"])
        got = set(i["depends_on"])
        if expected - got:
            missing.append(f'{i["label"]} misses {sorted(expected - got)}')
        if got - expected:
            invented.append(f'{i["label"]} invents {sorted(got - expected)}')
    record("every dependency is derived from reads and writes",
           not missing and not invented, "; ".join((missing + invented)[:2]))

    # ── memory protection: the answer to "the AI breaks the GUI" ──────
    const_writers = sorted({i["label"] for i in ins
                            if any(w.startswith("const:") for w in i["writes"])})
    record("only the bootstrap builders may write to const:",
           const_writers == ["bootstrap.frontend.contract",
                             "bootstrap.frontend.tokens"],
           ", ".join(const_writers))

    ui_ops = ("EMIT_PAGE", "EMIT_COMPONENT", "EMIT_ADMIN_PAGE", "EMIT_ADMIN_SHELL")
    blind = [i["label"] for i in ins
             if i["op"] in ui_ops and "const:tokens" not in i["reads"]]
    record("every UI instruction is handed the locked design tokens",
           not blind, ", ".join(blind[:3]))

    # ── inheritance: the API cannot see the parent unless we send it ──
    parents = {c["id"]: c["extends"] for c in bp["classes"] if c.get("extends")}
    record("the reference ROM has inheritance to carry", bool(parents),
           ", ".join(f"{k}<{v}" for k, v in sorted(parents.items())[:3]))
    orphans = [f'{i["label"]} never names {parents[i["operands"]["class"]]}'
               for i in ins if i["operands"].get("class") in parents
               and f'rom:class.{parents[i["operands"]["class"]]}'
               not in i["prompt_plan"]["sections"]]
    record("a subclass prompt always names its parent", not orphans,
           "; ".join(orphans[:3]))

    # ── cycles ────────────────────────────────────────────────────────
    pair = next((c for c in program["cycles"]
                 if set(c["members"]) == {"data.model.Post", "data.model.Comment"}),
                None)
    record("the Post <-> Comment cycle was found and cut", pair is not None,
           f'{len(program["cycles"])} cycles broken')
    if pair:
        entry = next(i for i in ins if i["label"].split(".part")[0] == pair["entry"])
        record("the cut edges become forward declarations in the prompt",
               bool(pair["forward_declared"])
               and set(pair["forward_declared"])
               <= set(entry["prompt_plan"].get("forward_declared") or []),
               ", ".join(pair["forward_declared"]))

    # ── coverage ──────────────────────────────────────────────────────
    def covers(op: str, key: str) -> set[str]:
        return {i["operands"][key] for i in ins
                if i["op"] == op and key in i["operands"]}

    entities = {c["id"] for c in be.entity_classes(bp)}
    tables = {t["name"] for t in bp["data_model"]["tables"]}
    endpoints = {e["id"] for e in bp["api"]["endpoints"]}

    record("every entity gets a model", entities <= covers("EMIT_MODEL", "class"),
           ", ".join(sorted(entities - covers("EMIT_MODEL", "class"))))
    record("every table gets a schema", tables <= covers("EMIT_SCHEMA", "table"),
           ", ".join(sorted(tables - covers("EMIT_SCHEMA", "table"))))

    routed = {a.split("rom:endpoint.", 1)[1] for i in ins if i["op"] == "EMIT_ROUTE"
              for a in i["reads"] if a.startswith("rom:endpoint.")}
    record("every endpoint lands in a route module", endpoints <= routed,
           ", ".join(sorted(endpoints - routed)))

    registry = next((i for i in ins if i["op"] == "REGISTER_ROUTE"), None)
    wired = {a.split("ram:route.", 1)[1] for a in (registry or {}).get("reads", [])
             if a.startswith("ram:route.")}
    record("every route module is registered in the app factory",
           registry is not None and covers("EMIT_ROUTE", "module") <= wired,
           ", ".join(sorted(covers("EMIT_ROUTE", "module") - wired)))

    # ── admin: the answer to "the AI ignores the admin panel" ────────
    admin = covers("EMIT_ADMIN_PAGE", "entity")
    record("every entity gets an admin page, named by the blueprint or not",
           entities <= admin, ", ".join(sorted(entities - admin)))
    record("the admin pages nobody asked for are recorded, not slipped in",
           len(program["synthesized"]) >= len(entities) - 1,
           f'{len(program["synthesized"])} synthesized')
    record("endpoints the blueprint never specified are recorded as gaps",
           bool(program["gaps"]),
           "; ".join(g["where"] for g in program["gaps"][:3]))

    # The sign-in screen is the one admin route that must render outside the
    # guard, because the guard redirects to it. Miss this and the panel is a
    # redirect loop onto a route with no component behind it.
    gateway = [i for i in ins if i["operands"].get("outside_guard")]
    record("the admin sign-in page is built, and outside its own guard",
           bool(gateway), ", ".join(i["label"] for i in gateway))

    # ── gates and the todo ledger ─────────────────────────────────────
    tail: dict[str, list[str]] = {}
    for i in ins:
        tail.setdefault(i["section"], []).append(i["op"])
    record("every section ends at a checkpoint",
           all(ops[-1] == "CHECKPOINT" for ops in tail.values()),
           ", ".join(f"{s}:{ops[-1]}" for s, ops in tail.items()
                     if ops[-1] != "CHECKPOINT"))

    owed = [s for s, checks in ce._SECTION_CHECKS.items() if s in tail
            and sorted(i["operands"]["check"] for i in ins
                       if i["section"] == s and i["op"] == "VERIFY") != sorted(checks)]
    record("every section runs the quality checks it owes", not owed, ", ".join(owed))

    planned = {(i["section"], i["operands"]["check"]) for i in ins if i["op"] == "VERIFY"}
    record("the todo ledger is pre-filled with exactly those checks",
           {(t["section"], t["check"]) for t in program["todo"]} == planned,
           f"{len(planned)} checks")
    record("no check starts out claiming to have passed",
           all(t["status"] == "open" for t in program["todo"]))

    # ── the symbol table ──────────────────────────────────────────────
    unresolved = [f"{name} -> {ptr}" for name, ptr in program["symbols"].items()
                  if _resolve(bp, ptr) is _MISSING]
    record("every symbolic address resolves to a real ROM node",
           not unresolved, "; ".join(unresolved[:2]))
    dangling = sorted({a for i in ins for a in i["reads"]
                       if a.startswith("rom:") and a not in program["symbols"]})
    record("no instruction reads a ROM address with no symbol behind it",
           not dangling, ", ".join(dangling[:3]))

    # ── the target profile wins, and says so ──────────────────────────
    overrides = program["overrides"]
    record("the target profile overruled the blueprint's declared stack",
           any(o["where"].startswith("stack.") for o in overrides),
           f"{len(overrides)} overrides recorded")
    record("every override says what changed, to what, and why",
           all({"where", "was", "now", "why"} <= set(o) for o in overrides))
    remapped = [o for o in overrides
                if o["was"].upper().startswith(("UUID", "VARCHAR", "TIMESTAMP",
                                                "BOOLEAN"))]
    record("PostgreSQL column types were remapped for SQLite", bool(remapped),
           f'{remapped[0]["where"]}: {remapped[0]["was"]} -> {remapped[0]["now"]}'
           if remapped else "none")

    # ── one instruction, one file; big files chain ────────────────────
    def files_of(inst: dict) -> set[str]:
        return {w for w in inst["writes"] if w.startswith("fs:")}

    record("no instruction writes more than one file",
           all(len(files_of(i)) <= 1 for i in ins),
           ", ".join(i["label"] for i in ins if len(files_of(i)) > 1))

    parts = [i for i in ins if i["op"] == "EXTEND"]
    record("large files are split into an EMIT then EXTEND chain", bool(parts),
           f"{len(parts)} continuation calls")
    strays = [i["label"] for i in parts
              if i["operands"].get("continues") is None
              or files_of(ins[i["operands"]["continues"]]) != files_of(i)]
    record("each continuation writes the same file its parent opened",
           not strays, ", ".join(strays[:2]))

    # ── round trip ────────────────────────────────────────────────────
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, "_program_reference.json")
    ce.save_program(program, path)
    reloaded = ce.load_program(path)
    record("a saved program reloads unchanged", _stable(reloaded) == _stable(program))
    record("the saved program still passes every ISA check",
           not isa.validate_program(reloaded["instructions"]))
    record("the program disassembles to a readable call list",
           len(ce.disassemble(program)) >= len(ins))
    os.remove(path)

    # ── fail closed ───────────────────────────────────────────────────
    # A blueprint with a dangling handler becomes a prompt telling a model to
    # import something nobody will ever write, and the failure surfaces thirty
    # API calls later instead of here, for nothing.
    try:
        ce.compile_blueprint(_broken_blueprint())
        record("a broken blueprint refuses to compile", False, "it compiled anyway")
    except ce.CompileError as exc:
        record("a broken blueprint refuses to compile", True, str(exc)[:70])


# ══════════════════════════════════════════════════════════════════════
#  ASSEMBLER (offline - a prompt is text, so all of it is checkable free)
# ══════════════════════════════════════════════════════════════════════


def test_assembler_offline() -> None:
    """
    The prompts themselves, checked without sending one.

    This is the last stage that costs nothing. After it, every mistake is
    paid for in tokens and discovered in a file that came back wrong, so
    everything provable about a prompt is worth proving here: that it names
    its file, that it carries its rules, that nothing in it is a raw Python
    dict, and that the same program always renders the same text.
    """
    banner("ASSEMBLER CHECKS (no API calls)")

    from . import assembler
    from . import blueprint_engine as be
    from . import compiler_engine as ce
    from . import reference_rom

    bp = reference_rom.blueprint()
    be.validate(bp)
    program = ce.compile_blueprint(bp)
    prompts = assembler.assemble_program(bp, program)
    by_op: dict[str, list] = {}
    for prompt in prompts:
        by_op.setdefault(prompt.op, []).append(prompt)

    # ── coverage ──────────────────────────────────────────────────────
    print("\n  -- coverage --")
    emitting = [i for i in program["instructions"] if i["op"] != "CHECKPOINT"]
    record("every non-checkpoint instruction renders",
           len(prompts) == len(emitting),
           f"{len(prompts)} prompts for {len(emitting)} instructions")
    record("no CHECKPOINT is rendered",
           not any(p.op == "CHECKPOINT" for p in prompts))

    writers = [p for p in prompts if p.op not in ("VERIFY", "CHECKPOINT")]
    record("every writing prompt names its file",
           all(p.target_file for p in writers),
           next((p.label for p in writers if not p.target_file), ""))
    record("every writing prompt says the path in the body",
           all(p.target_file in p.user for p in writers),
           next((p.label for p in writers if p.target_file not in p.user), ""))

    # ── nothing leaks ─────────────────────────────────────────────────
    # A prompt is read by a model that copies what it sees. Python repr in
    # the text becomes Python repr in the file.
    print("\n  -- nothing leaks --")
    leaks = [p.label for p in prompts
             if "{'" in p.user or '"__' in p.user or "None," in p.user]
    record("no raw Python objects reach a prompt", not leaks,
           ", ".join(leaks[:3]))
    record("no unresolved address is printed as itself",
           not any("rom:" in p.user or "ram:" in p.user for p in prompts),
           next((p.label for p in prompts if "ram:" in p.user), ""))
    record("every prompt has a system and a user half",
           all(p.system.strip() and p.user.strip() for p in prompts))

    # ── the stack the user asked for ──────────────────────────────────
    print("\n  -- Flask and React --")
    backend = [p for p in writers if p.target_file.startswith("backend/")]
    frontend = [p for p in writers if p.target_file.startswith("frontend/")]
    record("backend prompts exist and say Flask", bool(backend)
           and all("Flask" in p.user for p in backend),
           f"{len(backend)} files")
    record("frontend prompts exist and say React", bool(frontend)
           and all("React" in p.user for p in frontend),
           f"{len(frontend)} files")
    record("every model prompt carries the SQLAlchemy rules",
           all("SQLAlchemy declarative" in p.user
               for p in by_op.get("EMIT_MODEL", [])),
           f'{len(by_op.get("EMIT_MODEL", []))} models')
    record("every route prompt carries its blueprint name",
           all("Blueprint" in p.user for p in by_op.get("EMIT_ROUTE", [])),
           f'{len(by_op.get("EMIT_ROUTE", []))} route modules')
    record("no API path is double-prefixed",
           not any("/api/api/" in p.user for p in prompts),
           next((p.label for p in prompts if "/api/api/" in p.user), ""))

    # ── component contracts ───────────────────────────────────────────
    # The producer and every consumer must be handed the same text. If they
    # are not, the two sides invent different props and the page breaks on
    # the first render.
    print("\n  -- component contracts --")
    components = by_op.get("EMIT_COMPONENT", [])
    record("every component prompt carries a prop contract",
           bool(components) and all("Props" in p.user for p in components),
           f"{len(components)} components")

    contract = assembler._component_contract("PostCard", bp)
    consumers = [p for p in prompts
                 if p.op in ("EMIT_PAGE", "EXTEND") and "PostCard" in p.user]
    record("a component's contract is character-identical for its consumers",
           bool(consumers) and all(contract in p.user for p in consumers),
           f"{len(consumers)} consumers")
    record("plural prop names are real English plurals",
           "categories" in assembler._component_contract("CategoryFilter", bp)
           and "categorys" not in "".join(p.user for p in prompts))

    # ── VERIFY is not a writer ────────────────────────────────────────
    print("\n  -- audits --")
    audits = by_op.get("VERIFY", [])
    record("audit prompts ask for JSON, not a file",
           bool(audits) and all("JSON object" in p.system for p in audits),
           f"{len(audits)} audits")
    record("no audit prompt claims to write a file",
           not any("Return the complete contents" in p.system for p in audits))
    record("the import audit is given the file manifest",
           any("Every file in the finished project" in p.user
               for p in audits if "import" in p.label))

    # ── EXTEND ────────────────────────────────────────────────────────
    print("\n  -- continuations --")
    extends = by_op.get("EXTEND", [])
    record("every EXTEND says a previous call wrote part of the file",
           bool(extends) and all("The file so far" in p.user for p in extends),
           f"{len(extends)} continuations")
    record("an EXTEND with no artifact asks only for the new part",
           all("Only the new part" in p.user for p in extends))

    first = next(i for i in program["instructions"] if i["op"] == "EXTEND")
    path = next(w[3:] for w in first["writes"] if w.startswith("fs:"))
    body = "class Half:\n    def one(self):\n        return 1\n"
    fed = assembler.assemble(first, bp, program, artifacts={f"fs:{path}": body})
    record("an EXTEND given the earlier text quotes it back",
           body.strip() in fed.user and "Only the new part" not in fed.user)

    # ── determinism ───────────────────────────────────────────────────
    # Offline rendering is only worth trusting if it is the same every time;
    # otherwise reading a prompt today proves nothing about the one sent
    # tomorrow.
    print("\n  -- determinism --")
    again = assembler.assemble_program(reference_rom.blueprint(),
                                       ce.compile_blueprint(reference_rom.blueprint()))
    record("assembling twice gives identical prompts",
           [p.text for p in prompts] == [p.text for p in again],
           f"{len(prompts)} prompts compared")

    total = sum(len(p) for p in prompts)
    record("the whole program renders to a sane size",
           100_000 < total < 2_000_000,
           f"{total:,} characters, largest {max(len(p) for p in prompts):,}")

    # ── refusing to guess ─────────────────────────────────────────────
    # An address with nothing behind it means the program and the blueprint
    # have drifted. Rendering a plausible blank for it would send a prompt
    # missing the very thing it was supposed to specify, and the file would
    # come back wrong for a reason nobody could see in it.
    missing = json.loads(json.dumps(first))
    missing["prompt_plan"]["sections"] = ["rom:class.NoSuchClass"]
    try:
        assembler.assemble(missing, bp, program)
        record("an unresolvable address stops the assembler", False,
               "it rendered something anyway")
    except assembler.AssemblyError as exc:
        record("an unresolvable address stops the assembler", True,
               str(exc)[:60])


# ══════════════════════════════════════════════════════════════════════
#  EDITOR (offline - the disk is local, so all of it is checkable free)
# ══════════════════════════════════════════════════════════════════════


def test_editor_offline() -> None:
    """
    The file system the build writes into.

    Everything above this point is arithmetic that can be re-run. The editor
    is the first stage that changes something outside the process, so the
    checks are about damage: that a path cannot leave the project, that a file
    cannot be clobbered by accident, and that whatever does happen can be
    taken back afterwards.
    """
    banner("EDITOR CHECKS (no API calls)")

    import shutil

    from .editor import MAX_FILE_BYTES, Editor, EditorError

    root = os.path.join(OUTPUT_DIR, "editor_checks")
    shutil.rmtree(root, ignore_errors=True)
    editor = Editor(root)

    def refused(call) -> bool:
        try:
            call()
            return False
        except EditorError:
            return True

    # ── confinement ───────────────────────────────────────────────────
    # Every one of these is a real reply a model has been known to produce
    # when asked for a path, and every one of them writes outside the
    # project if it is merely normalised instead of refused.
    print("\n  -- confinement --")
    escapes = ["../outside.py", "../../etc/passwd", "/etc/passwd",
               "C:/Windows/system32/x.py", "backend/../../oops.py",
               "backend/../backend/../../oops.py", "\\\\server\\share\\x.py"]
    survived = [p for p in escapes
                if not refused(lambda p=p: editor.create(p, "x"))]
    record("no path escapes the project root", not survived,
           ", ".join(survived[:3]))

    # Windows resolves these to devices from any directory, so they are not
    # files inside the sandbox even though they look like relative paths.
    devices = ["CON", "backend/aux.py", "frontend/src/COM1.jsx", "nul.txt"]
    survived = [p for p in devices
                if not refused(lambda p=p: editor.create(p, "x"))]
    record("no reserved device name is written", not survived,
           ", ".join(survived[:3]))

    weird = ["bad\x00name.py", 'quote"file.py', "stream.py:hidden",
             "trailing./x.py", "a b /c.py"]
    survived = [p for p in weird
                if not refused(lambda p=p: editor.create(p, "x"))]
    record("no path with a hostile character is written", not survived,
           ", ".join(survived[:3]))

    record("the editor's own state is not writable through it",
           refused(lambda: editor.create(".lazarus/editor_journal.json", "x")))

    # A symlink that stays inside the project passes a containment check and
    # still aims one directory at another. Skipped only where the OS will not
    # make one, so the check is honest about not having run.
    link = os.path.join(root, "linked")
    os.makedirs(root, exist_ok=True)
    try:
        os.symlink(os.path.dirname(root), link, target_is_directory=True)
    except (OSError, NotImplementedError, AttributeError):
        print("    ~ symlink check skipped: this OS/user cannot create one")
    else:
        record("no path travels through a symlink",
               refused(lambda: editor.create("linked/escape.py", "x")))

    # ── write-once ────────────────────────────────────────────────────
    print("\n  -- write-once --")
    editor.create("backend/models/post.py", "class Post(Base):\n    pass\n")
    record("a created file is on disk and reads back",
           editor.read("backend/models/post.py").startswith("class Post"))
    record("a second create on the same path is refused",
           refused(lambda: editor.create("backend/models/post.py", "other")))
    record("the refused create did not change the file",
           editor.read("backend/models/post.py").startswith("class Post"))
    record("extending a file that is not there is refused",
           refused(lambda: editor.extend("nope.py", "x")))
    record("an oversized file is refused",
           refused(lambda: editor.create("huge.py",
                                         "x" * (MAX_FILE_BYTES + 1))))
    record("content that is not text is refused",
           refused(lambda: editor.create("wrong.py", {"not": "text"})))

    # ── reversing ─────────────────────────────────────────────────────
    # Two writes to one file are the case that matters: undone in the order
    # they happened, the older backup lands last and the file ends up at the
    # state before the first write while claiming to have undone one.
    print("\n  -- reversing --")
    editor.overwrite("backend/models/post.py", "v2\n")
    editor.extend("backend/models/post.py", "v3\n")
    editor.undo(1)
    record("undo of an extend leaves the previous version",
           editor.read("backend/models/post.py") == "v2\n",
           repr(editor.read("backend/models/post.py")))
    editor.undo(1)
    record("undo of an overwrite restores the original",
           editor.read("backend/models/post.py").startswith("class Post"))

    editor.create("gone.py", "here\n")
    editor.delete("gone.py")
    record("a deleted file is gone", not editor.exists("gone.py"))
    editor.undo(1)
    record("undo of a delete brings the bytes back",
           editor.read_or_none("gone.py") == "here\n")

    before = editor.files()
    editor.create("frontend/src/App.jsx", "export default App\n")
    editor.create("frontend/src/main.jsx", "render()\n")
    editor.rollback()
    record("rollback empties the project of everything it wrote",
           editor.files() == [],
           f"{len(before)} files existed mid-build, {len(editor.files())} after")
    record("rollback is safe to run twice",
           editor.rollback() == [] and editor.files() == [])

    # ── savepoints ────────────────────────────────────────────────────
    # One instruction is not one file: a split EMIT writes then extends. So
    # the unit of reversal has to be the instruction, not the mutation.
    print("\n  -- savepoints --")
    editor.create("keep.py", "kept\n")
    barrier = editor.mark()
    editor.create("half/one.py", "a\n")
    editor.extend("half/one.py", "b\n")
    editor.create("half/two.py", "c\n")
    record("a savepoint reverts a whole instruction, not one write",
           editor.revert_to(barrier) and editor.files() == ["keep.py"],
           f"left {editor.files()}")
    record("what came before the savepoint is untouched",
           editor.read("keep.py") == "kept\n")
    record("a savepoint from a rolled-back build is refused",
           refused(lambda: editor.revert_to(99)))
    editor.rollback()

    # ── durability ────────────────────────────────────────────────────
    # A crash is exactly when an undo is wanted, so the journal has to
    # outlive the process that wrote it.
    print("\n  -- durability --")
    fresh = Editor(root)
    fresh.create("config.py", "DEBUG = False\n")
    fresh.overwrite("config.py", "DEBUG = True\n")
    reopened = Editor(root)
    record("the journal survives a new process",
           len(reopened.journal) == 2,
           f"{len(reopened.journal)} entries reloaded")
    reopened.undo(1)
    record("a fresh instance can undo the previous one's work",
           reopened.read("config.py") == "DEBUG = False\n")
    reopened.rollback()

    report = reopened.report()
    record("the report counts an empty project as empty",
           report["files"] == 0 and report["mutations"] == 0,
           str(report))
    shutil.rmtree(root, ignore_errors=True)



# ══════════════════════════════════════════════════════════════════════
#  INTAKE GATE (offline - the gate must work with no API at all)
# ══════════════════════════════════════════════════════════════════════


def test_intake_offline() -> None:
    """
    The regression this whole module exists for: saying "سلام" used to produce
    a complete proposal for an imaginary website, and ten junk messages used to
    produce ten pipeline runs.

    Every session here is built with use_model=False, so the checks are
    deterministic and cost nothing.
    """
    banner("INTAKE GATE (no API calls)")

    from .intake import (
        MAX_USELESS, IntakeSession, detect_language, local_readiness,
        screen_message,
    )

    # ── Screening ─────────────────────────────────────────────────────
    print("\n  -- Message screening --")
    screen_cases = [
        ("Persian greeting", "سلام", "greeting"),
        ("Persian greeting with punctuation", "سلام!!!", "greeting"),
        ("repeated greeting words", "سلام سلام سلام", "greeting"),
        ("English greeting", "hello", "greeting"),
        ("English greeting phrase", "hi there", "greeting"),
        ("Arabic greeting", "مرحبا", "greeting"),
        ("small talk", "چطوری", "smalltalk"),
        ("asks about the system", "تو کی هستی", "about"),
        ("filler", "اوکی", "filler"),
        ("empty", "", "empty"),
        ("emoji only", "🔥🔥🔥", "nonsense"),
        ("keyboard mash", "asdfasdf", "nonsense"),
        ("repeated character", "aaaaaa", "nonsense"),
        ("quit", "خروج", "quit"),
        ("Persian project", "یه فروشگاه اینترنتی میخوام", "signal"),
        ("English project", "I want an online store", "signal"),
    ]
    for label, text, expected in screen_cases:
        got = screen_message(text)
        record(f"screen: {label}", got == expected, f"got {got!r}, want {expected!r}")

    # A real description must never be mistaken for chatter.
    for text in ("سلام میخوام یه سایت فروشگاهی بسازم",
                 "hello, I need a booking site for my clinic"):
        record("screen: greeting + real request is not chatter",
               screen_message(text) not in ("greeting", "filler", "nonsense"),
               f"{text[:35]} -> {screen_message(text)}")

    print("\n  -- Language detection --")
    record("detects Persian", detect_language("سلام میخوام یه سایت") == "Persian")
    record("detects English", detect_language("I want a website") == "English")
    record("detects Arabic", detect_language("أريد موقعا لمطعمي") == "Arabic",
           detect_language("أريد موقعا لمطعمي"))

    print("\n  -- Readiness --")
    record("greeting scores near zero", local_readiness("سلام") < 20,
           str(local_readiness("سلام")))
    detailed = ("میخوام یه فروشگاه اینترنتی برای فروش لباس بسازم با درگاه "
                "پرداخت و سبد خرید و پنل مدیریت برای خودم")
    record("detailed request scores high", local_readiness(detailed) >= 55,
           str(local_readiness(detailed)))

    # ── The headline case ─────────────────────────────────────────────
    print("\n  -- A bare greeting must not build anything --")
    session = IntakeSession(use_model=False)
    first = session.feed("سلام")
    record("greeting does not start the pipeline", first["action"] == "ask",
           f"action={first['action']}")
    record("greeting gets an answer, not silence", bool(first["reply"]))
    record("greeting is answered in Persian", first["language"] == "Persian",
           first["language"])
    record("nothing was collected from a greeting", session.description == "",
           repr(session.description))

    # ── Ten junk messages ─────────────────────────────────────────────
    print("\n  -- Ten junk messages in a row --")
    session = IntakeSession(use_model=False)
    actions = [session.feed(m)["action"] for m in [
        "سلام", "چطوری", "خوبی", "هیچی", "🔥", "asdf", "سلام", "hmm",
        "چه خبر", "سلام",
    ]]
    record("junk never starts the pipeline", "build" not in actions,
           f"actions={actions}")
    record("the gate closes the session instead of looping",
           "abort" in actions, f"actions={actions}")
    aborted_at = actions.index("abort") + 1
    record("it gives up early, not after all ten", aborted_at <= MAX_USELESS + 1,
           f"aborted on message {aborted_at}")

    # Same line ten times is spam, and must be cut off even faster.
    session = IntakeSession(use_model=False)
    spam = [session.feed("سلام")["action"] for _ in range(10)]
    record("ten identical greetings abort", "abort" in spam, f"actions={spam}")
    record("identical spam is cut off fastest", spam.index("abort") + 1 <= 3,
           f"aborted on message {spam.index('abort') + 1}")

    # ── Escalation, not repetition ────────────────────────────────────
    print("\n  -- Escalation --")
    session = IntakeSession(use_model=False)
    replies = [session.feed(m)["reply"] for m in ["سلام", "چطوری", "هیچی"]]
    record("each nudge differs from the last", len(set(replies)) == len(replies),
           f"{len(set(replies))} distinct of {len(replies)}")

    # ── A clear first message ─────────────────────────────────────────
    print("\n  -- A clear goal in the first message --")
    session = IntakeSession(use_model=False)
    result = session.feed(
        "میخوام یه فروشگاه اینترنتی برای فروش لباس بسازم با درگاه پرداخت، "
        "سبد خرید و پنل مدیریت سفارش‌ها"
    )
    record("a clear first message builds immediately", result["action"] == "build",
           f"action={result['action']}, readiness={result['readiness']}")
    record("the description reaches the pipeline intact",
           "فروشگاه" in result["description"])

    # ── Information spread over several turns ──────────────────────────
    print("\n  -- A goal assembled over several messages --")
    session = IntakeSession(use_model=False)
    steps = [session.feed(m) for m in [
        "سلام",
        "یه سایت میخوام",
        "برای فروش لباس زنانه",
        "با پرداخت آنلاین و پنل مدیریت",
    ]]
    record("partial info asks instead of building",
           steps[1]["action"] == "ask", f"action={steps[1]['action']}")
    final = steps[-1]
    record("accumulated info eventually builds", final["action"] == "build",
           f"action={final['action']}")
    for fragment in ("سایت", "لباس", "پرداخت"):
        record(f"merged description keeps '{fragment}'",
               fragment in final["description"], final["description"][:70])

    # ── Bounded questioning ───────────────────────────────────────────
    print("\n  -- The gate stops interrogating --")
    session = IntakeSession(use_model=False)
    vague = [session.feed(m)["action"] for m in ["یه سایت", "نمیدونم چی", "یه چیزی"]]
    record("questioning is bounded, it builds in the end", "build" in vague,
           f"actions={vague}")

    # ── User forces the build ─────────────────────────────────────────
    print("\n  -- The user can cut the questions short --")
    session = IntakeSession(use_model=False)
    session.feed("یه سایت میخوام")
    forced = session.feed("بساز")
    record("'بساز' starts the build", forced["action"] == "build",
           f"action={forced['action']}")
    record("forced build explains the assumptions", bool(forced["reply"]))

    session = IntakeSession(use_model=False)
    empty_force = session.feed("بساز")
    record("'بساز' with nothing to build on still asks",
           empty_force["action"] == "ask", f"action={empty_force['action']}")

    # ── Quitting ──────────────────────────────────────────────────────
    print("\n  -- Quitting --")
    session = IntakeSession(use_model=False)
    record("'خروج' ends the conversation",
           session.feed("خروج")["action"] == "quit")
    session = IntakeSession(use_model=False)
    record("'exit' ends the conversation",
           session.feed("exit")["action"] == "quit")

    # ── The review loop must not be fooled either ──────────────────────
    print("\n  -- Review replies --")
    from .proposal_runner import classify_intent

    record("greeting during review is chat, not a change request",
           classify_intent("سلام", "Persian") == "chat")
    record("emoji during review is chat",
           classify_intent("🔥", "Persian") == "chat")
    record("'بله' during review still confirms",
           classify_intent("بله", "Persian") == "confirm")
    record("'خروج' during review still quits",
           classify_intent("خروج", "Persian") == "quit")
    record("a real change request is still a change",
           classify_intent("دیتابیس را به MySQL تغییر بده", "Persian") == "change")



# ══════════════════════════════════════════════════════════════════════
#  SCENARIOS
# ══════════════════════════════════════════════════════════════════════

SCENARIOS = [
    (1, "Minimal English", "I want a personal blog", "English"),
    (2, "Detailed e-commerce",
     "I need an online store selling handmade leather bags, with a product "
     "catalog, shopping cart, Stripe payments and an order dashboard for me",
     "English"),
    (3, "Persian corporate", "یک وبسایت شرکتی برای کسب و کارم بساز", "Persian"),
    (4, "Persian e-commerce",
     "میخوام یه فروشگاه اینترنتی برای فروش لباس بسازم با درگاه پرداخت و سبد خرید",
     "Persian"),
    (5, "Extremely vague", "a website", "English"),
    (6, "Self-contradicting request",
     "A simple static site with no backend and no database, but users must be "
     "able to log in, save favourites and pay a subscription",
     "English"),
    (7, "Non-website SaaS",
     "A SaaS dashboard where logistics companies track their delivery fleet in "
     "real time, with role-based teams and monthly billing",
     "English"),
    (8, "Arabic input", "أريد موقعا لمطعمي يعرض قائمة الطعام ويستقبل الحجوزات", "Arabic"),
    (9, "Noisy input", "sooo i want liek a cool site?? 🔥🔥 for my band idk maybe merch too", "English"),
    (10, "Very long input",
     "We are a mid-sized dental clinic with four locations across the city. We "
     "need a platform where new and existing patients can browse our services, "
     "read about each dentist, see before and after galleries, book an "
     "appointment at a specific branch with a specific practitioner, receive SMS "
     "reminders, fill in their medical history form online before arriving, and "
     "pay a deposit to secure the slot. Our reception staff need a calendar view "
     "to move appointments around, and the practice manager needs monthly "
     "reports on no-shows and revenue per branch. It must work well on phones "
     "because most of our patients book from their phone.",
     "English"),
    (11, "Single word", "shop", "English"),
    (12, "Persian booking app",
     "یک اپلیکیشن رزرو نوبت برای آرایشگاه میخوام که مشتری بتونه نوبت بگیره",
     "Persian"),
]


def run_scenario(number: int, label: str, description: str, expected_language: str) -> dict:
    from .proposal_engine import (
        _script_ratio as _script_share,
        blank_proposal, build_proposal, count_questions, count_unanswered,
        gate_answer, iter_items, load_proposal, quality_report,
    )

    banner(f"SCENARIO {number}: {label}")
    print(f'  Input: "{description[:90]}{"..." if len(description) > 90 else ""}"')

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, f"scenario_{number:02d}.json")

    started = time.time()
    try:
        data = build_proposal(
            description,
            data=blank_proposal(),
            progress=lambda m: print(m, flush=True),
            path=path,
        )
    except Exception as exc:  # noqa: BLE001 - a scenario must never abort the run
        record(f"S{number} pipeline completed", False, f"{type(exc).__name__}: {exc}")
        return {"number": number, "label": label, "score": 0, "ok": False}

    elapsed = time.time() - started
    brief = data.get("project_brief") or {}
    report = quality_report(data)

    print(f"\n  Finished in {elapsed:.0f}s")

    # 1. Everything answered.
    unanswered = count_unanswered(data)
    record(f"S{number} all {count_questions(data)} questions answered",
           unanswered == 0, f"{unanswered} empty")

    # 2. Brief is decisive.
    record(f"S{number} brief has a concrete project name",
           bool(brief.get("project_name")) and brief["project_name"] != "Untitled Project",
           str(brief.get("project_name"))[:50])
    stack = brief.get("stack") or {}
    record(f"S{number} brief commits to a full stack",
           all(stack.get(k) for k in ("frontend", "backend", "database", "hosting")),
           ", ".join(f"{k}={v}" for k, v in stack.items())[:70])

    # 3. Scope invariant: nothing is both in and out of scope.
    core = {str(x).strip().lower() for x in brief.get("core_features", [])}
    excluded = {str(x).strip().lower() for x in brief.get("explicitly_out_of_scope", [])}
    overlap = core & excluded
    record(f"S{number} in-scope and out-of-scope do not overlap",
           not overlap, ", ".join(overlap)[:60])

    # 4. No placeholder / hedging answers survived.
    flagged = {
        item["id"]: gate_answer(section, item, brief)
        for section, item in iter_items(data)
    }
    bad = {k: v for k, v in flagged.items() if v}
    record(f"S{number} no answer fails the quality gates",
           not bad,
           "; ".join(f"{k}: {v[0]}" for k, v in list(bad.items())[:3])[:110])

    # 5. Language consistency across the document.
    # Sections whose content is mostly identifiers (table and column names,
    # framework names) are legitimately Latin-heavy even in a Persian
    # proposal, so reuse the engine's per-section thresholds instead of a
    # flat number - that also stops the test and the engine drifting apart.
    from .proposal_engine import _LANG_DEFAULT, _LANG_THRESHOLD

    if expected_language in ("Persian", "Arabic"):
        offenders = [
            i["id"]
            for section, i in iter_items(data)
            if _script_share(str(i.get("answer") or ""))
            < _LANG_THRESHOLD.get(section, _LANG_DEFAULT)
        ]
        record(f"S{number} answers are written in {expected_language}",
               not offenders, f"mostly Latin: {', '.join(offenders[:5])}")
    else:
        offenders = [
            i["id"]
            for _, i in iter_items(data)
            if _script_share(str(i.get("answer") or "")) > 0.5
        ]
        record(f"S{number} answers are written in English",
               not offenders, f"non-Latin: {', '.join(offenders[:5])}")

    # 6. The audit actually ran and found nothing outstanding.
    # "partial" is a legitimate pass: the deterministic cross-check ran even
    # though the model pass was unusable. "unknown" would mean no check at all.
    audit_result = data.get("audit") or {}
    record(f"S{number} audit ran (not silently skipped)",
           audit_result.get("status") in ("ok", "partial"),
           f"status={audit_result.get('status')}, ai={audit_result.get('ai')}")
    contradictions = audit_result.get("contradictions", [])
    record(f"S{number} no unresolved contradictions",
           not contradictions,
           "; ".join(c["issue"] for c in contradictions[:2])[:110])

    # 7. Substance, not filler.
    record(f"S{number} answers have real substance",
           report["avg_answer_chars"] >= 120,
           f"avg {report['avg_answer_chars']} chars")

    # 8. Artefacts on disk are valid.
    try:
        with open(path, "r", encoding="utf-8") as fh:
            json.load(fh)
        json_ok = True
    except (OSError, json.JSONDecodeError):
        json_ok = False
    record(f"S{number} saved JSON is valid", json_ok)

    reloaded = load_proposal(path)
    record(f"S{number} reload preserves every answer",
           count_unanswered(reloaded) == unanswered)

    # The score is the model grading the model: a fine number to read, the
    # wrong thing to mistake for a deterministic regression gate.
    record(f"S{number} quality score >= 90 (AI-DEPENDENT)",
           report["score"] >= 90, f"{report['score']}/100")

    print(f"\n  --> {brief.get('project_name')} | {brief.get('project_type')} "
          f"| payments={brief.get('has_payments')} | score={report['score']}")

    return {
        "number": number,
        "label": label,
        "name": brief.get("project_name"),
        "type": brief.get("project_type"),
        "language": brief.get("content_language"),
        "score": report["score"],
        "seconds": round(elapsed),
        "ok": not bad and unanswered == 0 and not contradictions,
        "path": path,
    }


# ══════════════════════════════════════════════════════════════════════
#  CHANGE FLOW
# ══════════════════════════════════════════════════════════════════════


def test_change_flow() -> None:
    """
    The old suite 'tested' this by assigning to a dict and checking the
    assignment stuck. This drives the real apply_change path and verifies the
    change actually propagates through the document.
    """
    from .proposal_engine import (
        apply_change, blank_proposal, build_proposal, gate_answer, item_by_id,
        iter_items, save_proposal,
    )

    banner("CHANGE FLOW (real AI path)")

    path = os.path.join(OUTPUT_DIR, "change_flow.json")
    print("  Building a base proposal without payments...")
    try:
        data = build_proposal(
            "A personal recipe blog where I post what I cook",
            data=blank_proposal(), path=path,
            progress=lambda m: print(m, flush=True),
        )
    except Exception as exc:  # noqa: BLE001
        record("change flow: base proposal built", False, str(exc))
        return

    brief = data.get("project_brief") or {}
    record("change flow: base has no payments",
           brief.get("has_payments") is False,
           f"has_payments={brief.get('has_payments')}")

    before = {i["id"]: i.get("answer") for _, i in iter_items(data)}

    print("\n  Requesting: add paid subscriptions...")
    result = apply_change(
        data,
        "Actually I want to sell paid subscriptions, so people pay monthly to see premium recipes",
        progress=lambda m: print(m, flush=True),
    )

    record("change flow: change was applied", result.get("ok") is True,
           str(result.get("error") or f"{result.get('updated')} answers"))
    if not result.get("ok"):
        return

    new_brief = data.get("project_brief") or {}
    record("change flow: brief now includes payments",
           new_brief.get("has_payments") is True,
           f"has_payments={new_brief.get('has_payments')}")

    after = {i["id"]: i.get("answer") for _, i in iter_items(data)}
    changed = [k for k in before if before[k] != after[k]]
    record("change flow: multiple answers updated, not just one",
           len(changed) >= 3, f"{len(changed)} answers changed")

    # The critical regression: the old flow left 'out of scope' still saying
    # e-commerce was excluded after the user asked for payments.
    scope_item = item_by_id(data, "con4")
    scope_issues = gate_answer("constraints", scope_item or {}, new_brief)
    record("change flow: out-of-scope no longer contradicts payments",
           not scope_issues, "; ".join(scope_issues)[:80])

    still_bad = {
        i["id"]: gate_answer(s, i, new_brief)
        for s, i in iter_items(data)
    }
    still_bad = {k: v for k, v in still_bad.items() if v}
    record("change flow: document is clean after the change",
           not still_bad,
           "; ".join(f"{k}: {v[0]}" for k, v in list(still_bad.items())[:3])[:110])

    record("change flow: confirmation was invalidated",
           data.get("confirmed") is False and data.get("user_confirmed") is False)

    save_proposal(data, path, markdown=False)


# ══════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="skip API scenarios")
    parser.add_argument("--only", default="", help="comma separated scenario numbers")
    parser.add_argument("--skip-change", action="store_true")
    args = parser.parse_args()

    banner("LAZARUS ENGINE - TEST SUITE")

    test_offline()
    test_blueprint_offline()
    test_compiler_offline()
    test_assembler_offline()
    test_editor_offline()
    test_intake_offline()

    summaries: list[dict] = []


    if not args.offline:
        wanted = (
            {int(x) for x in args.only.split(",") if x.strip()}
            if args.only else None
        )
        for number, label, description, language in SCENARIOS:
            if wanted and number not in wanted:
                continue
            summaries.append(run_scenario(number, label, description, language))

        if not args.skip_change and not wanted:
            test_change_flow()

    # ── Report ────────────────────────────────────────────────────────
    banner("RESULTS")

    if summaries:
        print(f"  {'#':<3} {'Scenario':<26} {'Detected type':<18} {'Lang':<9} {'Score':>6} {'Time':>6}")
        print("  " + "-" * 72)
        for s in summaries:
            print(f"  {s['number']:<3} {s['label'][:25]:<26} "
                  f"{str(s.get('type'))[:17]:<18} {str(s.get('language'))[:8]:<9} "
                  f"{s.get('score', 0):>6} {s.get('seconds', 0):>5}s")
        print()

    passed = sum(1 for _, ok, _ in results if ok)
    failed = len(results) - passed

    if failed:
        print("  Failures:")
        for name, ok, detail in results:
            if not ok:
                print(f"    - {name}" + (f": {detail}" if detail else ""))
        print()

    from .lib import STATS
    print(f"  Checks: {len(results)}   Passed: {passed}   Failed: {failed}")
    print(f"  API calls: {STATS['calls']}   Retries: {STATS['retries']}   "
          f"Hard failures: {STATS['failures']}")
    print("=" * 70)

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
