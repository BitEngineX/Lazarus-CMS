"""
The brief's own guarantees, checked without a model.

`build_brief` is one model call wrapped in corrections, and the corrections are
the interesting part: the model's answer is treated as a draft, not as the
truth. Two of those corrections came from real, expensive failures.

  * A short Persian brief was labelled `content_language: English`, and because
    every one of the fifty-eight later sections is written in that language, one
    wrong field turned an entire proposal -- and the delivered site's copy --
    into the wrong language.
  * The model answered "PostgreSQL on Render" for a project the one build
    profile emits as SQLAlchemy over SQLite in a single process. The document
    promised infrastructure the artifact does not have.

Neither needs an API call to check, so neither is tested with one.
"""

from __future__ import annotations

from lazarus.engine import proposal_engine as pe


# ══════════════════════════════════════════════════════════════════════
#  Language — the real `build_brief`, with only the model call faked out
# ══════════════════════════════════════════════════════════════════════

def _reply_with(**overrides) -> dict:
    """A model answer shaped the way the prompt asks, with named slots swapped."""
    reply = {"project_name": "My Blog", "project_type": "blog",
             "content_language": "English", "ui_language": "English",
             "ui_direction": "ltr", "stack": {}}
    reply.update(overrides)
    return reply


def _brief_with_reply(monkeypatch, reply: dict, *, language: str = "") -> dict:
    """Run the production `build_brief` against a scripted model reply."""
    monkeypatch.setattr(pe, "ask_json", lambda *a, **k: dict(reply))
    return pe.build_brief("یه وب‌لاگ شخصی می‌خواهم", language=language)


def test_script_detection_overrides_the_models_guess(monkeypatch):
    """
    The expensive failure this file guards: a short Persian brief was labelled
    `content_language: English` by the model, and because every one of the
    fifty-eight later sections is written in that language, one wrong field
    turned an entire proposal -- and the delivered site's copy -- into the
    wrong language. Intake's script detection must beat the model's
    self-report, inside the real `build_brief`.
    """
    brief = _brief_with_reply(
        monkeypatch,
        _reply_with(content_language="English", ui_language="",
                    ui_direction="ltr"),
        language="Persian")

    assert brief["content_language"] == "Persian"
    assert brief["ui_language"] == "Persian"   # empty slot filled from detection
    assert brief["ui_direction"] == "rtl"


def test_arabic_detection_also_flips_the_direction(monkeypatch):
    """Arabic is the other script in the rtl pair; the model said ltr here."""
    brief = _brief_with_reply(
        monkeypatch, _reply_with(ui_direction="ltr"), language="Arabic")

    assert brief["content_language"] == "Arabic"
    assert brief["ui_direction"] == "rtl"


def test_a_ui_language_the_model_did_fill_is_not_clobbered(monkeypatch):
    """
    Detection owns `content_language`, not the whole brief: an explicit
    `ui_language` from the model survives. The direction still follows the
    client's language -- that coupling is the documented guarantee.
    """
    brief = _brief_with_reply(
        monkeypatch, _reply_with(ui_language="German"), language="Persian")

    assert brief["content_language"] == "Persian"
    assert brief["ui_language"] == "German"
    assert brief["ui_direction"] == "rtl"


def test_without_detection_the_models_answer_stands(monkeypatch):
    """No script detection -> no override; the model's fields survive as-is."""
    brief = _brief_with_reply(
        monkeypatch, _reply_with(content_language="English",
                                 ui_direction="ltr"))

    assert brief["content_language"] == "English"
    assert brief["ui_direction"] == "ltr"


# ══════════════════════════════════════════════════════════════════════
#  Stack
# ══════════════════════════════════════════════════════════════════════

def test_a_stack_the_profile_cannot_build_is_bound_to_the_profile():
    brief = {"stack": {"frontend": "React", "backend": "Flask",
                       "database": "PostgreSQL", "hosting": "Render"},
             "assumptions": []}
    pe._bind_stack_to_profile(brief)

    assert brief["stack"]["database"] == "SQLite"
    assert "Render" not in brief["stack"]["hosting"]
    # The swap is recorded, not silent.
    assert len(brief["assumptions"]) == 1
    assert "PostgreSQL -> SQLite" in brief["assumptions"][0]


def test_a_correct_stack_is_left_alone_and_adds_no_assumption():
    """Spelling variants of the profile's own stack must not be "corrected"."""
    brief = {"stack": {"frontend": "React with Vite",
                       "backend": "Flask + Flask-CORS",
                       "database": "SQLite", "hosting": "self-hosted"},
             "assumptions": []}
    pe._bind_stack_to_profile(brief)

    assert brief["stack"]["frontend"] == "React with Vite"
    assert brief["stack"]["backend"] == "Flask + Flask-CORS"
    assert brief["assumptions"] == []


def test_a_missing_stack_is_filled_in_without_claiming_a_change():
    brief = {"stack": {}, "assumptions": []}
    pe._bind_stack_to_profile(brief)

    assert brief["stack"]["database"] == "SQLite"
    assert brief["stack"]["backend"] == "Flask"
    # Nothing was overridden, so nothing is reported as overridden.
    assert brief["assumptions"] == []


def test_a_non_dict_stack_does_not_crash_the_brief():
    brief = {"stack": "React and Flask", "assumptions": []}
    pe._bind_stack_to_profile(brief)
    assert isinstance(brief["stack"], dict)
    assert brief["stack"]["database"] == "SQLite"


def test_same_technology_matches_on_the_name_not_the_phrasing():
    assert pe._same_technology("React with Vite and TypeScript", "React (Vite)")
    assert pe._same_technology("sqlite3 file on disk", "SQLite")
    assert not pe._same_technology("PostgreSQL", "SQLite")
    assert not pe._same_technology("Vue", "React (Vite)")
