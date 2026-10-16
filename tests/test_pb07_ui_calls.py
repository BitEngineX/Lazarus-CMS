"""
PB-07 -- a screen's calls must resolve to endpoints that exist.

The audit's repro: a screen calling `POST /api/ghost` validated with zero
issues -- `_check_api_and_flows` resolved use-case and method calls but
never parsed the UI stage's "METHOD /path" strings against the endpoint
registry. A design whose screens hit APIs nobody serves looks buildable
and answers nothing.

The remediation: parse every `(METHOD, path)` a screen names, resolve it
against the endpoints (parameter shapes -- `<slug>`, `{id}`, `:id` -- are
"some parameter here" on both sides), and report malformed and missing
calls on the screen's own unit, in one error kind each.
"""
from lazarus.engine import blueprint_validate
from lazarus.engine import reference_rom


def _blueprint_with_screens(screens: list[dict]) -> dict:
    data = reference_rom.blueprint()
    data["ui"]["screens"] = screens
    return data


def _screen(screen_id: str, calls: list[str]) -> dict:
    return {"id": screen_id, "name": screen_id, "route": "/", "actor": "visitor",
            "purpose": "probe", "components": [], "calls": calls}


# ─────────────────────────── the audit's repro ─────────────────────────────


def test_a_call_to_a_missing_endpoint_is_caught():
    data = _blueprint_with_screens([_screen("scr_ghost", ["POST /api/ghost"])])
    result = blueprint_validate.validate(data)
    assert result["error_count"] > 0
    kinds = [(i["kind"], i["unit"]) for i in result["issues"]]
    assert any(kind == "unknown_endpoint" and unit == "screen:scr_ghost"
               for kind, unit in kinds)


def test_a_call_with_a_wrong_method_is_caught():
    """The path exists, the method does not: POST where only GET lives."""
    data = _blueprint_with_screens([_screen("scr_wrong",
                                            ["DELETE /api/posts"])])
    # /api/posts has GET+POST in the reference; DELETE is bound to /api/posts/<post_id>
    result = blueprint_validate.validate(data)
    kinds = [i["kind"] for i in result["issues"]]
    assert "unknown_endpoint" in kinds


# ───────────────────────────── malformed calls ─────────────────────────────


def test_a_malformed_call_is_a_single_clear_error():
    data = _blueprint_with_screens([_screen("scr_mess", ["fetch the posts"])])
    result = blueprint_validate.validate(data)
    assert result["error_count"] > 0
    kinds = [(i["kind"], i["unit"]) for i in result["issues"]]
    assert any(kind == "malformed_call" and unit == "screen:scr_mess"
               for kind, unit in kinds)


def test_a_pathless_method_is_malformed():
    data = _blueprint_with_screens([_screen("scr_bare", ["GET"])])
    result = blueprint_validate.validate(data)
    assert any(i["kind"] == "malformed_call" for i in result["issues"])


# ───────────────── parameter shapes still resolve both ways ────────────────


def test_parameter_placeholders_resolve():
    """<slug>, {id} and :id on either side all mean 'a parameter here'."""
    data = _blueprint_with_screens([_screen("scr_params", [
        "GET /api/posts/{slug}",
        "GET /api/posts/:post_id/comments",
    ])])
    result = blueprint_validate.validate(data)
    assert result["error_count"] == 0, result["issues"]


def test_the_reference_screens_still_validate_ok():
    result = blueprint_validate.validate(reference_rom.blueprint())
    screen_issues = [i for i in result["issues"]
                     if i["unit"].startswith("screen:")]
    assert screen_issues == [], screen_issues


def test_the_light_quick_gate_catches_it_too():
    data = _blueprint_with_screens([_screen("scr_ghost", ["POST /api/ghost"])])
    result = blueprint_validate.validate_quick(data)
    assert result["error_count"] > 0
    assert any(i["kind"] == "unknown_endpoint" for i in result["issues"])
