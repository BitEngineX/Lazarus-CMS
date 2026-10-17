"""
Regression tests for the stop signal (T1.1, Issue #7).

Before the fix, `job.stopping` was polled only by the executor and the
toolchain: the two most expensive phases -- proposal and blueprint -- ran to
the very end and were then labelled "stopped" (the C1 probe: flag set, 30/30
units ran). These tests pin the new contract end to end:

- a stop request reaches the engines as a live `should_stop` callable;
- no unit starts real work after the stop, and queued units are cancelled
  with their budget charges refunded (the bill never lists work not done);
- finished units stay checkpointed, so a resume replays only what is left;
- the session settles on a gate whose next answer resumes the stage.

Every test here runs at zero API calls, like the rest of the suite.
"""
import threading
import time

import pytest

from lazarus.engine import blueprint_engine as bp
from lazarus.engine import blueprint_units  # T7.1: patch where the name is read
from lazarus.engine import proposal_engine as pe
from lazarus.modules import jobs, projects, session as S


class FakeConfig:
    def __init__(self, base, key=""):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": key, "model": "m"}}


@pytest.fixture
def config(tmp_path):
    return FakeConfig(tmp_path)


@pytest.fixture
def registry():
    """A private registry, so a test never sees another test's job."""
    return jobs.Registry()


def _wait_finished(job, seconds=5.0):
    """Block until the job's thread reports a final state."""
    deadline = time.time() + seconds
    while job.state == jobs.RUNNING and time.time() < deadline:
        time.sleep(0.01)
    assert job.state != jobs.RUNNING, "the job never finished"


def _design(count=8):
    """A blank design and `count` fake units named m0..m(count-1)."""
    return bp.blank_blueprint(), [(f"inventory:m{i}", f"m{i}") for i in range(count)]


# ═══════════════════════════════════════════════════════════════════════
#  the engine: units stop mid-stage, the bill stays honest
# ═══════════════════════════════════════════════════════════════════════


def test_a_stop_mid_stage_runs_no_unit_past_the_request(monkeypatch, tmp_path):
    """
    The user presses stop while two calls are in flight. Both may finish (a
    thread cannot be killed safely), everything still queued must never run,
    and the bill must list only the two calls that really happened.
    """
    monkeypatch.setattr(blueprint_units, "MAX_WORKERS", 2)
    data, units = _design(8)
    gate = threading.Event()
    stop = {"on": False}
    calls, order, msgs = [], [], []

    def worker(payload):
        calls.append(payload)
        gate.wait(timeout=5)
        return {"ok": True}

    def apply_result(target, payload, result):
        order.append(payload)

    budget = bp.Budget()
    box = {}
    th = threading.Thread(target=lambda: box.update(
        done=bp._run_units(data, units, worker, apply_result, budget,
                           str(tmp_path / "bp.json"), msgs.append,
                           label="units", should_stop=lambda: stop["on"])))
    th.start()
    try:
        deadline = time.time() + 5
        while len(calls) < 2 and th.is_alive() and time.time() < deadline:
            time.sleep(0.005)
        stop["on"] = True
        gate.set()
    finally:
        th.join(timeout=10)
    assert not th.is_alive(), "the stage hung after the stop"

    assert box["done"] == 2
    assert sorted(calls) == ["m0", "m1"], calls
    assert bp.is_done(data, "inventory:m0") and bp.is_done(data, "inventory:m1")
    assert not bp.is_done(data, "inventory:m2"), "a queued unit ran after the stop"
    assert bp.attempts_on(data, "inventory:m2") == 0, "a skipped unit must not count as failed"
    assert budget.total == 2, "cancelled units must be refunded, not billed"
    assert any("stopped by request" in m for m in msgs)


def test_a_stop_during_a_run_charges_only_what_ran(monkeypatch, tmp_path):
    """
    Stop arrives after the first unit holds the only worker. Everything still
    queued is cancelled or refused by the guard: exactly one real call, one
    charge, no attempt counters burned -- and the message says so.
    """
    monkeypatch.setattr(blueprint_units, "MAX_WORKERS", 1)
    data, units = _design(8)
    started, release = threading.Event(), threading.Event()
    stop = {"on": False}
    calls, msgs = [], []

    def worker(payload):
        calls.append(payload)
        started.set()
        release.wait(timeout=5)
        return {"ok": True}

    budget = bp.Budget()
    box = {}
    th = threading.Thread(target=lambda: box.update(
        done=bp._run_units(data, units, worker, lambda d, p, r: None,
                           budget, str(tmp_path / "bp.json"), msgs.append,
                           should_stop=lambda: stop["on"])))
    th.start()
    try:
        assert started.wait(timeout=5), "the first unit never started"
        stop["on"] = True
        release.set()
    finally:
        th.join(timeout=10)
    assert not th.is_alive()

    assert calls == ["m0"], calls
    assert box["done"] == 1
    assert budget.total == 1, "cancelled units must be refunded, not billed"
    assert not bp.is_done(data, "inventory:m1")
    assert bp.attempts_on(data, "inventory:m1") == 0, "a skipped unit is not a failure"


def test_the_run_after_a_stop_finishes_only_what_is_left(monkeypatch, tmp_path):
    """
    The whole point of checkpoint-per-unit: the resume run replays nothing.
    Every unit appears exactly once across the two runs, at zero API calls.
    """
    monkeypatch.setattr(blueprint_units, "MAX_WORKERS", 1)
    data, units = _design(8)
    stop = {"on": False}
    applied, calls = [], []

    def worker(payload):
        calls.append(payload)
        return {"ok": True}

    def apply_result(d, payload, r):
        applied.append(payload)
        if len(applied) == 1:
            stop["on"] = True          # the user presses stop as m0 lands

    def run(should_stop):
        return bp._run_units(data, units, worker, apply_result,
                             bp.Budget(), str(tmp_path / "bp.json"), None,
                             should_stop=should_stop)

    first = run(lambda: stop["on"])
    assert first < 8                            # stopped part-way
    assert sorted(calls) == ["m0"], calls       # and no unit past the request
    stop["on"] = False
    assert run(None) == 7                       # the rest, and only the rest
    assert sorted(calls) == [f"m{i}" for i in range(8)], "a unit ran twice"
    assert all(bp.is_done(data, f"inventory:m{i}") for i in range(8))


# ═══════════════════════════════════════════════════════════════════════
#  the proposal: stops at step boundaries, never saves a half document
# ═══════════════════════════════════════════════════════════════════════


def test_fill_all_starts_no_section_after_a_stop(monkeypatch):
    data = {"project_brief": {"project_name": "X"},
            "project_proposal": {"sec": [{"id": "q1", "question": "?",
                                          "answer": ""}]}}

    def boom(*a, **k):
        raise AssertionError("a section ran after the stop")

    monkeypatch.setattr(pe, "_fill_section", boom)
    assert pe.fill_all(data, "desc", should_stop=lambda: True) == 0


def test_build_proposal_stops_before_the_expensive_step(monkeypatch, tmp_path):
    """A stop from the start: the cheap brief still builds, nothing else does,
    and -- because a half proposal is worse than none -- nothing is saved."""
    monkeypatch.setattr(pe, "build_brief",
                        lambda desc, lang, **k: {"project_name": "X",
                                                 "project_type": "shop",
                                                 "content_language": "English"})

    def boom(*a, **k):
        raise AssertionError("fill_all ran after the stop")

    monkeypatch.setattr(pe, "fill_all", boom)
    saved = []
    monkeypatch.setattr(pe, "save_proposal", lambda d, p: saved.append(p))

    data = pe.build_proposal("a shop", path=str(tmp_path / "p.json"),
                             should_stop=lambda: True)
    assert data["project_brief"]["project_name"] == "X"
    assert saved == [], "a stopped proposal must not be saved"


def test_build_proposal_stop_during_fill_skips_the_rest(monkeypatch, tmp_path):
    """The stop arrives while sections are being filled: gates, audit and
    repair -- everything after the step boundary -- must be skipped."""
    stop = {"on": False}

    def fake_fill_all(data, desc, progress=None, should_stop=None, **k):
        stop["on"] = True
        return 0

    monkeypatch.setattr(pe, "build_brief",
                        lambda desc, lang, **k: {"project_name": "X",
                                                 "project_type": "shop",
                                                 "content_language": "English"})
    monkeypatch.setattr(pe, "fill_all", fake_fill_all)

    def boom(*a, **k):
        raise AssertionError("a step ran after the stop")

    monkeypatch.setattr(pe, "run_gates", boom)
    monkeypatch.setattr(pe, "audit", boom)
    saved = []
    monkeypatch.setattr(pe, "save_proposal", lambda d, p: saved.append(p))

    pe.build_proposal("a shop", path=str(tmp_path / "p.json"),
                      should_stop=lambda: stop["on"])
    assert saved == []


def test_apply_change_stops_before_the_rewrite_wave(monkeypatch):
    """A stopped revision returns a `stopped` verdict and leaves the caller's
    data uncommitted -- the caller decides what the disk keeps."""
    data = {"project_brief": {}, "user_description": "d",
            "project_proposal": {"sec": [{"id": "q1", "question": "?",
                                          "answer": "a"}]}}

    monkeypatch.setattr(pe, "ask_json", lambda *a, **k: {
        "brief": {}, "affected_ids": ["q1"], "summary": "s"})
    monkeypatch.setattr(pe, "item_by_id",
                        lambda d, i: d["project_proposal"]["sec"][0])

    def boom(*a, **k):
        raise AssertionError("the rewrite ran after the stop")

    monkeypatch.setattr(pe, "_repair_one", boom)
    out = pe.apply_change(data, "make it blue", should_stop=lambda: True)
    assert out["ok"] is False
    assert out["stopped"] is True
    assert data["project_proposal"]["sec"][0]["answer"] == "a", \
        "the answer was rewritten despite the stop"


# ═══════════════════════════════════════════════════════════════════════
#  the session: job.stopping actually reaches the engines
# ═══════════════════════════════════════════════════════════════════════


def test_a_stop_reaches_the_blueprint_and_lands_on_a_resume_gate(
        config, registry, monkeypatch):
    """The C1 probe, replayed for good: stop requested mid-run means the job
    ends STOPPED -- not DONE-with-a-stopped-label -- the session sits at the
    gate whose next answer resumes, and the `should_stop` the engine received
    is live wiring to this very job, not a decoration."""
    project = projects.get(config, "a shop")
    projects.set_current(config, project)
    config.data["build_depth"] = "standard"
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    monkeypatch.setattr(S.proposal_engine, "load_proposal", lambda path: ({}))

    seen = {}
    started, release = threading.Event(), threading.Event()

    def fake_build(proposal, **kw):
        seen["should_stop"] = kw.get("should_stop")
        started.set()
        release.wait(timeout=5)
        return {}

    monkeypatch.setattr(S.blueprint_engine, "build_blueprint", fake_build)
    monkeypatch.setattr(S.blueprint_engine, "remaining_units", lambda d: 3)

    sess = S.Session(config, registry=registry)
    sess.data["state"] = S.PROPOSAL_REVIEW
    sess.save()
    out = sess.handle("بله")
    assert out["status"] == S.WORKING, out
    job = registry.get(out["job"])

    assert started.wait(timeout=5), "the blueprint never started"
    job.request_stop()
    release.set()
    _wait_finished(job)

    assert job.state == jobs.STOPPED, job.state
    assert seen["should_stop"]() is True, "should_stop is not wired to the job"
    assert "متوقف" in job.result["response"]
    assert S.Session(config, registry=registry).state == S.PROPOSAL_REVIEW, \
        "a stopped blueprint must sit at the gate that resumes it"


def test_a_stop_reaches_a_fresh_proposal_and_starts_over_cleanly(
        config, registry, monkeypatch):
    """`build_proposal` saves nothing on a stop, so the honest landing is
    idle with a retry hint -- not a review gate for a document that was
    never written. Standard depth on purpose: the save-nothing contract is
    that engine's, and the quick map (the default depth) always returns a
    complete saved document -- it has no half-written state to unwind."""
    config.data["build_depth"] = "standard"
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    seen = {}
    started, release = threading.Event(), threading.Event()

    def fake_build(description, **kw):
        seen["should_stop"] = kw.get("should_stop")
        started.set()
        release.wait(timeout=5)
        return {"project_brief": {"project_name": "X"}}

    monkeypatch.setattr(S.proposal_engine, "build_proposal", fake_build)

    sess = S.Session(config, registry=registry)
    out = sess.handle("یه فروشگاه اینترنتی میخوام")
    assert out["status"] == S.WORKING, out
    job = registry.get(out["job"])

    assert started.wait(timeout=5), "the proposal never started"
    job.request_stop()
    release.set()
    _wait_finished(job)

    assert job.state == jobs.STOPPED, job.state
    assert seen["should_stop"]() is True, "should_stop is not wired to the job"
    assert "متوقف" in job.result["response"]
    assert S.Session(config, registry=registry).state == S.IDLE


def test_a_stop_during_a_revision_keeps_the_previous_proposal(
        config, registry, monkeypatch):
    """A revision that is stopped mid-flight must not overwrite the last
    complete proposal on disk -- the caller only saves when the change ran
    to the end."""
    project = projects.get(config, "a shop")
    projects.set_current(config, project)
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    monkeypatch.setattr(S.proposal_engine, "load_proposal",
                        lambda path: {"project_brief": {}})
    saved = []
    monkeypatch.setattr(S.proposal_engine, "save_proposal",
                        lambda d, p: saved.append(p))

    started, release = threading.Event(), threading.Event()

    def fake_apply(data, request, progress=None, should_stop=None):
        started.set()
        release.wait(timeout=5)
        return {"ok": False, "stopped": True}

    monkeypatch.setattr(S.proposal_engine, "apply_change", fake_apply)

    sess = S.Session(config, registry=registry)
    sess.data["state"] = S.PROPOSAL_REVIEW
    sess.save()
    out = sess.handle("عنوان را عوض کن")
    assert out["status"] == S.WORKING, out
    job = registry.get(out["job"])

    assert started.wait(timeout=5), "the revision never started"
    job.request_stop()
    release.set()
    _wait_finished(job)

    assert job.state == jobs.STOPPED, job.state
    assert saved == [], "a stopped revision overwrote the proposal on disk"
    assert S.Session(config, registry=registry).state == S.PROPOSAL_REVIEW
