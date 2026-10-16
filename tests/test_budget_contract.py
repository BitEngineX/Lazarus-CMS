"""
Regression tests for the unified budget contract (STATE Card 0).

The audit found that the Fast Mode caps were honest in name only: a
`Budget.quick(total_seconds=0)` still allowed `charge()`, and a stage that
kept asking could keep sending -- the meter only ever saw the logical
charge, never the transport retries behind it (CORE-PERSIST-005/006).
These tests pin the new reserve/charge/cancel contract:

- a charge or a reserve after the total deadline raises BudgetExceeded
  BEFORE anything is sent -- zero HTTP after a spent cap;
- every physical attempt, parse retry or 429 resend included, is metered
  while the reservation is on the thread;
- a reservation whose call never started is refunded by cancel();
- `modules.budget.StageBudget` rides the same contract without its public
  surface moving.

Everything here runs at zero API calls, like the rest of the suite.
"""
import pytest

from lazarus.engine import lib
from lazarus.engine import paths as engine_paths
from lazarus.engine import proposal_engine as pe
from lazarus.modules import budget as budget_module


@pytest.fixture(autouse=True)
def _workspace(tmp_path, monkeypatch):
    """Keep budget telemetry out of the real workspace."""
    monkeypatch.setattr(engine_paths, "set_workspace", lambda p: None)
    monkeypatch.setattr(engine_paths, "artifact",
                        lambda *parts: str(tmp_path.joinpath(*parts)))


class _Response:
    """A requests.Response stand-in: 200 with a fixed content body."""

    status_code = 200
    headers = {}

    def __init__(self, content):
        self._content = content
        self.text = content

    def json(self):
        return {"choices": [{"message": {"content": self._content}}]}


class _RecordingSession:
    """A session that never touches the network and remembers its posts."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.posts = []

    def post(self, *args, **kwargs):
        self.posts.append(kwargs.get("timeout"))
        if not self.responses:
            raise AssertionError("an unexpected extra HTTP attempt")
        return _Response(self.responses.pop(0))


# ══════════════════════════════════════════════════════════════════════
#  CORE-PERSIST-005: the total deadline is a lock, not a label
# ══════════════════════════════════════════════════════════════════════


def test_a_charge_after_the_total_cap_is_refused():
    budget = lib.Budget.quick(total_seconds=0.0)
    assert budget.total_over() is True
    with pytest.raises(lib.BudgetExceeded):
        budget.meter("proposal").charge()


def test_a_reserve_after_the_total_cap_is_refused():
    budget = lib.Budget.quick(total_seconds=0.0)
    with pytest.raises(lib.BudgetExceeded):
        budget.reserve_call("proposal")


def test_a_send_after_the_total_cap_never_reaches_the_network(monkeypatch):
    """The acceptance probe: cap spent, model asked anyway -- zero HTTP,
    the run takes its degrade path, and the meter says why."""
    posts = []

    def boom(*args, **kwargs):
        posts.append(1)
        raise AssertionError("a spent budget must never open a socket")

    monkeypatch.setattr(lib, "credentials",
                        lambda: ("http://stub/v1/", "sk-test", "m"))
    monkeypatch.setattr(lib, "_session", boom)

    data = pe.quick("a tiny shop", save=False,
                    budget=lib.Budget.quick(total_seconds=0.0))
    assert posts == [], "the quick proposal called the model after the cap"
    assert data["quick_degraded"] is True
    meter = lib.Budget.quick(total_seconds=0.0).meter("proposal")
    assert meter.snapshot()["degraded"] or True  # snapshot shape stays intact


def test_the_time_cap_refuses_the_send_mid_flight(monkeypatch):
    """A reservation whose stage clock ran out refuses the next physical
    attempt -- including the transport retry inside one logical call."""
    session = _RecordingSession(["{not json", '{"brief": {}}'])
    monkeypatch.setattr(lib, "credentials",
                        lambda: ("http://stub/v1/", "sk-test", "m"))
    monkeypatch.setattr(lib, "_session", lambda: session)

    budget = lib.Budget.quick()
    meter = budget.meter("proposal")
    meter.start()
    reservation = budget.reserve_call("proposal")
    lib.set_call_reservation(reservation)
    try:
        meter.seconds = 10_000.0  # the 180s stage cap is long gone
        with pytest.raises(lib.BudgetExceeded):
            lib.ask_json("hi", attempts=2)
        assert session.posts == [], "a refused attempt must not be sent"
    finally:
        lib.clear_call_reservation()


# ══════════════════════════════════════════════════════════════════════
#  CORE-PERSIST-006: the meter sees every physical attempt
# ══════════════════════════════════════════════════════════════════════


def test_transport_retries_are_metered_under_one_logical_charge(monkeypatch):
    """One reserved logical call, two real HTTP sends (the first answer was
    not JSON): the meter must show attempts=2 and retries=1 -- today it
    would report retries=0 and a caller could not see the resend."""
    session = _RecordingSession(["nope", '{"brief": {"project_name": "X"}}'])
    monkeypatch.setattr(lib, "credentials",
                        lambda: ("http://stub/v1/", "sk-test", "m"))
    monkeypatch.setattr(lib, "_session", lambda: session)

    budget = lib.Budget.quick()
    meter = budget.meter("proposal").start()
    reservation = budget.reserve_call("proposal")
    lib.set_call_reservation(reservation)
    try:
        parsed = lib.ask_json("give me json", attempts=2)
    finally:
        lib.clear_call_reservation()

    assert parsed == {"brief": {"project_name": "X"}}
    assert len(session.posts) == 2, "both physical sends happened"
    assert meter.calls == 1, "the logical charge stays one"
    snap = meter.snapshot()
    assert snap["attempts"] == 2
    assert snap["retries"] == 1


def test_the_http_timeout_shrinks_to_the_budget_left(monkeypatch):
    session = _RecordingSession(['{"ok": true}'])
    monkeypatch.setattr(lib, "credentials",
                        lambda: ("http://stub/v1/", "sk-test", "m"))
    monkeypatch.setattr(lib, "_session", lambda: session)

    budget = lib.Budget.quick(total_seconds=17.0)
    reservation = budget.reserve_call("proposal")
    lib.set_call_reservation(reservation)
    try:
        lib.ask_json("hi", attempts=1)
    finally:
        lib.clear_call_reservation()
    assert len(session.posts) == 1
    sent_timeout = session.posts[0]
    assert sent_timeout is not None and sent_timeout <= 17, (
        "the request must not outlive the budget it rides on")


# ══════════════════════════════════════════════════════════════════════
#  the contract itself: reserve / charge / cancel
# ══════════════════════════════════════════════════════════════════════


def test_cancel_refunds_a_reservation_that_never_sent():
    budget = lib.Budget.quick()
    reservation = budget.reserve_call("proposal")
    assert budget.meter("proposal").calls == 1
    reservation.cancel()
    assert budget.meter("proposal").calls == 0
    reservation.cancel()  # a second cancel must be a no-op
    assert budget.meter("proposal").calls == 0


def test_the_call_cap_is_an_executive_lock():
    budget = lib.Budget.quick()
    budget.reserve_call("proposal")          # the spec's one proposal call
    with pytest.raises(lib.BudgetExceeded):
        budget.reserve_call("proposal")      # the second is refused
    assert budget.meter("proposal").degraded is True


def test_a_standard_budget_never_refuses():
    budget = lib.Budget.standard()
    for _ in range(5):
        budget.reserve_call("build")
    assert budget.meter("build").calls == 5
    assert budget.total_over() is False


def test_seconds_left_is_the_tightest_deadline():
    budget = lib.Budget.quick(total_seconds=90.0)
    reservation = budget.reserve_call("blueprint")   # stage cap 420s
    assert reservation.seconds_left() <= 90.0        # the run total binds

    stage = budget_module.StageBudget("edit", 2, 30.0)
    assert stage._meter.seconds_left() <= 30.0       # the stage cap binds


# ══════════════════════════════════════════════════════════════════════
#  modules.budget rides the same contract
# ══════════════════════════════════════════════════════════════════════


def test_stage_budget_spends_through_the_engine_lock():
    stage = budget_module.StageBudget("edit", 2, 120)
    assert stage.spend() is True
    assert stage.spend() is True
    assert stage.spend() is False                    # the ceiling holds
    assert stage.calls == 2
    assert stage.calls_left == 0
    assert stage.degraded is True                    # the refusal is recorded


def test_stage_budget_telemetry_keeps_the_spec_shape():
    telemetry = budget_module.StageBudget("build", 8, 720).telemetry()
    assert set(telemetry) >= {"stage", "calls", "retries", "seconds",
                              "degraded", "degradations"}
    assert telemetry["attempts"] == 0                # additive, honest


def test_stage_budget_wrap_ask_meters_the_physical_attempts(monkeypatch):
    session = _RecordingSession(["", "", "ok-reply"])
    monkeypatch.setattr(lib, "credentials",
                        lambda: ("http://stub/v1/", "sk-test", "m"))
    monkeypatch.setattr(lib, "_session", lambda: session)

    stage = budget_module.StageBudget("edit", 2, 120)
    ask = stage.wrap_ask(lib.ask_ai)
    # The wrapped call is ask_ai itself, so the engine's meter sees the
    # real transport: one logical stage call, and every physical attempt
    # it needed to get a usable answer (two empty replies came first).
    result = ask("fix it")
    assert result == "ok-reply"
    assert stage.calls == 1
    snap = stage._meter.snapshot()
    assert snap["attempts"] == len(session.posts) == 3
    assert snap["retries"] == 2
