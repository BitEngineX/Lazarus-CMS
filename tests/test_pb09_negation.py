"""
PB-09 -- the scope gate must not read a denial as a feature.

The audit's repro: with `has_user_accounts: false`, the answer "no end-user
accounts" was rejected with `describes end-user accounts` -- the substring
matcher found "user account" inside the negation and never looked at the
word that governed it. The same blind spot hit payments ("no payments")
and the database cross-check ("does not use MySQL" read as naming MySQL).

The fix: a limited negation window. A hit whose local context (a short
window before it) is negated -- "no", "not", "without", "بدون", "نباید",
"فاقد" and friends -- is a denial of the feature, not the feature, and
raises no contradiction. A plain positive mention still does.
"""
from lazarus.engine import proposal_engine as pe


def _brief(**overrides) -> dict:
    brief = {
        "project_name": "Inkwell",
        "has_payments": False,
        "has_user_accounts": False,
        "stack": {"database": "SQLite"},
    }
    brief.update(overrides)
    return brief


def _item(qid: str, answer: str) -> dict:
    return {"id": qid, "answer": answer}


def _proposal_data(item: dict) -> dict:
    """The shape iter_items walks: project_proposal -> section -> items."""
    return {
        "project_brief": _brief(),
        "project_proposal": {"tech": [item]},
    }


# ─────────────────────────── the audit's repro ─────────────────────────────


def test_no_end_user_accounts_is_a_denial_not_a_feature():
    issues = pe.gate_answer(
        "security", _item("sec1",
                          "The product has no end-user accounts at all; readers "
                          "browse anonymously and nothing personal is stored."),
        _brief())
    assert issues == [], issues


def test_no_payments_is_a_denial_not_a_feature():
    issues = pe.gate_answer(
        "constraints", _item("con4", "There are no payments in this product; "
                             "reading and publishing are entirely free."),
        _brief())
    assert issues == [], issues


def test_a_positive_mention_still_contradicts():
    issues = pe.gate_answer(
        "security", _item("sec1",
                          "Users login to their profile to save drafts."),
        _brief())
    assert any("end-user accounts" in i for i in issues), issues


def test_payments_mentioned_positively_still_contradicts():
    issues = pe.gate_answer(
        "constraints", _item("con4",
                             "Readers pay through a payment gateway."),
        _brief())
    assert any("payments" in i for i in issues), issues


# ─────────────────────── the database cross-check ──────────────────────────


def test_does_not_use_mysql_is_not_a_contradiction():
    data = _proposal_data(_item(
        "ts3", "The product does not use MySQL; it is SQLite only."))
    assert pe.cross_check(data) == []


def test_a_real_second_database_still_contradicts():
    data = _proposal_data(_item("ts3", "We store the archive in MySQL."))
    contradictions = pe.cross_check(data)
    assert contradictions, "a real second datastore must still be flagged"
    assert any("MySQL" in c["issue"] for c in contradictions)


# ─────────────────────────── the negation window itself ────────────────────


def test_the_negation_window_is_limited():
    """A negation two sentences back does not cancel the feature."""
    issues = pe.gate_answer(
        "security", _item("sec1",
                          "The mobile app stays out of scope for now. "
                          "Separately, power users login daily to their "
                          "workspace."),
        _brief())
    assert issues, "a distant negation must not cancel a real mention"
