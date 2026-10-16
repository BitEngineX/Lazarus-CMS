"""
Regression tests for PB-03: resume honours WHAT the proposal says, not
just what it is called.

The audit probe: a checkpoint built from proposal P1 (name "Same") was
resumed with a revised proposal P2 that kept the name -- and the fresh
architecture stage consumed `OLD_CONTEXT`, the previous run's design
context. The fingerprint of the brief and the confirmed answers now
travels with the checkpoint; a mismatch starts fresh.
"""
import pytest

from lazarus.engine import blueprint_engine as bp


def _proposal(name="Same", answer="no payments", payments=False):
    return {
        "project_brief": {"project_name": name, "has_payments": payments},
        "project_proposal": {"scope": [
            {"id": "q1", "question": "payments?", "answer": answer},
        ]},
    }


@pytest.fixture
def builders(monkeypatch):
    """Canned context/architecture builders; counts what they saw."""
    seen = {"contexts": [], "architecture_briefs": []}

    def fake_context(proposal):
        seen["contexts"].append(
            (proposal["project_brief"]["project_name"],
             proposal["project_brief"]["has_payments"]))
        return {"project_name": "OLD_CONTEXT", "actors": [],
                "capabilities": []}

    def fake_architecture(data):
        seen["architecture_briefs"].append(
            data.get("design_context", {}).get("project_name"))
        return {
            "style": "layered",
            "layers": [{"id": "l1", "name": "L", "responsibility": "r",
                        "contains": ["m0"]}],
            "modules": [{"id": "m0", "name": "M", "layer": "l1",
                         "responsibility": "r", "depends_on": []}],
        }

    monkeypatch.setattr(bp, "build_context", fake_context)
    monkeypatch.setattr(bp, "build_architecture", fake_architecture)
    monkeypatch.setattr(bp, "build_inventory", lambda d, m: {"classes": []})
    monkeypatch.setattr(bp, "_apply_inventory", lambda d, m, r: None)
    return seen


def test_the_fingerprint_is_canonical_and_versioned():
    assert bp.proposal_fingerprint(_proposal()) == \
        bp.proposal_fingerprint(_proposal())
    assert bp.proposal_fingerprint(_proposal(payments=True)) != \
        bp.proposal_fingerprint(_proposal())
    assert bp.proposal_fingerprint(_proposal(answer="changed")) != \
        bp.proposal_fingerprint(_proposal())
    assert bp.proposal_fingerprint(_proposal()).startswith("fp1:")


def test_a_revised_proposal_with_the_same_name_starts_fresh(
        builders, tmp_path):
    path = str(tmp_path / "bp.json")
    first = bp.build_blueprint(_proposal(), path=path, resume=False,
                               only="context")
    assert first["design_context"]["project_name"] == "OLD_CONTEXT"
    assert bp.is_done(first, "context")

    # The revision keeps the name and changes the payments answer: the
    # normal apply_change outcome, the exact audit scenario.
    revised = bp.build_blueprint(_proposal(answer="yes, payments",
                                           payments=True),
                                 path=path, resume=True, only="context")

    assert len(builders["contexts"]) == 2, \
        "the stale context was skipped -- resume trusted the name only"
    assert revised["progress"]["completed"] == ["context"]
    assert revised["source"]["fingerprint"] == \
        bp.proposal_fingerprint(_proposal(answer="yes, payments",
                                          payments=True))


def test_an_unchanged_proposal_still_resumes_for_free(builders, tmp_path):
    path = str(tmp_path / "bp.json")
    bp.build_blueprint(_proposal(), path=path, resume=False, only="context")

    resumed = bp.build_blueprint(_proposal(), path=path, resume=True,
                                 only="context")

    assert len(builders["contexts"]) == 1, \
        "an identical proposal must not pay for the context again"
    assert bp.is_done(resumed, "context")
    assert resumed["source"]["fingerprint"] == \
        bp.proposal_fingerprint(_proposal())


def test_a_legacy_checkpoint_falls_back_to_the_name_check(
        builders, tmp_path):
    """A checkpoint written before fingerprints existed has none: the
    name check stays the contract for it, and its next save carries the
    fingerprint forward."""
    path = tmp_path / "bp.json"
    data = bp.blank_blueprint()
    data["source"] = {"project_name": "Same"}   # no fingerprint
    data["progress"]["completed"] = ["context"]
    data["design_context"] = {"project_name": "OLD_CONTEXT"}
    bp.save_blueprint(data, str(path))

    resumed = bp.build_blueprint(_proposal(answer="changed"), path=str(path),
                                 resume=True, only="context")

    assert len(builders["contexts"]) == 0, \
        "a legacy checkpoint must keep resuming by name (context skipped)"
    assert bp.is_done(resumed, "context")
    assert resumed["design_context"]["project_name"] == "OLD_CONTEXT", \
        "no fresh reset happened for a fingerprint-less checkpoint"
    # ... and it now carries the fingerprint of the proposal it saw:
    assert resumed["source"]["fingerprint"] == \
        bp.proposal_fingerprint(_proposal(answer="changed"))
