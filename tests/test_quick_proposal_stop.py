"""
Regression tests for PB-10: the quick proposal polls its stop signal.

The audit probe: `quick()` never called `should_stop` anywhere in its
body -- a stop registered before the run still bought the logical model
call and persisted a fresh proposal. These tests pin the new contract at
zero API calls:

- a stop before the start buys no call and writes nothing to disk;
- a stop while the call is in flight buys no corrective retry and no
  save (the one call could not be unspent -- everything after it stops);
- a stop during the free local steps still prevents the persist;
- the session lands a stopped quick proposal on idle-with-retry, not on
  a review gate for a document that was never written.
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


@pytest.fixture
def registry():
    return jobs.Registry()


def _wait_finished(job, seconds=5.0):
    deadline = time.time() + seconds
    while job.state == jobs.RUNNING and time.time() < deadline:
        time.sleep(0.01)
    assert job.state != jobs.RUNNING, "the job never finished"


def test_a_pre_registered_stop_buys_no_call_and_saves_nothing(monkeypatch, tmp_path):
    def boom(*a, **k):
        raise AssertionError("a pre-registered stop still bought the call")

    monkeypatch.setattr(pe, "ask_json", boom)
    saved = []
    monkeypatch.setattr(pe, "save_proposal", lambda d, p: saved.append(p))
    monkeypatch.setattr(pe, "_quick_prompt", lambda desc, lang: "prompt")

    path = tmp_path / "proposal.json"
    out = pe.quick("a shop", path=str(path), should_stop=lambda: True)

    assert out["quick_stopped"] is True
    assert saved == [], "a stopped quick proposal must not be persisted"
    assert not path.exists()


def test_a_stop_mid_call_skips_the_retry_and_the_save(monkeypatch, tmp_path):
    stop = {"on": False}
    calls = []

    def fake_ask_json(*a, **k):
        calls.append(1)
        stop["on"] = True          # the user presses stop while the call runs
        return {"brief": {"project_name": "X"}, "answers": {}}

    monkeypatch.setattr(pe, "ask_json", fake_ask_json)
    saved = []
    monkeypatch.setattr(pe, "save_proposal", lambda d, p: saved.append(p))
    monkeypatch.setattr(pe, "_quick_prompt", lambda desc, lang: "prompt")

    out = pe.quick("a shop", path=str(tmp_path / "proposal.json"),
                   should_stop=lambda: stop["on"])

    assert len(calls) == 1, "the corrective retry must not be bought"
    assert out["quick_stopped"] is True
    assert saved == [] and out.get("quick_degraded") is not True, \
        "the mid-call stop persists nothing and is not a model failure"


def test_a_stop_during_the_local_steps_still_prevents_the_persist(
        monkeypatch, tmp_path):
    stop = {"on": False}

    def fake_ask_json(*a, **k):
        return {"brief": {"project_name": "X"}, "answers": {}}

    monkeypatch.setattr(pe, "ask_json", fake_ask_json)
    monkeypatch.setattr(pe, "_quick_prompt", lambda desc, lang: "prompt")

    def fake_run_gates(data):
        stop["on"] = True          # the stop lands during the free steps
        return []

    monkeypatch.setattr(pe, "run_gates", fake_run_gates)
    saved = []
    monkeypatch.setattr(pe, "save_proposal", lambda d, p: saved.append(p))

    out = pe.quick("a shop", path=str(tmp_path / "proposal.json"),
                   should_stop=lambda: stop["on"])

    assert out["quick_stopped"] is True
    assert saved == [], "the last gate before the mutation must hold"


def test_the_session_lands_a_stopped_quick_on_idle_with_retry(
        monkeypatch, tmp_path, registry):
    config = FakeConfig(tmp_path)
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    monkeypatch.setattr(S.proposal_engine, "quick",
                        lambda *a, **k: {"quick_stopped": True})

    project = projects.get(config, "a shop")
    projects.set_current(config, project)
    sess = S.Session(config, registry=registry)
    sess.save()
    out = sess.handle("یک فروشگاه کوچک بساز")
    assert out["status"] == S.WORKING, out
    job = registry.get(out["job"])
    _wait_finished(job)

    assert S.Session(config, registry=registry).state == S.IDLE
    assert "متوقف" in job.result["response"]
    assert job.state == jobs.STOPPED or job.state == jobs.DONE
