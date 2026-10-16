"""
Regression test for PB-01: the stop signal must reach the unit driver.

The audit probe: a 10-module blueprint, two workers, the user presses stop
right after the first wave is in flight -- and every one of the ten units
still started (`units_started=10`). The primitive `_run_units` has handled
`should_stop` correctly since the split; the orchestrator simply never
passed it. This test pins the orchestrator contract at zero API calls:

- after a stop, no unit past the in-flight wave ever starts;
- the queued units are neither built nor billed nor marked failed;
- the wave that was already running finishes and checkpoints (resume keeps it).
"""
import threading

from lazarus.engine import blueprint_engine as bp
from lazarus.engine import blueprint_units


def test_build_blueprint_propagates_stop_to_the_unit_driver(monkeypatch, tmp_path):
    monkeypatch.setattr(blueprint_units, "MAX_WORKERS", 2)

    started, release = threading.Event(), threading.Event()
    stop = {"on": False}
    calls = []

    def fake_context(proposal):
        return {"project_name": "Same",
                "actors": [{"id": "a1", "name": "A"}],
                "capabilities": [{"id": "c1", "actor": "a1",
                                  "statement": "s"}]}

    def fake_architecture(data):
        return {
            "style": "layered",
            "layers": [{"id": "l1", "name": "L", "responsibility": "r",
                        "contains": [f"m{i}" for i in range(10)]}],
            "modules": [{"id": f"m{i}", "name": f"M{i}", "layer": "l1",
                         "responsibility": "r", "depends_on": []}
                        for i in range(10)],
        }

    def fake_inventory(data, module):
        calls.append(module["id"])
        if len(calls) >= 2:          # the first wave is in flight
            started.set()
        release.wait(timeout=5)
        return {"classes": []}

    monkeypatch.setattr(bp, "build_context", fake_context)
    monkeypatch.setattr(bp, "build_architecture", fake_architecture)
    monkeypatch.setattr(bp, "build_inventory", fake_inventory)
    monkeypatch.setattr(bp, "_apply_inventory", lambda d, m, r: None)

    proposal = {"project_brief": {"project_name": "Same"}}
    box = {}

    def runner():
        box["data"] = bp.build_blueprint(
            proposal, path=str(tmp_path / "bp.json"), resume=False,
            should_stop=lambda: stop["on"])

    th = threading.Thread(target=runner)
    th.start()
    try:
        assert started.wait(timeout=10), "the first wave never started"
        stop["on"] = True            # the user presses stop after wave 1
        release.set()
        th.join(timeout=30)
    finally:
        assert not th.is_alive(), "the run hung after the stop"

    data = box["data"]
    assert sorted(calls) == ["m0", "m1"], (
        f"every queued unit started after the stop: {sorted(calls)}")
    assert bp.is_done(data, "inventory:m0")
    assert bp.is_done(data, "inventory:m1")
    for i in range(2, 10):
        assert not bp.is_done(data, f"inventory:m{i}"), \
            f"m{i} ran after the stop"
        assert bp.attempts_on(data, f"inventory:m{i}") == 0, \
            f"a skipped unit ({f'm{i}'}) must not count as failed"
