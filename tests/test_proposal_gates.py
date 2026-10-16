"""
The proposal's quality gates, held to their own promises.

The zone-3 review found that `gate_answer/run_gates/audit/apply_change/
render_markdown` had never been exercised directly: the whole suite mocked
them as dependencies, so the actual quality machinery of stage 3/4/5 -- the
part that decides whether the user is asked to confirm a trustworthy
document -- ran only inside live, paid builds.

These tests drive the real functions. The model is a stub in every case,
because the local gates exist precisely to be independent of the model.
"""
import json

import pytest

from lazarus.engine import proposal_engine
from lazarus.engine.lib import AIError


def set_answer(data, item_id, text):
    for _, item in proposal_engine.iter_items(data):
        if item["id"] == item_id:
            item["answer"] = text
            return item
    raise KeyError(item_id)


@pytest.fixture
def proposal():
    """The blank 58-question proposal with a small binding brief."""
    data = proposal_engine.blank_proposal()
    data["project_brief"] = {
        "project_name": "Lighthouse Portfolio",
        "project_type": "portfolio",
        "content_language": "English",
        "has_payments": False,
        "has_user_accounts": False,
        "stack": {"frontend": "React", "backend": "Flask",
                  "database": "PostgreSQL", "hosting": "Hetzner"},
    }
    return data


# ───────────────────────────── gate_answer ──────────────────────────────


def gate(section, item_id, answer, brief):
    return proposal_engine.gate_answer(
        section, {"id": item_id, "question": "Q", "answer": answer}, brief)


LONG = ("The product is a personal portfolio website presenting selected "
        "projects with detailed case studies and a contact form.")


def test_an_empty_answer_is_the_first_failure():
    assert gate("overview", "ov1", "", {}) == ["empty answer"]


def test_a_too_short_answer_is_flagged():
    issues = gate("overview", "ov1", "A blog.", {})
    assert any("too short" in i for i in issues)


def test_a_placeholder_phrase_is_not_an_answer():
    answer = ("The hosting choice is currently unknown and will be decided "
              "once the traffic numbers are understood better by the team.")
    issues = gate("overview", "ov1", answer, {})
    assert any("placeholder" in i for i in issues)


def test_an_answer_ending_in_a_question_is_flagged():
    answer = LONG.rstrip(".") + ", should we also add analytics?"
    issues = gate("overview", "ov1", answer, {})
    assert any("asks the user a question" in i for i in issues)


def test_a_decision_question_must_commit_to_one_option():
    answer = ("The backend will be built with Django or Flask or FastAPI "
              "because the team values rapid development and simple deploys.")
    issues = gate("technology_stack", "ts1", answer, {})
    assert any("multiple options" in i for i in issues)


def test_a_persian_project_rejects_a_latin_answer():
    answer = ("The site presents a curated gallery of projects with case "
              "studies, an about page, and a direct contact form for work.")
    brief = {"content_language": "Persian"}
    issues = gate("overview", "ov1", answer, brief)
    assert any("wrong language" in i for i in issues)


def test_a_payment_contradiction_is_caught_against_the_brief():
    answer = ("Payments run through Stripe and every checkout flows into "
              "the accounting ledger for a monthly reconciliation report.")
    brief = {"has_payments": False}
    issues = gate("overview", "ov1", answer, brief)
    assert any("payments" in i for i in issues)


def test_declaring_ecommerce_out_against_a_paid_brief_is_flagged():
    answer = ("The platform explicitly excludes e-commerce functionality; "
              "it is a content site with no store and no cart anywhere.")
    brief = {"has_payments": True}
    issues = gate("constraints", "con4", answer, brief)
    assert any("e-commerce" in i for i in issues)


def test_a_denial_of_end_user_accounts_is_not_flagged():
    # PB-09: "keeps no end-user accounts" is the brief's own demand echoed
    # back -- the old matcher read the denial as a feature and rejected it.
    answer = ("The service keeps no end-user accounts; visitors browse "
              "anonymously and no credentials are stored at any point.")
    brief = {"has_user_accounts": False}
    issues = gate("security", "sec1", answer, brief)
    assert issues == [], issues


def test_end_user_accounts_against_an_accountless_brief_are_flagged():
    answer = ("Visitors create an account and login with email and "
              "password; the profile stores their drafts between sessions.")
    brief = {"has_user_accounts": False}
    issues = gate("security", "sec1", answer, brief)
    assert any("accounts" in i for i in issues)


def test_a_stack_answer_must_echo_the_briefs_choice():
    answer = ("The interface will use server-rendered templates with htmx "
              "for the few interactive parts, keeping the build step away.")
    brief = {"stack": {"frontend": "React"}}
    issues = gate("technology_stack", "ts2", answer, brief)
    assert any("contradicts the brief's stack decision" in i for i in issues)


def test_a_clean_answer_passes_every_gate():
    assert gate("overview", "ov1", LONG, {}) == []


# ───────────────────────────── run_gates ────────────────────────────────


def test_run_gates_marks_each_answer_and_collects_failures(proposal):
    # A two-question document instead of the blank 58: the blank ships a
    # canned answer for every question and dozens of them legitimately fail
    # the gates, so the whole-suite behavior is asserted via apply_change.
    tiny = {"project_proposal": {"overview": [
        {"id": "ov1", "question": "Q1", "answer": LONG},
        {"id": "ov2", "question": "Q2",
         "answer": "The hosting choice is unknown for now."},
    ]}}

    failures = proposal_engine.run_gates(tiny)

    assert set(failures) == {"ov2"}
    assert tiny["project_proposal"]["overview"][0]["sufficient"] is True
    ov2 = tiny["project_proposal"]["overview"][1]
    assert ov2["sufficient"] is False and ov2["issues"]


# ───────────────────────────── audit ────────────────────────────────────


def test_an_unanswered_proposal_is_audited_as_empty(proposal):
    result = proposal_engine.audit(proposal)
    assert result["status"] == "empty"
    assert result["contradictions"] == []


def _only_db_contradiction_expected(result):
    assert len(result["contradictions"]) == 1
    assert result["contradictions"][0]["fix_id"] == "ts3"


def test_the_deterministic_cross_check_finds_a_database_conflict(proposal,
                                                                 monkeypatch):
    """
    The model pass is optional; the local cross-check is not. A proposal that
    names MySQL while the brief locked PostgreSQL must be caught even when
    the model pass is completely unavailable.
    """
    set_answer(proposal, "ts3",
               "All data lives in MySQL, the team already operates it and "
               "the migration tooling for it is well understood here.")

    def unavailable(*_a, **_kw):
        raise AIError("no key configured")

    monkeypatch.setattr(proposal_engine, "ask_json", unavailable)
    result = proposal_engine.audit(proposal)

    assert result["status"] == "partial"
    assert result["ai"].startswith("unavailable")
    _only_db_contradiction_expected(result)
    assert proposal_engine.item_by_id(proposal, "ts3")["consistent"] is False


def test_a_clean_proposal_with_a_working_model_pass_is_ok(proposal,
                                                          monkeypatch):
    # ov4 sits in _AUDIT_IDS: an answered decision-bearing question is what
    # triggers the model pass at all; without one the status stays partial.
    set_answer(proposal, "ov4", LONG)

    monkeypatch.setattr(proposal_engine, "ask_json",
                        lambda *a, **kw: {"contradictions": []})
    result = proposal_engine.audit(proposal)

    assert result["status"] == "ok"
    assert result["contradictions"] == []
    assert proposal_engine.item_by_id(proposal, "ov4")["consistent"] is True


def test_the_model_pass_cannot_invent_ids_and_fails_closed(proposal,
                                                           monkeypatch):
    set_answer(proposal, "ov4", LONG)

    def lying_model(*_a, **_kw):
        return {"contradictions": [
            {"fix_id": "ov4", "issue": "made up"},
            {"fix_id": "ghost-id", "issue": "not a real answer"},
        ]}

    monkeypatch.setattr(proposal_engine, "ask_json", lying_model)
    result = proposal_engine.audit(proposal)

    assert result["status"] == "ok"   # the model did answer, so not "partial"
    assert [c["fix_id"] for c in result["contradictions"]] == ["ov4"]


# ───────────────────────────── apply_change ─────────────────────────────


CLEAN_REWRITE = ("The product ships as a personal portfolio with a projects "
                 "gallery, detailed case studies, and a direct contact form.")


def _change_model(planning):
    """A stub that plays every role `apply_change` needs in one flow."""
    def fake_ask(prompt, system="", **_kw):
        if "affected_ids" in prompt:
            return planning
        if "contradictions" in prompt:
            return {"contradictions": []}
        return {"answer": CLEAN_REWRITE}
    return fake_ask


def test_a_change_updates_the_brief_the_answer_and_the_flags(proposal,
                                                             monkeypatch):
    set_answer(proposal, "ov1", "Old text that the change will replace here.")
    planning = {"brief": {"has_payments": True},
                "affected_ids": ["ov1"], "summary": "added a paid tier"}
    monkeypatch.setattr(proposal_engine, "ask_json", _change_model(planning))

    result = proposal_engine.apply_change(proposal, "we now sell a service")

    assert result["ok"] is True
    assert result["updated"] == 1
    assert proposal["project_brief"]["has_payments"] is True
    item = proposal_engine.item_by_id(proposal, "ov1")
    assert item["answer"] == CLEAN_REWRITE
    # A changed proposal is an unconfirmed proposal, by contract.
    assert proposal["confirmed"] is False and proposal["user_confirmed"] is False
    assert proposal["audit"]["status"] == "ok"


def test_a_change_with_no_matching_answers_fails_honestly(proposal,
                                                          monkeypatch):
    planning = {"brief": {}, "affected_ids": [], "summary": "nothing"}
    monkeypatch.setattr(proposal_engine, "ask_json", _change_model(planning))

    result = proposal_engine.apply_change(proposal, "make it blue")

    assert result["ok"] is False
    assert "no answers matched" in result["error"]


def test_a_change_survives_a_model_outage_with_a_clear_error(proposal,
                                                             monkeypatch):
    def down(*_a, **_kw):
        raise AIError("quota exhausted")

    monkeypatch.setattr(proposal_engine, "ask_json", down)
    result = proposal_engine.apply_change(proposal, "we now sell a service")

    assert result["ok"] is False
    assert "quota exhausted" in result["error"]
    assert proposal_engine.item_by_id(proposal, "ov1")["answer"] != CLEAN_REWRITE


# ─────────────────────────── render_markdown ────────────────────────────


def test_the_markdown_report_tells_the_truth_about_quality(proposal,
                                                           tmp_path):
    set_answer(proposal, "ov1", LONG)
    bad = set_answer(proposal, "ov2", "The hosting choice is unknown for now.")
    proposal_engine.run_gates(proposal)
    proposal["audit"] = {"status": "partial", "ai": "skipped",
                         "contradictions": []}

    target = tmp_path / "proposal.md"
    text = proposal_engine.render_markdown(proposal, str(target))

    assert text == target.read_text("utf-8")
    assert "# Lighthouse Portfolio" in text
    assert "Answered: 2/58" in text
    assert "Audit: partial" in text
    # The flagged answer is shown as needing work, with the gate's reason.
    assert "`NEEDS WORK`" in text and "placeholder" in text
    assert bad["id"] in text or bad["question"] in text
