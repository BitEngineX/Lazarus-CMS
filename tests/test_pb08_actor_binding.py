"""
PB-08 -- a quick map's actor is a real actor, and actor references resolve.

The audit's repro: the quick expansion built actor "writer" from the map,
then bound every capability (and through them every use case) to the
literal string "user" -- an actor nobody defined. And no validator check
resolved actor references at all, so the ghost survived every gate.

The fix: `_quick_capabilities` receives the actor list it must bind to
(the primary actor the map actually produced), and both gates resolve
every `actor` reference on screens and use cases against
`design_context.actors`.
"""
from lazarus.engine import blueprint_stages, blueprint_validate
from lazarus.engine import reference_rom


def _quick_map_with_writer() -> dict:
    return {
        "project_name": "Inkwell",
        "one_liner": "a writing home",
        "actors": [
            {"id": "writer", "name": "Writer",
             "description": "publishes fiction"},
        ],
        "capabilities": ["publish a story", "browse the archive"],
        "entities": [{"name": "Story", "purpose": "a published story"}],
        "pages": [{"name": "Home", "purpose": "the archive"}],
        "out_of_scope": [],
    }


# ─────────────────────────── the audit's repro ─────────────────────────────


def test_quick_capabilities_bind_to_a_real_actor():
    data = {"source": {"project_name": "Inkwell"}}
    blueprint_stages.apply_quick_map(data, _quick_map_with_writer())
    actors = {a["id"] for a in data["design_context"]["actors"]}
    assert actors == {"writer"}
    for use_case in data["use_cases"]:
        assert use_case["actor"] in actors, (
            f'use case {use_case["id"]} is bound to ghost actor '
            f'{use_case["actor"]!r}')


def test_quick_use_cases_validate_with_no_unknown_actor():
    data = {"source": {"project_name": "Inkwell"}}
    blueprint_stages.apply_quick_map(data, _quick_map_with_writer())
    result = blueprint_validate.validate(data)
    actor_issues = [i for i in result["issues"]
                    if i["kind"] == "unknown_actor"]
    assert actor_issues == [], actor_issues


# ─────────────────────── the validator now resolves actors ─────────────────


def test_a_use_case_with_a_ghost_actor_is_caught():
    data = reference_rom.blueprint()
    data["use_cases"][0]["actor"] = "ghost"
    result = blueprint_validate.validate(data)
    assert result["error_count"] > 0
    assert any(i["kind"] == "unknown_actor" for i in result["issues"])


def test_a_screen_with_a_ghost_actor_is_caught():
    data = reference_rom.blueprint()
    data["ui"]["screens"][0]["actor"] = "phantom"
    result = blueprint_validate.validate(data)
    assert any(i["kind"] == "unknown_actor"
               and i["unit"] == f'screen:{data["ui"]["screens"][0]["id"]}'
               for i in result["issues"])


def test_the_reference_actors_still_validate_ok():
    result = blueprint_validate.validate(reference_rom.blueprint())
    assert [i for i in result["issues"]
            if i["kind"] == "unknown_actor"] == []


def test_an_empty_actor_is_not_this_checks_business():
    """An omitted actor is a completeness gap, not a dangling reference."""
    data = reference_rom.blueprint()
    data["ui"]["screens"][0]["actor"] = ""
    result = blueprint_validate.validate(data)
    assert [i for i in result["issues"]
            if i["kind"] == "unknown_actor"] == []
