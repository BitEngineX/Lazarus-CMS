"""
PB-06 -- the architecture graph must actually resolve.

The audit's repro: a blueprint whose module `depends_on` pointed at
"m_ghostmod" and whose UI depended on a module named "ghost" validated with
`issue_count=0` -- `_check_structure` checked classes against layer/module
ids, but the graph the architecture itself declares (layers and modules,
their duplicates, their dependencies, its cycles) was never walked. A design
whose dependency graph does not resolve looks buildable and is not.

The checks, per the remediation:

* every `depends_on` reference resolves to a layer/module defined here;
* layer and module ids are unique;
* nothing depends on itself;
* no dependency cycle -- a cycle would deadlock the build order;
* the prompt's direction rule ("a lower layer never depends on a higher
  one") is surfaced as a WARNING, because the canonical reference design
  itself runs infrastructure -> domain (dependency inversion) and must
  stay valid.
"""
from lazarus.engine import blueprint_validate
from lazarus.engine import reference_rom


def _blueprint_with(architecture: dict) -> dict:
    data = reference_rom.blueprint()
    data["architecture"] = architecture
    return data


def _arch(layers, modules):
    return {"style": "layered monolith", "layers": layers, "modules": modules}


_LAYER = {"id": "presentation", "name": "Presentation",
          "responsibility": "screens", "depends_on": []}
_MODULE = {"id": "m_core", "name": "Core", "responsibility": "everything",
           "layer_span": ["presentation"], "depends_on": []}


def _kinds(result):
    return {(i["kind"], i["detail"]) for i in result["issues"]}


# ─────────────────────────── the audit's repro ─────────────────────────────


def test_a_module_depending_on_a_ghost_module_is_caught():
    data = _blueprint_with(_arch([dict(_LAYER)], [
        dict(_MODULE),
        {"id": "m_ui", "name": "UI", "responsibility": "screens",
         "layer_span": ["presentation"], "depends_on": ["m_ghostmod"]},
    ]))
    result = blueprint_validate.validate(data)
    assert result["error_count"] > 0
    assert any(kind == "unknown_dependency" and "m_ghostmod" in detail
               for kind, detail in _kinds(result))


def test_a_layer_depending_on_a_ghost_layer_is_caught():
    data = _blueprint_with(_arch([
        {"id": "presentation", "name": "Presentation",
         "responsibility": "screens", "depends_on": ["ghost"]},
        dict(_LAYER),
    ], [dict(_MODULE)]))
    result = blueprint_validate.validate(data)
    assert result["error_count"] > 0
    assert any(kind == "unknown_dependency" and "ghost" in detail
               for kind, detail in _kinds(result))


# ───────────────────────── duplicates and self-loops ───────────────────────


def test_a_duplicate_module_id_is_caught():
    data = _blueprint_with(_arch([dict(_LAYER)], [
        dict(_MODULE),
        {"id": "m_core", "name": "Core again", "responsibility": "?",
         "layer_span": ["presentation"], "depends_on": []},
    ]))
    result = blueprint_validate.validate(data)
    assert result["error_count"] > 0
    assert any(kind == "duplicate" and "m_core" in detail
               for kind, detail in _kinds(result))


def test_a_duplicate_layer_id_is_caught():
    data = _blueprint_with(_arch([dict(_LAYER), dict(_LAYER)],
                                 [dict(_MODULE)]))
    result = blueprint_validate.validate(data)
    assert result["error_count"] > 0
    assert any(kind == "duplicate" and "presentation" in detail
               for kind, detail in _kinds(result))


def test_a_self_dependency_is_caught():
    module = {"id": "m_core", "name": "Core", "responsibility": "everything",
              "layer_span": ["presentation"], "depends_on": ["m_core"]}
    data = _blueprint_with(_arch([dict(_LAYER)], [module]))
    result = blueprint_validate.validate(data)
    assert result["error_count"] > 0
    assert any(kind == "self_dependency" for kind, _ in _kinds(result))


# ──────────────────────────────── cycles ───────────────────────────────────


def test_a_two_module_cycle_is_caught():
    a = {"id": "m_a", "name": "A", "responsibility": "?",
         "layer_span": ["presentation"], "depends_on": ["m_b"]}
    b = {"id": "m_b", "name": "B", "responsibility": "?",
         "layer_span": ["presentation"], "depends_on": ["m_a"]}
    data = _blueprint_with(_arch([dict(_LAYER)], [a, b]))
    result = blueprint_validate.validate(data)
    assert result["error_count"] > 0
    assert any(kind == "cycle" for kind, _ in _kinds(result))


def test_a_layer_cycle_is_caught():
    top = {"id": "presentation", "name": "P", "responsibility": "?",
           "depends_on": ["application"]}
    bottom = {"id": "application", "name": "A", "responsibility": "?",
              "depends_on": ["presentation"]}
    data = _blueprint_with(_arch([top, bottom], [dict(_MODULE)]))
    result = blueprint_validate.validate(data)
    assert result["error_count"] > 0
    assert any(kind == "cycle" for kind, _ in _kinds(result))


# ─────────── what must keep validating clean (the reference) ───────────────


def test_the_reference_architecture_still_validates_ok():
    result = blueprint_validate.validate(reference_rom.blueprint())
    assert result["error_count"] == 0


def test_the_reference_direction_report_is_a_warning_not_an_error():
    """infrastructure -> domain is dependency inversion, a legitimate shape
    the prompt's flat rule frowns on: surfaced, but never fatal."""
    result = blueprint_validate.validate(reference_rom.blueprint())
    directions = [i for i in result["issues"] if i["kind"] == "layer_direction"]
    assert all(i["severity"] == "warning" for i in directions)


def test_a_clean_architecture_produces_no_new_issues():
    result = blueprint_validate.validate(reference_rom.blueprint())
    fresh = [i for i in result["issues"]
             if i["kind"] in ("unknown_dependency", "self_dependency", "cycle")
             or (i["kind"] == "duplicate" and "architecture" in i["unit"])]
    assert fresh == []
