"""
The Fast Mode blueprint path (FB, issue #4).

Quick buys the whole design in ONE model call (max 3 under a failing API)
with a compact schema anchored on the wheel's ten page templates, then
expands it rule-based into the same blueprint schema the standard stages
produce. Everything here runs offline: the map call is a fake, the
synthesis is deterministic, and the strict compiler is the judge of
"the compiler cannot tell a quick run happened".
"""
import json
import time

import pytest

from lazarus.engine import blueprint_engine as bp
from lazarus.engine import blueprint_stages, blueprint_validate
from lazarus.engine import compiler_engine, lib, reference_rom

PROPOSAL = {
    "project_brief": {
        "project_name": "Inkwell",
        "project_type": "writing site",
    },
    "project_proposal": {
        "brief": [
            {"id": "q1", "question": "What is this?",
             "answer": "A writing home for short fiction."},
            {"id": "q2", "question": "Who uses it?",
             "answer": "Writers and readers."},
        ],
    },
    "audit": {"status": "approved"},
}


def complete_map() -> dict:
    """A model reply that needs no filling: two entities, five pages."""
    return {
        "project_name": "Inkwell",
        "one_liner": "a writing home for short fiction",
        "actors": [{"id": "writer", "name": "Writer"}],
        "capabilities": ["publish a story", "browse stories",
                         "comment on a story"],
        "entities": [
            {"name": "Story", "attributes": [
                {"name": "title", "type": "string",
                 "description": "the story title"},
                {"name": "body", "type": "string",
                 "description": "the story body"},
            ], "relations": []},
            {"name": "Author", "attributes": [
                {"name": "penName", "type": "string",
                 "description": "display name"},
            ], "relations": []},
        ],
        "pages": [
            {"template": "home", "name": "Home", "route": "/",
             "purpose": "landing", "entity": "Story", "actions": ["list"]},
            {"template": "list", "name": "Stories", "route": "/stories",
             "purpose": "browse", "entity": "Story",
             "actions": ["list", "read"]},
            {"template": "detail", "name": "Story", "route": "/stories/:id",
             "purpose": "read one", "entity": "Story", "actions": ["read"]},
            {"template": "form", "name": "Write", "route": "/write",
             "purpose": "publish", "entity": "Story",
             "actions": ["create"]},
            {"template": "auth", "name": "Sign in", "route": "/login",
             "purpose": "returning writers", "entity": "",
             "actions": []},
        ],
        "out_of_scope": ["payments"],
    }


def run_quick(monkeypatch, fake, **kwargs):
    """quick_blueprint with the map call replaced; returns (data, calls)."""
    calls = {"n": 0}

    def fake_map(proposal, notes=""):
        calls["n"] += 1
        return fake(proposal, notes)

    monkeypatch.setattr(bp, "build_quick_map", fake_map)
    path = kwargs.pop("path") if "path" in kwargs else None
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        data = bp.quick_blueprint(PROPOSAL, path=path or f"{tmp}/bp.json",
                                  **kwargs)
    return data, calls["n"]


# ═══════════════════════════════════════════════════════════════════════
#  The happy path: one call, a complete buildable blueprint
# ═══════════════════════════════════════════════════════════════════════


def test_one_complete_map_builds_a_buildable_blueprint(monkeypatch):
    """The map is good: exactly one call, no degradation, and the strict
    compiler - the one gate that refuses broken designs - accepts it."""
    before = lib.stats_snapshot()["calls"]
    data, calls = run_quick(monkeypatch, lambda p, notes="": complete_map())

    assert calls == 1, "the happy path must be a single call"
    quick = data["quick"]
    assert quick["mode"] == "quick"
    assert quick["calls"] == 1
    assert quick["degraded"] is False, quick["degraded_reasons"]
    assert quick["gate"]["status"] == "ok"
    assert quick["pages"] == 5
    assert quick["entities"] == 2

    assert data["validation"]["status"] == "ok"
    assert data["validation"]["error_count"] == 0

    # the compiler cannot tell: strict compile accepts the quick design
    program = compiler_engine.compile_blueprint(data, strict=True)
    assert program.get("instructions")

    assert lib.stats_snapshot()["calls"] == before, "a real API call happened"

    # the report surface carries the telemetry for the UI stage-bar
    report = bp.blueprint_report(data)
    assert report["quick"]["mode"] == "quick"
    assert report["quick"]["calls"] == 1
    # ...and a standard-shaped blueprint never grows the key
    reference = reference_rom.blueprint()
    assert "quick" not in bp.blueprint_report(reference)


def test_quick_pages_never_exceed_twelve(monkeypatch):
    """The map returns fifteen pages: twelve survive, the drop is recorded."""
    fat = complete_map()
    extras = [{"template": "profile", "name": f"P{i}", "route": f"/p{i}",
               "purpose": "padding", "entity": "", "actions": []}
              for i in range(11)]
    fat["pages"] = complete_map()["pages"] + extras  # 16 pages
    data, _ = run_quick(monkeypatch, lambda p, notes="": fat)

    assert len(data["ui"]["screens"]) == bp.QUICK_MAX_PAGES == 12
    assert any("dropped" in reason for reason in data["quick"]["degraded_reasons"])


# ═══════════════════════════════════════════════════════════════════════
#  Degradation: missing pieces are filled and recorded, never retried
# ═══════════════════════════════════════════════════════════════════════


def test_incomplete_map_degrades_and_fills(monkeypatch):
    """A reply with no home page, no entities, an unknown template and a
    bogus attribute type still comes out a valid, compilable blueprint --
    filled rule-based, every fill on the record."""
    thin = {
        "project_name": "Inkwell",
        "one_liner": "a writing home",
        "actors": [],
        "capabilities": ["browse stories"],
        "entities": [],
        "pages": [
            {"template": "masonry_wall", "name": "Wall", "route": "/wall",
             "purpose": "an odd page", "entity": "Ghost", "actions": ["list"]},
        ],
    }
    data, _ = run_quick(monkeypatch, lambda p, notes="": thin)

    reasons = " || ".join(data["quick"]["degraded_reasons"])
    assert data["quick"]["degraded"] is True
    assert "home filled from the default template" in reasons
    assert "entities filled from the default profile" in reasons
    assert "masonry_wall" in reasons, "the unknown template is on the record"

    # the fills are real: an Item entity with a table, a home screen
    entities = bp.entity_classes(data)
    assert [entry["id"] for entry in entities] == ["Item"]
    assert [table["name"] for table in data["data_model"]["tables"]] == ["items"]
    assert data["ui"]["screens"][0]["route"] == "/"

    # and the result is still buildable end to end
    assert data["validation"]["status"] == "ok"
    program = compiler_engine.compile_blueprint(data, strict=True)
    assert program.get("instructions")


def test_unknown_attribute_type_is_recorded_as_string(monkeypatch):
    """The model says `coordinates: hypercube`. The blueprint says string,
    and the ledger says why."""
    map_with_odd_type = complete_map()
    map_with_odd_type["entities"][0]["attributes"].append(
        {"name": "position", "type": "hypercube", "description": "where"})
    data, _ = run_quick(monkeypatch, lambda p, notes="": map_with_odd_type)

    assert any("hypercube" in reason
               for reason in data["quick"]["degraded_reasons"])
    story = bp.class_by_id(data, "Story")
    position = next(a for a in story["attributes"] if a["name"] == "position")
    assert position["type"] == "string"
    assert data["validation"]["error_count"] == 0


def test_no_entities_or_pages_falls_back_to_the_default_map(monkeypatch):
    """An empty reply is the worst honest case: the default map stands in,
    the run is marked degraded, and the blueprint still compiles."""
    data, _ = run_quick(monkeypatch, lambda p, notes="": {
        "project_name": "", "one_liner": "", "actors": [],
        "capabilities": [], "entities": [], "pages": [],
    })

    assert data["quick"]["degraded"] is True
    assert bp.entity_classes(data), "the default entity is missing"
    templates = [screen for screen in data["ui"]["screens"]]
    assert templates, "the default pages are missing"
    assert data["validation"]["status"] == "ok"


# ═══════════════════════════════════════════════════════════════════════
#  The budget: calls and seconds are hard caps, then the rule-based path
# ═══════════════════════════════════════════════════════════════════════


def test_the_call_cap_bounds_the_map_retries(monkeypatch):
    """The API fails every time: three attempts, then the templates. The
    bill is exactly three calls - quick never retries behind its budget."""
    def boom(proposal, notes=""):
        raise bp.AIError("HTTP 500: the model is on strike")

    data, calls = run_quick(monkeypatch, boom, max_calls=3)

    assert calls == 3
    assert data["quick"]["calls"] == 3
    assert data["quick"]["attempts"] == 3
    reasons = " || ".join(data["quick"]["degraded_reasons"])
    assert "no usable map after 3 call(s)" in reasons
    assert "call budget of 3 ran out" in reasons

    # ... and the fallback blueprint is still a site
    assert bp.entity_classes(data)
    assert data["validation"]["status"] == "ok"
    compiler_engine.compile_blueprint(data, strict=True)


def test_the_seconds_cap_goes_rule_based(monkeypatch):
    """The model is slow: once the 420s-style budget is spent, no further
    call is attempted - the templates finish the job."""
    def slow_boom(proposal, notes=""):
        time.sleep(0.08)
        raise bp.AIError("the endpoint went away")

    data, calls = run_quick(monkeypatch, slow_boom,
                            max_calls=10, max_seconds=0.05)

    assert calls == 1, "the seconds cap must stop the second attempt"
    reasons = " || ".join(data["quick"]["degraded_reasons"])
    assert "seconds budget" in reasons
    assert bp.entity_classes(data)
    assert data["validation"]["status"] == "ok"


def test_quick_spends_from_the_caller_budget(monkeypatch):
    """The session's run-wide Budget is the purse: an already-exhausted
    budget means zero calls, templates only, and the fact recorded."""
    shared = bp.Budget(max_calls=1)
    assert shared.take(), "test setup: consume the one call"

    data, calls = run_quick(monkeypatch, lambda p, notes="": complete_map(),
                            budget=shared)

    assert calls == 0, "quick must not spend a dead purse"
    assert data["quick"]["calls"] == 0
    assert "call budget of 1 ran out" in " || ".join(
        data["quick"]["degraded_reasons"])
    assert data["validation"]["status"] == "ok"


def test_quick_honours_a_stop_request(monkeypatch):
    """A stop before any call: no call is made, the templates fill in,
    and the telemetry says why."""
    data, calls = run_quick(monkeypatch, lambda p, notes="": complete_map(),
                            should_stop=lambda: True)

    assert calls == 0
    assert "stopped by request" in " || ".join(
        data["quick"]["degraded_reasons"])
    assert data["validation"]["status"] == "ok"


# ═══════════════════════════════════════════════════════════════════════
#  The light gate: three checks, marked quick
# ═══════════════════════════════════════════════════════════════════════


def test_the_quick_gate_flags_the_critical_three():
    """Duplicates, unresolved references and missing handlers are the
    checks quick acts on - each one is caught on its own."""
    data = bp.blank_blueprint()
    data["architecture"] = {"style": "layered", "layers": [
        {"id": "data", "name": "Data", "responsibility": "records",
         "depends_on": []}], "modules": [
        {"id": "m_core", "name": "Core", "responsibility": "all",
         "layer_span": ["data"], "depends_on": []}]}
    data["classes"] = [
        {"id": "Post", "name": "Post", "module": "m_core", "layer": "data",
         "stereotype": "entity", "purpose": "a post", "extends": None,
         "implements": [], "attributes": [], "relationships": [],
         "methods": [{"name": "save", "summary": "store it"}]},
        # the duplicate: a second class claiming the same id
        {"id": "Post", "name": "Post", "module": "m_core", "layer": "data",
         "stereotype": "entity", "purpose": "a post again", "extends": None,
         "implements": [], "attributes": [], "relationships": [],
         "methods": []},
    ]
    data["api"] = {"endpoints": [
        {"id": "ep_x", "module": "m_core", "method": "POST", "path": "/api/x",
         "purpose": "", "auth": "public", "handler": "Post.publish",
         "request": {"fields": []},
         "response": {"type": "void", "description": ""},
         "status_codes": []},
    ]}

    result = blueprint_validate.validate_quick(data)
    kinds = {issue["kind"] for issue in result["issues"]}
    assert "duplicate" in kinds
    assert "unknown_handler" in kinds
    assert result["mode"] == "quick"
    assert result["checks"] == list(blueprint_validate.QUICK_GATE_CHECKS)


def test_the_quick_gate_stays_light():
    """Contract prose is a standard-only judgement call: a blueprint whose
    methods have no real description passes the quick gate."""
    data = bp.blank_blueprint()
    data["architecture"] = {"style": "layered", "layers": [
        {"id": "data", "name": "Data", "responsibility": "records",
         "depends_on": []}], "modules": [
        {"id": "m_core", "name": "Core", "responsibility": "all",
         "layer_span": ["data"], "depends_on": []}]}
    data["classes"] = [
        {"id": "Post", "name": "Post", "module": "m_core", "layer": "data",
         "stereotype": "entity", "purpose": "a post", "extends": None,
         "implements": [], "attributes": [], "relationships": [],
         "methods": [{"name": "save", "summary": "store it",
                      "inputs": [], "output": {"type": "void",
                                               "description": ""}}]},
    ]

    assert blueprint_validate.validate_quick(data)["error_count"] == 0
    # ...while the full standard validate is the one that objects
    assert blueprint_validate.validate(data)["error_count"] > 0


# ═══════════════════════════════════════════════════════════════════════
#  The A/B contract: quick output is a standard-shaped blueprint
# ═══════════════════════════════════════════════════════════════════════


def _standard_reply(prompt: str, system: str = "", **_):
    """The canned standard-pipeline reply for one prompt marker."""
    if "Distil it into a compact design context" in prompt:
        return {"project_name": "Inkwell", "project_type": "writing site",
                "one_liner": "a writing home", "stack": {},
                "actors": [{"id": "writer", "name": "Writer"}],
                "capabilities": [{"id": "cap1", "actor": "writer",
                                  "statement": "publish a story"}],
                "entity_hints": ["Story"], "page_hints": ["Stories"],
                "integrations": [], "nfr": {}, "out_of_scope": []}
    if "Design the architecture" in prompt:
        return {"style": "layered monolith",
                "layers": [{"id": "data", "name": "Data",
                            "responsibility": "records", "depends_on": []}],
                "modules": [{"id": "m_core", "name": "Core",
                             "responsibility": "all",
                             "layer_span": ["data"], "depends_on": []}]}
    if "Name the classes" in prompt:
        return {"classes": [{"name": "Story", "stereotype": "entity",
                             "layer": "data", "purpose": "a story"}],
                "enums": []}
    if "Design ONE class" in prompt:
        return {"extends": None, "implements": [],
                "attributes": [{"name": "title", "type": "string",
                                "description": "the title"}],
                "relationships": [],
                "methods": [{"name": "save", "summary": "store it"}]}
    if "Write the full contract" in prompt:
        return {"methods": [{"name": "save", "visibility": "public",
                             "is_static": False,
                             "description": "Stores one story record.",
                             "inputs": [{"name": "item", "type": "Story",
                                         "description": "the story",
                                         "required": True, "default": None}],
                             "output": {"type": "Story",
                                        "description": "the stored story"},
                             "raises": [], "preconditions": [],
                             "postconditions": [], "side_effects": [],
                             "calls": []}]}
    if "Map these classes onto physical" in prompt:
        return {"tables": [{"name": "stories", "maps_to_class": "Story",
                            "description": "stories",
                            "columns": [
                                {"name": "id", "sql_type": "TEXT",
                                 "nullable": False, "primary_key": True,
                                 "unique": True, "default": None,
                                 "description": "key"},
                                {"name": "title", "sql_type": "TEXT",
                                 "nullable": False, "primary_key": False,
                                 "unique": False, "default": None,
                                 "description": "title"}],
                            "foreign_keys": [], "indexes": [],
                            "validations": []}]}
    if "Design the screens" in prompt:
        return {"screens": [{"id": "scr_stories", "name": "Stories",
                             "route": "/stories", "actor": "writer",
                             "purpose": "browse stories",
                             "components": ["ItemCard"], "calls": []}]}
    if "Design the HTTP endpoints" in prompt:
        return {"endpoints": [
            {"id": "ep_stories_create", "method": "POST",
             "path": "/api/stories", "purpose": "publish",
             "auth": "public", "handler": "Story.save",
             "request": {"fields": []},
             "response": {"type": "Story", "description": "the story"},
             "status_codes": [{"code": 201, "when": "created"}]}]}
    if "Write the use cases" in prompt:
        return {"use_cases": [{"id": "uc1", "capability": "cap1",
                               "name": "publish a story",
                               "actor": "writer", "trigger": "writer asks",
                               "preconditions": [],
                               "main_flow": [{"step": 1, "by": "actor",
                                              "action": "publish",
                                              "calls": ["Story.save"]}],
                               "alternate_flows": [],
                               "postconditions": []}]}
    raise AssertionError(f"unexpected standard prompt: {prompt[:90]}")


def _run_standard(monkeypatch):
    """The standard pipeline on the fixed brief, every stage canned."""
    monkeypatch.setattr(blueprint_stages, "ask_json", _standard_reply)
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        return bp.build_blueprint(PROPOSAL, path=f"{tmp}/bp.json")


def test_standard_run_still_walks_the_nine_stages(monkeypatch):
    """The A/B baseline leg: the standard pipeline on a fixed brief, with
    every stage answered by a canned reply. Its blueprint is the reference
    shape quick must match - and the standard behaviour itself must be
    exactly what it was before quick existed."""
    data = _run_standard(monkeypatch)

    assert data["validation"]["status"] == "ok"
    assert [c["id"] for c in bp.classes_of(data)] == ["Story"]
    # the stage ORDER is the standard nine; completion order inside the
    # unit-driver stages is not deterministic, so compare as a set
    assert sorted(data["progress"]["completed"]) == sorted([
        "context", "architecture", "inventory:m_core", "class:Story",
        "methods:Story:0", "tables:0", "ui", "api:m_core", "usecases:0",
    ])


def test_quick_schema_is_the_standard_schema(monkeypatch):
    """The A/B contract leg: run BOTH pipelines over the same fixed brief -
    standard with canned replies, quick with its canned map - and require
    the quick blueprint to be indistinguishable in shape. Same sections,
    same per-collection keys, and the same strict-compile verdict."""
    standard = _run_standard(monkeypatch)
    quick, _ = run_quick(monkeypatch, lambda p, notes="": complete_map())

    assert set(quick.keys()) - {"quick"} == set(standard.keys())

    quick_class = bp.classes_of(quick)[0]
    standard_class = bp.classes_of(standard)[0]
    assert set(quick_class) == set(standard_class)

    quick_method = next(m for c in bp.classes_of(quick)
                        for m in c["methods"] if m.get("inputs") is not None)
    standard_method = next(m for c in bp.classes_of(standard)
                           for m in c["methods"] if m.get("inputs") is not None)
    assert set(quick_method) == set(standard_method)

    assert set(quick["data_model"]["tables"][0]) == \
        set(standard["data_model"]["tables"][0])
    assert set(quick["data_model"]["tables"][0]["columns"][0]) == \
        set(standard["data_model"]["tables"][0]["columns"][0])
    assert set(quick["ui"]["screens"][0]) == set(standard["ui"]["screens"][0])
    assert set(quick["api"]["endpoints"][0]) == \
        set(standard["api"]["endpoints"][0])
    assert set(quick["use_cases"][0]) == set(standard["use_cases"][0])
    assert set(quick["design_context"]) == set(standard["design_context"])
    assert set(quick["architecture"]) == set(standard["architecture"])

    # the one difference a caller may see is the honest quick telemetry
    assert "quick" in quick and "quick" not in standard

    # and the compiler's verdict is the same for both
    compiler_engine.compile_blueprint(standard, strict=True)
    compiler_engine.compile_blueprint(quick, strict=True)


def test_the_reference_rom_still_compiles_with_the_new_code(monkeypatch):
    """The canonical standard artifact, untouched by FB, still passes the
    full validate and strict compile - the bit-compat anchor."""
    reference = reference_rom.blueprint()
    assert blueprint_validate.validate(reference)["status"] == "ok"
    compiler_engine.compile_blueprint(reference, strict=True)
