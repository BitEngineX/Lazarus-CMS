"""
Regression tests for the standard proposal's hard stage caps
(STANDARD-CAPS-012).

The live test on the owner's own providers (RUN-DELIVERY-REPAIR-5.15.0
follow-up) caught the standard five-stage proposal running 15+ minutes
with no end in sight. `Budget.standard()` carried no caps ("telemetry
only"), so one hanging endpoint stalled `fill_all` for as long as the
provider felt like, and a dead `build_brief` call killed the whole run
with a raw AIError the user saw as English noise.

The contract now:

- `Budget.standard()` carries hard per-stage time caps (brief / fill /
  audit / repair) plus a run-total deadline, enforced through the same
  reserve/send contract quick mode already uses;
- a failed or over-budget brief call degrades to the rule-based brief --
  the standard proposal completes as a flagged, honest document instead
  of dying mid-stage;
- every worker thread inside fill_all / repair / audit routes its sends
  through a reservation installed on THAT thread (the reservation is
  thread-local, so per-worker installation is the only way the meter
  sees the attempts);
- a spent budget yields a complete (degraded) document with ZERO HTTP.

Everything here runs at zero API calls, like the rest of the suite.
"""
import json

import pytest

from lazarus.engine import lib
from lazarus.engine import paths as engine_paths
from lazarus.engine import proposal_engine as pe


@pytest.fixture(autouse=True)
def _workspace(tmp_path, monkeypatch):
    """Keep budget telemetry out of the real workspace."""
    monkeypatch.setattr(engine_paths, "set_workspace", lambda p: None)
    monkeypatch.setattr(engine_paths, "artifact",
                        lambda *parts: str(tmp_path.joinpath(*parts)))


@pytest.fixture(autouse=True)
def _stub_credentials(monkeypatch):
    monkeypatch.setattr(lib, "credentials",
                        lambda: ("http://stub/v1/", "sk-test", "m"))


class _Response:
    """A requests.Response stand-in: 200 with a fixed content body."""

    status_code = 200
    headers = {}

    def __init__(self, content):
        self._content = content
        self.text = content

    def json(self):
        return {"choices": [{"message": {"content": self._content}}]}


BRIEF_JSON = json.dumps({
    "project_name": "Recipe Blog", "project_type": "blog",
    "one_liner": "A personal recipe blog.",
    "target_audience": "home cooks",
    "content_language": "English", "ui_language": "English",
    "ui_direction": "ltr",
    "core_features": ["post recipes", "tag by ingredient"],
    "explicitly_out_of_scope": ["a shop"],
    "has_payments": False, "has_user_accounts": True,
    "has_admin_panel": True, "is_multilingual": False,
    "stack": {"frontend": "React (Vite)", "backend": "Flask",
              "database": "SQLite",
              "hosting": "self-hosted (single process)"},
    "scale": {"concurrent_users": "100", "uptime": "99%"},
    "budget_band": "$0-100", "timeline": "2 weeks",
    "assumptions": [],
})

FILL_JSON = json.dumps({"answers": [
    {"id": "ov1", "answer": "The product is a recipe blog with six core "
                            "sections and a tag system for ingredients."},
    {"id": "ov2", "answer": "The audience is home cooks who follow along "
                            "with seasonal, budget-friendly recipes."},
]})
AUDIT_JSON = json.dumps({"contradictions": []})
REPAIR_JSON = json.dumps({"answer": "A concrete, decisive replacement "
                                    "answer for the flagged question."})


def _dispatch(prompt: str) -> str:
    """Pick the canned reply from what the caller is actually asking."""
    if "decisive project brief" in prompt:
        return BRIEF_JSON
    if '"answers"' in prompt:
        return FILL_JSON
    if "contradictions" in prompt:
        return AUDIT_JSON
    if '"answer"' in prompt:
        return REPAIR_JSON
    raise AssertionError("unexpected prompt: " + prompt[:120])


class _RoutedSession:
    """Never touches the network; answers by prompt shape; counts posts."""

    def __init__(self):
        self.posts: list[str] = []

    def post(self, *args, **kwargs):
        prompt = kwargs["json"]["messages"][-1]["content"]
        self.posts.append(prompt[:60])
        return _Response(_dispatch(prompt))


class _BoomSession:
    """Any HTTP at all is a test failure -- caps must refuse BEFORE it."""

    def __init__(self):
        self.posts: list[str] = []

    def post(self, *args, **kwargs):
        self.posts.append(kwargs.get("url", ""))
        raise AssertionError("a spent budget must never open a socket")


def _spent(stage: str) -> lib.Budget:
    """A standard budget whose one stage's clock ran out long ago."""
    budget = lib.Budget("standard", {stage: (None, 1.0)}, None)
    meter = budget.meter(stage).start()
    meter.seconds = 10_000.0  # the cap is gone; elapsed keeps growing
    return budget


def _briefed_data() -> dict:
    data = pe.blank_proposal()
    data["project_brief"] = json.loads(BRIEF_JSON)
    return data


# ══════════════════════════════════════════════════════════════════════
#  the budget itself
# ══════════════════════════════════════════════════════════════════════


def test_standard_budget_carries_caps():
    """`standard` is no longer telemetry-only: every proposal stage has a
    hard wall-clock cap and the run has a total deadline."""
    budget = lib.Budget.standard()
    for stage in ("brief", "fill", "audit", "repair"):
        assert stage in budget.stage_limits, f"{stage} is uncapped"
        _calls, seconds = budget.stage_limits[stage]
        assert seconds and seconds > 0, f"{stage} has no time cap"
    assert budget.stage_limits["brief"][0] == 1
    assert budget.total_seconds and budget.total_seconds > 0


# ══════════════════════════════════════════════════════════════════════
#  the brief stage degrades instead of dying
# ══════════════════════════════════════════════════════════════════════


def test_brief_failure_degrades_to_a_complete_document(monkeypatch):
    """The live failure: one dead brief call raised out of build_proposal
    and the session landed in a raw-error state. It must land a complete
    rule-based document instead, honestly flagged."""
    monkeypatch.setattr(lib, "_session", _RoutedSession)

    def dead_brief(*args, **kwargs):
        raise lib.AIError("simulated: endpoint refused")

    monkeypatch.setattr(pe, "build_brief", dead_brief)
    data = pe.build_proposal("A personal recipe blog", save=False)
    assert data["brief_degraded"] is True
    brief = data["project_brief"]
    assert brief["project_name"]
    assert any("not model-built" in a for a in brief["assumptions"])
    # the rest of the pipeline still ran on the fallback brief
    assert data["project_proposal"]


# ══════════════════════════════════════════════════════════════════════
#  fill: the stage cap refuses, the workers route through the meter
# ══════════════════════════════════════════════════════════════════════


def test_fill_time_cap_stops_new_sections_with_zero_http(monkeypatch):
    boom = _BoomSession()
    monkeypatch.setattr(lib, "_session", lambda: boom)
    budget = _spent("fill")
    filled = pe.fill_all(_briefed_data(), "A personal recipe blog",
                         budget=budget)
    assert filled == 0
    assert boom.posts == [], "a spent fill cap must refuse before HTTP"


def test_fill_workers_route_sends_through_the_reservation(monkeypatch):
    """The reservation is thread-local: unless each pool worker installs
    its own, the meter never sees the sends and no cap can ever bind.
    After a full fill wave the meter must show one attempt per section."""
    session = _RoutedSession()
    monkeypatch.setattr(lib, "_session", lambda: session)
    budget = lib.Budget("standard", {"fill": (None, 420)}, None)
    data = _briefed_data()
    sections = len(data["project_proposal"])
    filled = pe.fill_all(data, "A personal recipe blog", budget=budget)
    assert filled > 0
    meter = budget.meter("fill").snapshot()
    assert meter["attempts"] == sections, (
        "fill sends bypassed the reservation -- worker threads are not "
        "metered, so no cap can ever stop a hanging provider")
    assert meter["calls"] == sections


# ══════════════════════════════════════════════════════════════════════
#  audit / repair: spent caps degrade, never raise out
# ══════════════════════════════════════════════════════════════════════


def test_audit_degrades_when_its_budget_is_spent(monkeypatch):
    boom = _BoomSession()
    monkeypatch.setattr(lib, "_session", lambda: boom)
    data = _briefed_data()
    first = pe.item_by_id(data, "ts3")
    first["answer"] = "A decisive answer about the product's scope."
    result = pe.audit(data, budget=_spent("audit"))
    assert result["status"] == "partial"
    assert "cap" in result["ai"] or "budget" in result["ai"]
    # the free deterministic cross-check still ran
    assert "contradictions" in result
    assert boom.posts == []


def test_repair_stops_when_its_budget_is_spent(monkeypatch):
    boom = _BoomSession()
    monkeypatch.setattr(lib, "_session", lambda: boom)
    data = _briefed_data()
    repaired = pe.repair(data, "A personal recipe blog",
                         {"ov1": ["too vague to build from"]},
                         {"contradictions": []},
                         budget=_spent("repair"))
    assert repaired == 0
    assert boom.posts == [], "a spent repair cap must refuse before HTTP"


# ══════════════════════════════════════════════════════════════════════
#  the acceptance probe: a spent total yields a document, not a hang
# ══════════════════════════════════════════════════════════════════════


def test_spent_total_yields_a_complete_degraded_document(monkeypatch):
    """Total deadline gone: the standard proposal must complete as a
    flagged rule-based document with ZERO HTTP -- never a raw exception,
    never a hang."""
    boom = _BoomSession()
    monkeypatch.setattr(lib, "_session", lambda: boom)
    data = pe.build_proposal("A personal recipe blog", save=False,
                             budget=lib.Budget("standard", {}, 0.0))
    assert data["brief_degraded"] is True
    assert data["project_brief"]["project_name"]
    assert data["project_proposal"]
    assert boom.posts == [], "a spent total cap must refuse every send"


# ══════════════════════════════════════════════════════════════════════
#  the happy path is untouched by the caps
# ══════════════════════════════════════════════════════════════════════


def test_happy_path_fills_and_meters_every_stage(monkeypatch):
    session = _RoutedSession()
    monkeypatch.setattr(lib, "_session", lambda: session)
    budget = lib.Budget.standard()
    data = pe.build_proposal("A personal recipe blog", save=False,
                             budget=budget)
    assert data.get("brief_degraded") is not True
    snap = budget.snapshot()
    stages = snap["stages"]
    assert stages["brief"]["calls"] == 1
    assert stages["fill"]["calls"] == len(data["project_proposal"])
    assert stages["fill"]["attempts"] == len(data["project_proposal"])
    # 1 initial audit + one re-audit per repair round (the stub fills only
    # two answers, so the gates flag the rest and repair rounds run)
    assert stages["audit"]["calls"] >= 1
    assert not stages["brief"]["degraded"]
    assert not stages["fill"]["degraded"]
