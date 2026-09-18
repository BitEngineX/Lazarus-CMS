"""
Budget and attempts gates for the blueprint engine (T3.1 + T3.2, Issue #15).

T3.1: charges happen at submit, so a unit the quota wall skips used to stay
on the bill -- the zone-2 probe measured 6 real calls billed as 20. The bill
must list only calls that actually happened.

T3.2: the MAX_UNIT_ATTEMPTS gate existed only in `_run_units`, so the two
single-unit stages -- context and architecture -- re-bought a hopeless prompt
on every resume (probe: three resumes, attempts=3, cap at 2, still retrying).
They now hit the same gate and register in `exhausted_units`, so the session
says "keeps failing" instead of mistaking it for a quota wall.

All offline; the workers are fakes, the accounting is real.
"""
import time

import pytest

from lazarus.engine import blueprint_engine as bp
from lazarus.engine import blueprint_units  # T7.1: patch where the name is read


def _design(count):
    """A blank design and `count` fake units named m0..m(count-1)."""
    return bp.blank_blueprint(), [(f"inventory:m{i}", f"m{i}") for i in range(count)]


# ═══════════════════════════════════════════════════════════════════════
#  T3.1 -- the wall does not bill calls it never made
# ═══════════════════════════════════════════════════════════════════════


def test_the_quota_wall_bills_only_calls_that_happened(monkeypatch, tmp_path):
    """Six calls get through, the next ones are refused, the wall rises, and
    every unit behind it is skipped. The bill must equal the calls made --
    not the units queued."""
    monkeypatch.setattr(blueprint_units, "MAX_WORKERS", 1)
    data, units = _design(20)
    served = {"n": 6}
    calls = []

    def worker(payload):
        # A real call takes seconds; the wall rises on the main thread, so a
        # worker without latency outruns it and drains the whole queue before
        # the wall exists. A few milliseconds restore the real ordering.
        time.sleep(0.02)
        calls.append(payload)
        if served["n"] > 0:
            served["n"] -= 1
            return {"ok": True}
        raise bp.AIError("HTTP 429: rate limit exceeded")

    budget = bp.Budget()
    bp._run_units(data, units, worker, lambda d, p, r: None,
                  budget, str(tmp_path / "bp.json"), None)

    assert budget.walled, "the run never reported the wall"
    assert sum(1 for i in range(20) if bp.is_done(data, f"inventory:m{i}")) == 6
    # The wall rises on the main thread, so at most one more call lands in
    # flight after the last refusal; the overshoot is bounded, the billing
    # is exact either way.
    assert len(calls) <= 6 + bp.QUOTA_WALL + bp.MAX_WORKERS
    assert budget.total == len(calls), (
        f"billed {budget.total} calls for {len(calls)} real attempts"
    )
    assert all(bp.attempts_on(data, f"inventory:m{i}") == 0 for i in range(20)), \
        "quota skips must not burn attempts"


def test_a_refunded_skip_is_retried_as_new_on_the_next_run(monkeypatch, tmp_path):
    """A unit the wall skipped is neither done nor failed: the next run
    (quota reset) retries it exactly as if it were new."""
    monkeypatch.setattr(blueprint_units, "MAX_WORKERS", 1)
    data, units = _design(5)
    served = {"n": 1}

    def worker(payload):
        time.sleep(0.02)
        if served["n"] > 0:
            served["n"] -= 1
            return {"ok": True}
        raise bp.AIError("HTTP 429: rate limit exceeded")

    budget = bp.Budget()
    bp._run_units(data, units, worker, lambda d, p, r: None,
                  budget, str(tmp_path / "bp.json"), None)
    assert budget.walled
    skipped = [f"m{i}" for i in range(5)
               if not bp.is_done(data, f"inventory:m{i}")]
    assert skipped, "the wall should have left units untouched"

    retried = []
    budget2 = bp.Budget()
    bp._run_units(data, units, lambda p: retried.append(p) or {"ok": True},
                  lambda d, p, r: None,
                  budget2, str(tmp_path / "bp.json"), None)
    assert sorted(retried) == sorted(skipped), "the retry replayed finished work"


# ═══════════════════════════════════════════════════════════════════════
#  T3.2 -- context and architecture hit the attempts gate too
# ═══════════════════════════════════════════════════════════════════════


def _exhaust(data, unit, times):
    for _ in range(times):
        bp.mark_failed(data, unit, f"bad prompt: {unit}", transient=False)


def test_the_context_stage_stops_retrying_a_hopeless_prompt(
        monkeypatch, tmp_path):
    """The probe, replayed: with the cap at 2, a context that failed twice
    (the probe watched it fail three times) must make no further call."""
    data = bp.blank_blueprint()
    _exhaust(data, "context", bp.MAX_UNIT_ATTEMPTS + 1)

    def boom(proposal):
        raise AssertionError("the context call ran past the attempts cap")

    monkeypatch.setattr(bp, "build_context", boom)
    msgs = []
    # The gate reads the checkpoint on disk, exactly as a resume would.
    bp.save_blueprint(data, str(tmp_path / "bp.json"))
    out = bp.build_blueprint({}, path=str(tmp_path / "bp.json"),
                             progress=msgs.append)

    # The blank template presets these keys (design_context: None, an empty
    # architecture shape); what matters is that nothing was built into them.
    assert not out.get("design_context")
    assert not bp.is_done(out, "context")
    assert bp.exhausted_units(out).get("context") == "bad prompt: context"
    assert any("keeps failing" in m for m in msgs)


def test_the_architecture_stage_stops_retrying_a_hopeless_prompt(
        monkeypatch, tmp_path):
    """Same gate one stage later: a written-off architecture prompt is not
    re-bought on every resume."""
    data = bp.blank_blueprint()
    data["design_context"] = {"project_name": "X", "actors": [],
                              "capabilities": []}
    bp.mark_done(data, "context")
    _exhaust(data, "architecture", bp.MAX_UNIT_ATTEMPTS)

    def boom(d):
        raise AssertionError("the architecture call ran past the attempts cap")

    monkeypatch.setattr(bp, "build_architecture", boom)
    msgs = []
    bp.save_blueprint(data, str(tmp_path / "bp.json"))
    out = bp.build_blueprint({}, path=str(tmp_path / "bp.json"),
                             progress=msgs.append)

    assert not bp.is_done(out, "architecture")
    assert bp.exhausted_units(out).get("architecture") == "bad prompt: architecture"
    assert any("keeps failing" in m for m in msgs)


def test_a_unit_below_the_cap_still_gets_its_call(monkeypatch, tmp_path):
    """The gate must not overcorrect: a transient failure keeps attempts at
    zero, and a single non-transient failure is still retried once more."""
    data = bp.blank_blueprint()
    bp.mark_failed(data, "context", "a blip", transient=True)
    _exhaust(data, "context", 1)          # attempts = 1 < cap 2

    called = []

    def fake_context(proposal):
        called.append(1)
        return {"project_name": "X", "actors": [], "capabilities": []}

    monkeypatch.setattr(bp, "build_context", fake_context)
    monkeypatch.setattr(bp, "build_architecture",
                        lambda d: {"layers": [], "modules": []})

    bp.build_blueprint({}, path=str(tmp_path / "bp.json"))
    assert called == [1], "the gate swallowed a unit that still had attempts"
