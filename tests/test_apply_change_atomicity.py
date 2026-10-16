"""
Regression tests for PB-02: a revision is atomic or it does not happen.

The audit probe: `apply_change()` merged the new brief into the caller's
document BEFORE validating `affected_ids`, so a failed revision returned
`ok: False` while the caller's object carried the mutated brief with
`confirmed=True` still set -- and `session.py` saved exactly that
(affected_ids=[] with a new brief, confirmed=True on disk).

The new contract: the whole rewrite runs on a deep copy and commits only
on success; the session refuses to persist a failed revision.
"""
import threading
import time

import pytest

from lazarus.engine import proposal_engine as pe
from lazarus.modules import jobs, projects, session as S


class FakeConfig:
    def __init__(self, base):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": "", "model": "m"}}


def _confirmed_proposal():
    return {
        "user_description": "a shop",
        "project_brief": {"project_name": "Old", "has_payments": False},
        "project_proposal": {"sec": [{"id": "q1", "question": "?",
                                      "answer": "old answer"}]},
        "confirmed": True,
        "user_confirmed": True,
    }


@pytest.fixture
def registry():
    return jobs.Registry()


def _wait_finished(job, seconds=5.0):
    deadline = time.time() + seconds
    while job.state == jobs.RUNNING and time.time() < deadline:
        time.sleep(0.01)
    assert job.state != jobs.RUNNING, "the job never finished"


def test_a_failed_revision_leaves_the_callers_object_untouched(monkeypatch):
    data = _confirmed_proposal()
    snapshot = repr(sorted(data.items(), key=str))

    monkeypatch.setattr(pe, "ask_json", lambda *a, **k: {
        "brief": {"project_name": "New", "has_payments": True},
        "affected_ids": [], "summary": "s"})
    monkeypatch.setattr(pe, "item_by_id", lambda d, i: None)

    out = pe.apply_change(data, "add payments")

    assert out["ok"] is False
    assert repr(sorted(data.items(), key=str)) == snapshot, \
        "the caller's document was mutated by a failed revision"
    assert data["project_brief"]["project_name"] == "Old"
    assert data["confirmed"] is True and data["user_confirmed"] is True


def test_a_stop_mid_wave_commits_nothing(monkeypatch):
    data = _confirmed_proposal()
    stop = {"on": False}

    monkeypatch.setattr(pe, "ask_json", lambda *a, **k: {
        "brief": {"project_name": "New"},
        "affected_ids": ["q1"], "summary": "s"})

    def rewriting_repair(target, section, reasons, brief, description, extra):
        stop["on"] = True          # the stop lands while answers are rewritten
        return "a half-new answer"

    monkeypatch.setattr(pe, "_repair_one", rewriting_repair)
    monkeypatch.setattr(pe, "run_gates", lambda d: [])
    monkeypatch.setattr(pe, "audit", lambda d: {"contradictions": []})

    out = pe.apply_change(data, "rename it", should_stop=lambda: stop["on"])

    assert out["ok"] is False and out.get("stopped") is True
    assert data["project_proposal"]["sec"][0]["answer"] == "old answer", \
        "a partial rewrite must not leak into the caller's document"
    assert data["project_brief"]["project_name"] == "Old"


def test_a_successful_revision_still_commits_and_unconfirms(monkeypatch):
    data = _confirmed_proposal()

    monkeypatch.setattr(pe, "ask_json", lambda *a, **k: {
        "brief": {"project_name": "New"}, "affected_ids": ["q1"],
        "summary": "renamed"})
    monkeypatch.setattr(pe, "item_by_id",
                        lambda d, i: d["project_proposal"]["sec"][0])
    monkeypatch.setattr(pe, "_repair_one",
                        lambda t, s, r, b, d, e: "new answer")
    monkeypatch.setattr(pe, "run_gates", lambda d: [])
    monkeypatch.setattr(pe, "audit", lambda d: {"contradictions": []})

    out = pe.apply_change(data, "rename it")

    assert out["ok"] is True
    assert data["project_brief"]["project_name"] == "New"
    assert data["project_proposal"]["sec"][0]["answer"] == "new answer"
    assert data["confirmed"] is False, "a revision invalidates confirmation"


def test_the_session_persists_nothing_when_a_revision_fails(
        monkeypatch, tmp_path, registry):
    config = FakeConfig(tmp_path)
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    monkeypatch.setattr(S.proposal_engine, "load_proposal",
                        lambda path: _confirmed_proposal())
    monkeypatch.setattr(S.proposal_engine, "apply_change",
                        lambda *a, **k: {"ok": False, "updated": 0,
                                         "error": "no answers matched "
                                                  "the request"})
    saved = []
    monkeypatch.setattr(S.proposal_engine, "save_proposal",
                        lambda d, p: saved.append(p))

    project = projects.get(config, "a shop")
    projects.set_current(config, project)
    sess = S.Session(config, registry=registry)
    sess.data["state"] = S.PROPOSAL_REVIEW
    sess.save()
    out = sess.handle("add payments")       # a change request, not yes/no
    assert out["status"] == S.WORKING, out
    job = registry.get(out["job"])
    _wait_finished(job)

    assert saved == [], "the CMS persisted a failed revision"
    assert job.state == jobs.FAILED, job.state
    assert "no answers matched" in job.error, job.error
    assert S.Session(config, registry=registry).state == S.PROPOSAL_REVIEW
