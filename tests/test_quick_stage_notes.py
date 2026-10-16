"""
Quick mode's stage notes: what the owner reads while a stage runs.

Reported on 5.13.1: "قبل blueprint · 6/10 · mapping entities onto tables
می‌نوشت، الان فقط blueprint" -- the one-call quick path drove no counter at
all (its progress went to a bare `job.log`), so the bar showed nothing but
the stage's name. The fix gives every pipeline its own numbered announcements
and its own Persian label map: the quick map walks [1/4]..[4/4], the one-call
proposal [1/3]..[3/3], and the counter the owner learned to read is back --
with honest denominators this time, matched to the work a quick run really
does.

The same sweep wires in the one-call proposal, which had the blueprint's
pre-5.13.1 disease: a finished library the session never called, so quick
mode spent 10-20 calls of a 17-call purse on stage one alone.
"""
import re
import time

import pytest

from lazarus.engine import blueprint_engine as bp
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


def _wait(job):
    for _ in range(500):
        if job.state != jobs.RUNNING:
            return
        time.sleep(0.01)
    assert job.state != jobs.RUNNING, "the job never finished"


def _numbered(lines):
    """The "[n/m]" lines a run announced, as (n, m, label) in order."""
    found = []
    for line in lines:
        match = S._STAGE_LINE.search(str(line))
        if match:
            found.append((int(match.group(1)), int(match.group(2)),
                          match.group(3)))
    return found


class _FakeMeter:
    """The slice of lib's meter `quick()` touches, offline."""

    def __init__(self):
        self.degraded = False

    def start(self):
        return self

    def charge(self):
        pass

    def count_retry(self):
        pass

    def degrade(self, why):
        self.degraded = True

    def stop(self):
        pass


class _FakeReservation:
    """The Card 0 seam `quick()` wires into ask_ai, offline."""

    def note_send(self, attempt=0):
        pass

    def seconds_left(self):
        return None

    def cancel(self):
        pass


class _FakeBudget:
    """Stands in for lib.Budget so the engine test writes no telemetry."""

    def __init__(self):
        self._meters = {}

    def meter(self, name):
        return self._meters.setdefault(name, _FakeMeter())

    def reserve_call(self, name, n=1):
        return _FakeReservation()

    def save(self):
        pass


# ═══════════════════════════════════════════════════════════════════════
#  the engines announce their own real steps
# ═══════════════════════════════════════════════════════════════════════


def test_the_quick_proposal_announces_three_steps(monkeypatch):
    """
    The one-call document still has three honest beats, and they are the
    beats the bar shows. Without them the proposal stage reads as a bare
    name -- the owner's complaint, one stage earlier.
    """
    lines = []
    monkeypatch.setattr(pe, "ask_json", lambda *a, **k: {
        "brief": {"project_name": "X", "project_type": "shop",
                  "content_language": "Persian"},
        "answers": {}})
    doc = pe.quick("a shop", save=False, progress=lines.append,
                   budget=_FakeBudget())
    steps = _numbered(lines)
    assert [n for n, _, _ in steps] == [1, 2, 3], steps
    assert {m for _, m, _ in steps} == {3}, "the quick proposal owns /3"
    assert doc["quick_mode"] is True


def test_the_quick_map_announces_four_steps(monkeypatch, tmp_path):
    """Four real beats, and step 2 is the one the owner knows by name."""
    lines = []
    monkeypatch.setattr(bp, "build_quick_map", lambda proposal: {})
    doc = bp.quick_blueprint({"project_brief": {"project_name": "X"}},
                             path=str(tmp_path / "bp.json"),
                             progress=lines.append)
    steps = _numbered(lines)
    assert [n for n, _, _ in steps] == [1, 2, 3, 4], steps
    assert {m for _, m, _ in steps} == {4}, "the quick map owns /4"
    assert "mapping entities onto tables" in steps[1][2]
    assert doc["quick"]["mode"] == "quick"


# ═══════════════════════════════════════════════════════════════════════
#  the labels: Persian, and each pipeline its own
# ═══════════════════════════════════════════════════════════════════════


def test_quick_lines_speak_persian():
    """
    The bar's note comes from the map for the pipeline that is running.
    The shared map this replaces once rendered the proposal's "[2/5]
    answering all sections" as the blueprint's "طراحی معماری".
    """
    job = jobs.Job("blueprint", "blueprint")
    S._stage_reporter(job, 4, labels=S._QUICK_BLUEPRINT_LABELS_FA)(
        "[2/4] mapping entities onto tables...")
    assert (job.done, job.total) == (2, 4)
    assert job.now == "نگاشت موجودیت‌ها روی جدول‌ها"

    prop = jobs.Job("proposal", "proposal")
    S._stage_reporter(prop, 3, labels=S._QUICK_PROPOSAL_LABELS_FA)(
        "[1/3] drafting the proposal (one call)...")
    assert prop.now == "پیش‌نویس پروپوزال در یک کال"

    std = jobs.Job("proposal", "proposal")
    S._stage_reporter(std, 5, labels=S._STANDARD_PROPOSAL_LABELS_FA)(
        "[2/5] answering all sections against the brief...")
    assert std.now == "پاسخ‌دادن به همهٔ بخش‌ها"
    assert std.now != S._STAGE_LABELS_FA[2], \
        "the proposal must not borrow the blueprint's stage names"


# ═══════════════════════════════════════════════════════════════════════
#  the session dispatch: quick takes the one-call engines, standard doesn't
# ═══════════════════════════════════════════════════════════════════════


def _run_proposal_stage(config, registry, monkeypatch, outcomes):
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    monkeypatch.setattr(S.proposal_engine, "quick", outcomes["quick"])
    monkeypatch.setattr(S.proposal_engine, "build_proposal",
                        outcomes["standard"])
    sess = S.Session(config, registry=registry)
    out = sess.handle("یه فروشگاه اینترنتی میخوام")
    assert out["status"] == S.WORKING, out
    job = registry.get(out["job"])
    _wait(job)
    return job


def test_quick_depth_dispatches_the_one_call_proposal(config, registry,
                                                      monkeypatch):
    """
    The proposal-side seam of the same gap the blueprint had: quick()
    existed as a library while the session walked the five-stage loop --
    10-20 calls of a 17-call purse spent on stage one alone. The default
    depth must dispatch to the one-call engine, and its numbered lines
    must drive the bar: 3/3, never a bare name.
    """
    seen = {"quick": 0, "standard": 0}

    def quick_outcome(description, **k):
        seen["quick"] += 1
        report = k.get("progress")
        for line in ("[1/3] drafting the proposal (one call)...",
                     "[2/3] applying the answers to the document...",
                     "[3/3] local gates and save..."):
            report(line)
        return {"project_brief": {"project_name": "X",
                                  "project_type": "shop"},
                "quick_mode": True}

    def standard_outcome(*a, **k):
        seen["standard"] += 1
        return {"project_brief": {"project_name": "Y"}}

    job = _run_proposal_stage(config, registry, monkeypatch,
                              {"quick": quick_outcome,
                               "standard": standard_outcome})

    assert seen == {"quick": 1, "standard": 0}, \
        "quick depth must take the one-call proposal only"
    assert job.state == jobs.DONE
    assert (job.done, job.total) == (3, 3), \
        "the bar must read 3/3, not the bare stage name"
    after = S.Session(config, registry=registry)
    assert after.state == S.PROPOSAL_REVIEW


def test_standard_depth_still_walks_the_full_proposal(config, registry,
                                                      monkeypatch):
    """The insurance a dispatch deserves: explicit standard depth keeps the
    five-stage loop -- and never the one-call map."""
    config.data["build_depth"] = "standard"
    seen = {"quick": 0, "standard": 0}

    def quick_outcome(*a, **k):
        seen["quick"] += 1
        return {"project_brief": {}}

    def standard_outcome(*a, **k):
        seen["standard"] += 1
        return {"project_brief": {"project_name": "Y"}}

    job = _run_proposal_stage(config, registry, monkeypatch,
                              {"quick": quick_outcome,
                               "standard": standard_outcome})

    assert seen == {"quick": 0, "standard": 1}
    assert job.state == jobs.DONE
    assert (job.done, job.total) == (0, 5), \
        "the stub announces nothing numbered, but the plan is declared"
    after = S.Session(config, registry=registry)
    assert after.state == S.PROPOSAL_REVIEW
