"""
Fast Mode foundations: the Budget, the one-call proposal, quick intake.

Everything here runs without a single real API call -- the model is a stub
everywhere, because the point of the budget is to be verifiable offline:
the caps, the watchdog, the telemetry and the degrade paths are all
deterministic. The standard pipeline is only touched to prove it still
behaves (test_standard_paths_untouched).
"""
import json
import threading

import pytest

from lazarus.engine import intake, lib, proposal_engine
from lazarus.engine.lib import AIError, Budget, BudgetExceeded
from lazarus.engine.profiles import quick as quick_profile
from lazarus.engine.profiles import available as available_profiles


# ─────────────────────────── stubs ──────────────────────────────────────


class ScriptedJSON:
    """A stub ask_json: scripted replies, counted calls."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0

    def __call__(self, prompt, system="", **_):
        self.calls += 1
        reply = self.replies.pop(0) if self.replies else None
        if isinstance(reply, Exception):
            raise reply
        return reply


def one_call_reply(answer_over=None):
    """A valid quick-proposal reply: full brief + answers for every id."""
    answers = {}
    for section, items in (proposal_engine.blank_proposal()
                           ["project_proposal"].items()):
        for item in items:
            answers[item["id"]] = (
                f"Decisive answer for {item['id']} in the {section} section, "
                "committed to the brief's stack and scope without hedging.")
        if section == "overview":
            answers["ov1"] = "Cookbook Circle"
    if answer_over:
        answers.update(answer_over)
    brief = {
        "project_name": "Cookbook Circle",
        "project_type": "blog",
        "one_liner": "A community cookbook for home cooks.",
        "target_audience": "home cooks",
        "content_language": "English",
        "ui_language": "English",
        "ui_direction": "ltr",
        "core_features": ["recipes", "search", "comments"],
        "explicitly_out_of_scope": ["payments"],
        "has_payments": False,
        "has_user_accounts": True,
        "has_admin_panel": True,
        "is_multilingual": False,
        "stack": {"frontend": "React", "backend": "Flask",
                  "database": "SQLite", "hosting": "self-hosted"},
        "scale": {"concurrent_users": "200", "uptime": "99%"},
        "budget_band": "$0-500",
        "timeline": "2 weeks",
        "assumptions": [],
    }
    return {"brief": brief, "answers": answers}


LONG_DESCRIPTION = (
    "I want a community cookbook website where home cooks publish recipes "
    "with photos, search by ingredient, and comment on each other's dishes. "
    "It needs an admin panel for moderation and simple user accounts.")


# ───────────────────────── Budget caps ──────────────────────────────────


def test_quick_budget_call_cap_blocks_and_degrades():
    budget = Budget.quick()
    meter = budget.meter("proposal")
    meter.charge()                      # the one allowed call
    with pytest.raises(BudgetExceeded):
        meter.charge()                  # the second is refused
    snap = meter.snapshot()
    assert snap["calls"] == 1
    assert snap["degraded"] is True
    assert "call cap 1 reached" in snap["degrade_reasons"][0]


def test_quick_budget_stage_table_matches_spec():
    limits = lib.QUICK_STAGE_LIMITS
    assert limits["proposal"] == (1, 180)
    assert limits["blueprint"] == (3, 420)
    assert limits["build"] == (8, 720)
    assert limits["runtime_agent"] == (4, 240)
    assert lib.QUICK_TOTAL_SECONDS == 2000.0
    # compile/assemble are local: zero calls, generous seconds
    assert limits["compile"] == (0, 90)
    assert limits["assemble"] == (0, 60)


def test_standard_budget_caps_the_proposal_stages():
    """STANDARD-CAPS-012: the standard proposal's stages spend against hard
    wall-clock caps now; stages OUTSIDE the proposal stay telemetry-only."""
    budget = Budget.standard()
    for stage in ("brief", "fill", "audit", "repair"):
        _calls, seconds = budget.stage_limits[stage]
        assert seconds and seconds > 0
    # a stage outside the proposal is still uncapped ...
    meter = budget.meter("build")
    for _ in range(1000):
        meter.charge()
    assert meter.snapshot()["calls"] == 1000
    assert budget.seconds_left() is not None  # ... but the run total binds


def test_meter_is_thread_safe():
    budget = Budget.standard()
    meter = budget.meter("build")

    def hammer():
        for _ in range(200):
            meter.charge()

    threads = [threading.Thread(target=hammer) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert meter.snapshot()["calls"] == 1600


def test_meter_time_cap_beat():
    budget = Budget.quick()
    meter = budget.meter("intake")          # cap: 60s
    meter.start()
    meter.max_seconds = 0.0                 # shrink for the test
    with pytest.raises(BudgetExceeded):
        meter.beat()
    assert meter.snapshot()["degraded"] is True


def test_watchdog_fires_total_cap_and_degrades_all():
    budget = Budget.quick(total_seconds=0.05)
    fired = []
    budget.meter("build").charge(1)
    budget.watchdog_start(callback=lambda elapsed: fired.append(elapsed))
    deadline = lib.QUICK_TOTAL_SECONDS
    for _ in range(200):
        if budget.total_over():
            break
        time_wait = 0.01
        import time as _t
        _t.sleep(time_wait)
    assert budget.total_over() is True
    assert fired, "callback must run when the total cap fires"
    snap = budget.snapshot()
    assert snap["stages"]["build"]["degraded"] is True
    assert any("run total cap" in r
               for r in snap["stages"]["build"]["degrade_reasons"])
    budget.watchdog_stop()
    del deadline


def test_telemetry_save_writes_project_json(tmp_path):
    budget = Budget.quick()
    m = budget.meter("proposal")
    m.charge()
    m.degrade("schema retry burned")
    path = budget.save(str(tmp_path / "budget_telemetry.json"))
    data = json.loads(open(path, encoding="utf-8").read())
    assert data["mode"] == "quick"
    assert data["stages"]["proposal"]["calls"] == 1
    assert data["stages"]["proposal"]["degraded"] is True


# ──────────────────── the one-call proposal ─────────────────────────────


def test_quick_proposal_happy_path_is_one_call(monkeypatch, tmp_path):
    fake = ScriptedJSON([one_call_reply()])
    monkeypatch.setattr(proposal_engine, "ask_json", fake)
    budget = Budget.quick()
    out = proposal_engine.quick(LONG_DESCRIPTION, save=False, budget=budget)

    assert fake.calls == 1
    assert out["mode"] == "quick"
    assert out["quick_mode"] is True
    assert out["quick_degraded"] is False
    assert out["project_brief"]["project_name"] == "Cookbook Circle"
    assert out["detected_language"] == "English"
    assert out["project_brief"]["stack"]["database"] == "SQLite"  # bound
    filled = sum(1 for _, item in proposal_engine.iter_items(out)
                 if str(item.get("answer") or "").strip())
    assert filled == proposal_engine.count_questions(out)
    assert out["audit"]["status"] == "local_only_quick"
    assert "contradictions" in out["audit"]
    snap = budget.snapshot()
    assert snap["stages"]["proposal"]["calls"] == 1


def test_quick_proposal_writes_telemetry_to_workspace(monkeypatch, tmp_path):
    from lazarus.engine import paths
    monkeypatch.setattr(paths, "_workspace", str(tmp_path))
    fake = ScriptedJSON([one_call_reply()])
    monkeypatch.setattr(proposal_engine, "ask_json", fake)
    proposal_engine.quick(LONG_DESCRIPTION,
                          path=str(tmp_path / "proposal.json"),
                          budget=Budget.quick())
    telemetry = json.loads(
        open(str(tmp_path / "budget_telemetry.json"), encoding="utf-8").read())
    assert telemetry["mode"] == "quick"
    assert telemetry["stages"]["proposal"]["calls"] == 1
    saved = json.loads(
        open(str(tmp_path / "proposal.json"), encoding="utf-8").read())
    assert saved["quick_mode"] is True


def test_quick_proposal_schema_retry_only_once(monkeypatch):
    fake = ScriptedJSON(["this is not json at all", one_call_reply()])
    monkeypatch.setattr(proposal_engine, "ask_json", fake)
    out = proposal_engine.quick(LONG_DESCRIPTION, save=False,
                                budget=Budget.quick())
    assert fake.calls == 2                       # one corrective retry
    assert out["quick_degraded"] is False
    assert out["project_brief"]["project_name"] == "Cookbook Circle"


def test_quick_proposal_missing_answers_are_flagged_not_fatal(monkeypatch):
    reply = one_call_reply({"ov2": "", "fr1": None})
    del reply["answers"]["dm1"]
    fake = ScriptedJSON([reply])
    monkeypatch.setattr(proposal_engine, "ask_json", fake)
    out = proposal_engine.quick(LONG_DESCRIPTION, save=False,
                                budget=Budget.quick())
    empty = [item["id"] for _, item in proposal_engine.iter_items(out)
             if not str(item.get("answer") or "").strip()]
    assert set(empty) == {"ov2", "fr1", "dm1"}
    # the local gates flag every empty answer honestly
    for _, item in proposal_engine.iter_items(out):
        if item["id"] in empty:
            assert item["issues"]


def test_quick_proposal_degrades_without_ai(monkeypatch):
    fake = ScriptedJSON([AIError("endpoint down")])
    monkeypatch.setattr(proposal_engine, "ask_json", fake)
    out = proposal_engine.quick("یک فروشگاه اینترنتی برای کتاب فارسی میخوام "
                                "با سبد خرید و پرداخت زرین‌پال",
                                save=False, budget=Budget.quick())
    assert out["quick_degraded"] is True
    assert out["quick_mode"] is True
    # rule-based brief: language detected locally, stack bound to profile
    assert out["project_brief"]["content_language"] == "Persian"
    assert out["project_brief"]["ui_direction"] == "rtl"
    assert out["project_brief"]["stack"]["backend"] == "Flask"
    assert all(not str(item.get("answer") or "").strip()
               for _, item in proposal_engine.iter_items(out))


def test_quick_proposal_respects_exhausted_budget(monkeypatch):
    fake = ScriptedJSON([one_call_reply()])
    monkeypatch.setattr(proposal_engine, "ask_json", fake)
    budget = Budget.quick()
    budget.meter("proposal").charge()            # spend the one call first
    out = proposal_engine.quick(LONG_DESCRIPTION, save=False, budget=budget)
    assert out["quick_degraded"] is True
    assert fake.calls == 0                       # the call was refused


def test_quick_proposal_persian_brief_rtl(monkeypatch):
    reply = one_call_reply()
    reply["brief"]["content_language"] = "Persian"
    reply["brief"]["ui_direction"] = "rtl"
    fake = ScriptedJSON([reply])
    monkeypatch.setattr(proposal_engine, "ask_json", fake)
    out = proposal_engine.quick(LONG_DESCRIPTION, save=False,
                                language="Persian", budget=Budget.quick())
    assert out["detected_language"] == "Persian"
    assert out["project_brief"]["ui_direction"] == "rtl"


def test_standard_paths_untouched():
    """build_brief's normalizer is shared with quick -- same output either way."""
    raw = one_call_reply()["brief"]
    from lazarus.engine.proposal_engine import _normalize_brief
    brief = _normalize_brief(dict(raw), "")
    assert brief["stack"]["backend"] == "Flask"
    assert brief["project_name"] == "Cookbook Circle"


# ─────────────────────── quick intake ───────────────────────────────────


def test_quick_admission_zero_calls():
    short = intake.quick_admission("یه سایت میخوام")
    assert short["ready"] is False
    assert short["reasons"] and "too short" in short["reasons"][0]

    good = intake.quick_admission(LONG_DESCRIPTION)
    assert good["ready"] is True
    assert good["reasons"] == []
    assert good["language"] == "English"

    persian = intake.quick_admission(
        "میخوام یه وبلاگ آشپزی فارسی بسازم با دستور پخت و عکس برای "
        "کاربران ایرانی که بتونن نظر بذارن")
    assert persian["ready"] is True
    assert persian["language"] == "Persian"


def test_quick_summary_spends_exactly_one_call(monkeypatch):
    seen = []

    def fake_ask_ai(prompt, system="", **_):
        seen.append(prompt)
        return "A Persian cooking blog with recipes, photos and comments."

    monkeypatch.setattr(intake, "ask_ai", fake_ask_ai)
    budget = Budget.quick()
    out = intake.quick_summary("وبلاگ آشپزی", budget=budget)
    assert "cook" in out
    assert len(seen) == 1
    assert budget.snapshot()["stages"]["intake"]["calls"] == 1
    assert budget.snapshot()["stages"]["intake"]["degraded"] is False


def test_quick_summary_degrades_to_raw_text(monkeypatch):
    def dead(prompt, system="", **_):
        raise AIError("no key")

    monkeypatch.setattr(intake, "ask_ai", dead)
    budget = Budget.quick()
    out = intake.quick_summary(LONG_DESCRIPTION, budget=budget)
    assert out == LONG_DESCRIPTION               # caller still has something
    snap = budget.snapshot()["stages"]["intake"]
    assert snap["degraded"] is True


# ─────────────────────── the quick profile ──────────────────────────────


def test_quick_profile_contract():
    from lazarus.engine.profiles import flask_react_sqlite as base

    assert quick_profile.NO_VENV is True
    assert quick_profile.NAME == "flask_react_sqlite_quick"
    assert quick_profile.NAME in available_profiles()
    # the default profile is untouched
    from lazarus.engine.profiles import DEFAULT
    assert DEFAULT == base.NAME
    # identical mapping surface: same files for the same inputs
    assert quick_profile.route_file("posts") == base.route_file("posts")
    assert quick_profile.model_file("Post") == base.model_file("Post")
    assert quick_profile.LAUNCHER_FILE == base.LAUNCHER_FILE
    assert quick_profile.PROTECTED_FILES == base.PROTECTED_FILES


def test_quick_profile_describe_marks_mode():
    info = quick_profile.describe()
    assert info["profile"] == "flask_react_sqlite_quick"
    assert info["mode"] == "quick"
    assert info["no_venv"] is True
    # the stack identity recorded in compiled programs is unchanged
    from lazarus.engine.profiles import flask_react_sqlite as base
    assert info["stack"] == base.describe()["stack"]


def test_quick_profile_compiles_like_standard():
    """The compiler must not notice it is in quick mode (same contract)."""
    from lazarus.engine import compiler_engine, reference_rom
    blueprint = reference_rom.blueprint()
    standard = compiler_engine.compile_blueprint(blueprint)
    quick = compiler_engine.compile_blueprint(
        blueprint, profile_name="flask_react_sqlite_quick")
    # same ISA surface; only the recorded target differs
    assert len(quick["instructions"]) == len(standard["instructions"])
    assert quick["target"]["profile"] == "flask_react_sqlite_quick"
    assert quick["target"]["no_venv"] is True
    assert quick["target"]["stack"] == standard["target"]["stack"]


def test_quick_profile_with_quick_depth_compiles_backend_core():
    """profile quick + depth quick: the shape C's no-venv build consumes."""
    from lazarus.engine import compiler_engine, reference_rom
    blueprint = reference_rom.blueprint()
    quick = compiler_engine.compile_blueprint(
        blueprint, profile_name="flask_react_sqlite_quick", depth="quick")
    standard = compiler_engine.compile_blueprint(blueprint)

    def files(program):
        return {w for i in program["instructions"]
                for w in (i.get("writes") or [])}

    quick_files, standard_files = files(quick), files(standard)
    assert quick_files <= standard_files      # a subset, never new surfaces
    assert len(quick["instructions"]) < len(standard["instructions"])
    # no frontend toolchain file is asked for, so npm can be skipped
    assert not any("package.json" in w for w in quick_files)
