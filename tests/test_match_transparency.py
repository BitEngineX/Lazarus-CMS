"""
Nothing the blueprint says may vanish on its way to a prompt.

Two silences this file locks shut:

  * A screen call that named no endpoint used to be dropped without a trace
    (`compiler_engine.py` `_screen_endpoints`), so the page invented an API
    route the backend never had -- the 404 the first live build died of. Now
    the compiler records a gap, the page operand carries the raw call text,
    and the screen ROM shows its planned calls at all (`_render_screen` was
    looking for an `endpoints` key no blueprint ever wrote; the field is
    `calls`).
  * The component contract's name-keyword guess (`Filter`/`List`/`Form`)
    used to decide props silently; the matched word is now stated in the
    contract itself, right above the props it chose.
"""

from lazarus.engine import assembler
from lazarus.engine import compiler_engine as ce
from lazarus.engine import profiles


# ══════════════════════════════════════════════════════════════════════
#  Fixtures
# ══════════════════════════════════════════════════════════════════════

def _blueprint(calls):
    """One screen, one real endpoint, and whatever calls the test hands in."""
    return {
        "classes": [],
        "ui": {"screens": [{"id": "scr_contact", "name": "Contact",
                            "route": "/contact", "actor": "visitor",
                            "purpose": "get in touch",
                            "components": ["ContactForm"],
                            "calls": calls}]},
        "api": {"endpoints": [{"id": "ep_contact", "method": "POST",
                               "path": "/api/contact",
                               "handler": "ContactController.create"}]},
    }


def _entity_blueprint(component, shows=None):
    """One entity class and one screen using `component`."""
    screen = {"id": "scr_posts", "name": "Posts", "components": [component]}
    if shows:
        screen["shows"] = shows
    return {
        "classes": [{"id": "Post", "name": "Post", "stereotype": "entity",
                     "module": "blog",
                     "attributes": [{"name": "title", "type": "string"}]}],
        "ui": {"screens": [screen]},
    }


# ══════════════════════════════════════════════════════════════════════
#  The screen ROM speaks the blueprint's real field name
# ══════════════════════════════════════════════════════════════════════

def test_the_screen_rom_shows_the_raw_calls():
    """
    The page prompt reads `rom:screen.<id>`; if the planned calls are not in
    that text, the model has never seen them and can only guess routes.
    """
    text = assembler._render_screen(
        _blueprint(["POST /api/contact"])["ui"]["screens"][0])
    assert "Calls" in text
    assert "POST /api/contact" in text


def test_a_screen_without_calls_renders_no_calls_block():
    text = assembler._render_screen(
        _blueprint([])["ui"]["screens"][0])
    assert "Calls" not in text


# ══════════════════════════════════════════════════════════════════════
#  Matching separates what resolved from what did not
# ══════════════════════════════════════════════════════════════════════

def test_matched_and_unmatched_calls_are_returned_separately():
    bp = _blueprint(["POST /api/contact", "GET /api/missing", "nonsense",
                     "POST /api/contact"])
    found, unmatched = ce._screen_endpoints(bp, bp["ui"]["screens"][0])

    assert [e["id"] for e in found] == ["ep_contact"]      # deduped, resolved
    assert unmatched == ["GET /api/missing", "nonsense"]   # wrong path, junk


def test_an_unmatched_call_becomes_a_gap_and_an_operand():
    """The C2: silent drop. The gap is for the owner, the operand for the
    page prompt's machine-readable record -- both carry the raw call."""
    profile = profiles.get()
    notes = ce.Notes()
    bp = _blueprint(["POST /api/contact", "POST /api/ghost"])

    drafts = ce._select_frontend(bp, profile, notes)
    page = next(d for d in drafts if d["op"] == "EMIT_PAGE")

    assert page["operands"]["unmatched_calls"] == ["POST /api/ghost"]
    assert any(g["where"] == "screen.scr_contact"
               and "POST /api/ghost" in g["what"] for g in notes.gaps)


def test_a_fully_matched_screen_stays_clean():
    profile = profiles.get()
    notes = ce.Notes()
    bp = _blueprint(["POST /api/contact"])

    drafts = ce._select_frontend(bp, profile, notes)
    page = next(d for d in drafts if d["op"] == "EMIT_PAGE")

    assert "unmatched_calls" not in page["operands"]
    assert notes.gaps == []


def test_an_admin_screen_reports_its_own_unmatched_calls():
    profile = profiles.get()
    notes = ce.Notes()
    bp = _blueprint(["POST /api/ghost"])
    bp["ui"]["screens"][0].update({"id": "scr_admin_dash",
                                   "name": "Admin Dashboard",
                                   "actor": "admin", "components": []})
    bp["ui"]["screens"][0]["calls"] = ["POST /api/ghost"]
    # _select_admin only runs when at least one entity has a table behind it.
    bp["classes"] = [{"id": "Post", "name": "Post", "stereotype": "entity",
                      "module": "blog"}]
    bp["data_model"] = {"tables": [{"name": "posts", "maps_to_class": "Post",
                                    "columns": [{"name": "title",
                                                 "type": "string"}]}]}

    drafts = ce._select_admin(bp, profile, notes)
    # the first EMIT_ADMIN_PAGE is the entity's own; ours is the fallback
    # screen the entity loop did not claim.
    page = next(d for d in drafts if d["op"] == "EMIT_ADMIN_PAGE"
                and d["operands"].get("screen") == "scr_admin_dash")

    assert page["operands"]["unmatched_calls"] == ["POST /api/ghost"]
    assert any(g["where"] == "admin.scr_admin_dash" for g in notes.gaps)


# ══════════════════════════════════════════════════════════════════════
#  The contract states the guess it made
# ══════════════════════════════════════════════════════════════════════

def test_the_contract_states_the_role_the_name_matched():
    """Every keyword family, with the word that fired shown in the text."""
    cases = [("CategoryFilter", "Role: filter", 'matched "Filter"'),
             ("PostList", "Role: list", 'matched "List"'),
             ("PostTable", "Role: list", 'matched "Table"'),
             ("PostForm", "Role: form", 'matched "Form"'),
             ("PostCard", "Role: single item", "")]
    for component, role, detail in cases:
        text = assembler._component_contract(
            component, _entity_blueprint(component, shows="Post"))
        assert role in text, component
        if detail:
            assert detail in text, component


def test_the_filter_keyword_wins_over_the_list_keyword():
    text = assembler._component_contract(
        "PostListFilter", _entity_blueprint("PostListFilter", shows="Post"))
    assert "Role: filter" in text


def test_a_formless_component_without_an_entity_says_so():
    text = assembler._component_contract(
        "LeadEditor", _entity_blueprint("LeadEditor"))
    assert 'Role: form (matched "Editor" in the name; no entity matched)' in text


def test_a_presentational_component_without_an_entity_says_so():
    text = assembler._component_contract(
        "HeroBanner", _entity_blueprint("HeroBanner"))
    assert "Role: presentational (no entity and no name keyword matched)" in text
    assert "(none derived)" in text
