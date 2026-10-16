"""
Regression tests for PB-04: the blueprint mode is authoritative.

The audit probe: a quick checkpoint resumed by a standard run kept the
`quick` telemetry key -- `blueprint_report` advertised it and the session
walked the "complete quick design" branch while the artifact's completed
list held standard units. The probe output was
`quick_present=True; report_has_quick=True; completed=['quick','context']`.

The new contract: both writers stamp `data["mode"]`; a standard run
refuses to inherit quick state (fresh rebuild); consumers branch on the
mode, with a legacy fallback for artifacts written before the field.
"""
import time

import pytest

from lazarus.engine import blueprint_engine as bp
from lazarus.modules import jobs, projects, session as S


class FakeConfig:
    def __init__(self, base):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": "", "model": "m"}}


def _quick_checkpoint(path):
    """A quick artifact exactly as quick_blueprint writes it."""
    data = bp.blank_blueprint()
    data["mode"] = "quick"
    data["source"] = {"project_name": "Same", "mode": "quick"}
    data["quick"] = {"mode": "quick", "calls": 1, "degraded": False,
                     "pages": 5, "entities": 3}
    data["progress"]["completed"] = ["quick"]
    data["design_context"] = {"project_name": "QUICK_CTX"}
    bp.save_blueprint(data, str(path))
    return data


@pytest.fixture
def registry():
    return jobs.Registry()


def test_a_standard_run_on_a_quick_checkpoint_starts_fresh(monkeypatch,
                                                           tmp_path):
    path = str(tmp_path / "bp.json")
    _quick_checkpoint(path)
    calls = []

    def fake_context(proposal):
        calls.append(1)
        return {"project_name": "STANDARD_CTX", "actors": [],
                "capabilities": []}

    monkeypatch.setattr(bp, "build_context", fake_context)

    proposal = {"project_brief": {"project_name": "Same"}}
    data = bp.build_blueprint(proposal, path=path, resume=True,
                              only="context")

    assert len(calls) == 1, "the standard run rebuilt the context"
    assert data["mode"] == "standard"
    assert "quick" not in data, "the quick state survived the transition"
    assert data["progress"]["completed"] == ["context"], \
        "the quick completion marker leaked into the standard ledger"
    assert data["design_context"]["project_name"] == "STANDARD_CTX"


def test_the_report_branches_on_the_mode_not_the_key():
    standard_with_legacy_key = {
        "mode": "standard",
        "quick": {"calls": 1, "degraded": False},   # inherited, not earned
        "progress": {"completed": ["context", "architecture"], "failed": {},
                     "calls_used": 2},
    }
    report = bp.blueprint_report(standard_with_legacy_key)
    assert "quick" not in report, "a standard run advertised quick numbers"

    quick_artifact = {
        "mode": "quick",
        "quick": {"calls": 1, "degraded": False, "pages": 5, "entities": 3},
        "progress": {"completed": ["quick"], "failed": {}, "calls_used": 1},
    }
    assert "quick" in bp.blueprint_report(quick_artifact)


def test_legacy_artifacts_still_read_as_quick():
    legacy = {
        # no `mode` field: written before the stamp existed
        "quick": {"calls": 1, "degraded": False},
        "progress": {"completed": ["quick"], "failed": {}, "calls_used": 1},
    }
    assert bp.blueprint_mode(legacy) == "quick"
    assert "quick" in bp.blueprint_report(legacy)


def test_the_session_takes_the_standard_branch_for_a_standard_result(
        monkeypatch, tmp_path, registry):
    config = FakeConfig(tmp_path)
    config.data["build_depth"] = "standard"   # force the standard path
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    monkeypatch.setattr(S.proposal_engine, "load_proposal",
                        lambda path: {"project_brief":
                                      {"project_name": "Same"}})
    # A standard result that still carries a quick key -- the exact mixed
    # shape the audit probe produced.
    monkeypatch.setattr(S.blueprint_engine, "build_blueprint",
                        lambda *a, **k: {
                            "mode": "standard",
                            "quick": {"mode": "quick", "calls": 1,
                                      "degraded": False, "pages": 5,
                                      "entities": 3, "seconds": 1},
                            "progress": {"completed": ["context",
                                                       "architecture"],
                                         "failed": {}, "calls_used": 2},
                            "design_context": {"project_name": "X"},
                            "architecture": {"modules": [{"id": "m0"}]},
                        })
    monkeypatch.setattr(S.blueprint_engine, "remaining_units", lambda d: 0)

    project = projects.get(config, "a shop")
    projects.set_current(config, project)
    sess = S.Session(config, registry=registry)
    sess.data["state"] = S.PROPOSAL_REVIEW
    sess.save()
    out = sess.handle("بله")                  # approve -> blueprint
    assert out["status"] == S.WORKING, out
    job = registry.get(out["job"])
    deadline = time.time() + 5
    while job.state == jobs.RUNNING and time.time() < deadline:
        time.sleep(0.01)

    response = (job.result or {}).get("response", "")
    assert "pages" not in response and "صفحه" not in response, (
        "the session announced a complete quick design for a standard run: "
        + response)
    assert S.Session(config, registry=registry).state == S.BLUEPRINT_REVIEW
