"""
Per-stage budgets for the Fast Mode build and edit loop.

`docs/fast-mode-spec.md` gives every quick-mode stage two hard ceilings -- a
call count and a wall-clock seconds count -- and requires that whichever runs
out first flips the stage to its rule-based fallback rather than failing the
build. The build stage gets ≤8 calls / 720 seconds (spec §2 row 5), the
runtime agent ≤4 calls / 240 seconds (row 6), and one chat edit ≤2 calls /
120 seconds (§2, edit loop). This module is where those ceilings live for the
code in this package.

Since Card 0 there is ONE budget contract in this codebase: the
reserve/charge/cancel protocol of `engine.lib.Budget` (audit findings
CORE-PERSIST-005/006). `StageBudget` is now a thin per-stage adapter over a
real `lib.Budget`/`StageMeter` -- same numbers, same telemetry shape, but the
caps are enforced on the shared locked implementation and every physical
HTTP attempt a wrapped `ask` makes is metered by the engine layer. The
public surface here did not change, so `toolchain` and `live_edit` did not
move (the swap this module's original comment promised).

Enforcement is honest by construction: a stage that has run out cannot spend
another call, because its wrapped `ask` refuses before reaching the network.
Raising `lib.AIError` (rather than a local exception) is deliberate -- the
repair pass already treats that error as "no evidence about the file", so a
spent budget retires nothing and blames no file.
"""

from __future__ import annotations


from ..engine import lib

# Sentinel seconds: a stage without a wall-clock ceiling (tests mostly).
NO_LIMIT = float("inf")


class StageBudget:
    """
    One stage's call + seconds ceilings, backed by the engine's Budget.

    The ceilings still live here (the spec's numbers, per stage); the
    accounting and the refusal live in `lib.Budget`/`lib.StageMeter` under
    one lock, so this class and the engine's own quick meters can never
    drift apart again. `telemetry()` returns exactly the shape the spec
    names -- ``{stage, calls, retries, seconds, degraded}`` -- so the build
    result and every edit job can hand it to the UI without a translation
    layer; `attempts` (physical sends, retries included) rides along.
    """

    def __init__(self, stage: str, max_calls: int, max_seconds: float = NO_LIMIT,
                 *, budget: lib.Budget | None = None):
        self.stage = stage
        self.max_calls = int(max_calls)
        self.max_seconds = float(max_seconds)
        seconds = None if self.max_seconds == NO_LIMIT else self.max_seconds
        if budget is None:
            budget = lib.Budget("stage", {stage: (self.max_calls, seconds)}, None)
        self._budget = budget
        self._meter = budget.meter(stage)
        if self._meter.max_calls is None:
            # A shared budget that has no entry for this stage still gets the
            # caller's numbers -- the stage's ceiling is this constructor's
            # contract, not the budget table's.
            self._meter.max_calls = self.max_calls
        if seconds is not None and self._meter.max_seconds is None:
            self._meter.max_seconds = seconds
        self._meter.start()

    # ───────────────────────────── state ─────────────────────────────

    @property
    def calls_left(self) -> int:
        return max(0, self.max_calls - self._meter.calls)

    @property
    def elapsed(self) -> float:
        return self._meter.elapsed_seconds

    @property
    def seconds_left(self) -> float:
        if self.max_seconds == NO_LIMIT:
            return NO_LIMIT
        return max(0.0, self.max_seconds - self.elapsed)

    @property
    def expired(self) -> bool:
        return self.seconds_left <= 0.0

    @property
    def exhausted(self) -> bool:
        """True when either ceiling has been reached."""
        return self.calls_left <= 0 or self.expired

    @property
    def calls(self) -> int:
        """Logical calls reserved through `spend`/`wrap_ask`."""
        return self._meter.calls

    @property
    def retries(self) -> int:
        return self._meter.retries

    @property
    def degraded(self) -> bool:
        return self._meter.degraded

    @property
    def reasons(self) -> list[str]:
        return list(self._meter.degrade_reasons)

    # ─────────────────────────── consuming ───────────────────────────

    def spend(self, calls: int = 1) -> bool:
        """
        Atomically reserve `calls`. False when the ceiling forbids it.

        Delegates to the engine's `reserve_call`: the check and the
        increment share one lock (engine + this stage), so a stage that
        asks and then acts cannot race a second thread past the ceiling,
        and the run's total deadline is honoured on the same path.
        """
        try:
            self._budget.reserve_call(self.stage, calls)
            return True
        except lib.BudgetExceeded:
            return False

    def retry(self, count: int = 1) -> None:
        """Record a retry (a repair round, a second rewrite attempt)."""
        self._meter.count_retry(count)

    def degrade(self, reason: str) -> None:
        """
        Record that a ceiling or a failure flipped this stage to its fallback.

        Quick mode never fails completely -- it degrades, and the degradations
        list is the honest account the UI shows.
        """
        text = str(reason or "").strip()
        self._meter.degrade(text or "unspecified fallback")

    # ──────────────────────────── the ask ────────────────────────────

    def wrap_ask(self, ask):
        """
        An `ask_ai`-shaped callable that refuses once this stage is spent.

        Every refusal raises `lib.AIError`, which the repair pass and the edit
        loop already handle as "the call could not be made" -- no file gets
        retired, no project gets blamed. Time is checked against the deadline
        before the call, the call is charged through the engine's reserve
        contract when it is made, and the reservation stays on the thread
        while ask_ai runs -- so transport retries are metered and the HTTP
        timeout shrinks to the seconds this stage actually has left.
        """
        budget = self

        def wrapped(prompt, system="", max_tokens=0, **kwargs):
            if budget.expired:
                budget.degrade(f"{budget.stage}: time ceiling "
                               f"({budget.max_seconds:.0f}s) reached before "
                               "the call")
                raise lib.AIError(
                    f"the {budget.stage} stage's {budget.max_seconds:.0f}s "
                    "ceiling is spent; no further calls")
            if not budget.spend(1):
                budget.degrade(f"{budget.stage}: call ceiling "
                               f"({budget.max_calls}) reached before the call")
                raise lib.AIError(
                    f"the {budget.stage} stage's {budget.max_calls}-call "
                    "ceiling is spent; no further calls")
            reservation = budget._budget.meter(budget.stage)
            lib.set_call_reservation(
                lib.CallReservation(budget._budget, reservation))
            try:
                return ask(prompt, system=system, max_tokens=max_tokens,
                           **kwargs)
            finally:
                lib.clear_call_reservation()

        return wrapped

    # ─────────────────────────── reporting ───────────────────────────

    def telemetry(self) -> dict:
        """`{stage, calls, retries, seconds, degraded}` -- the spec's shape."""
        snap = self._meter.snapshot()
        return {
            "stage": self.stage,
            "calls": snap["calls"],
            "retries": snap["retries"],
            "attempts": snap["attempts"],
            "seconds": round(self.elapsed, 1),
            "degraded": snap["degraded"],
            "degradations": list(snap["degrade_reasons"]),
        }


# The FA seam, closed. The ceilings' NUMBERS still live here per stage (the
# spec's, and the owner's decision); the ACCOUNTING and the refusal live in
# `engine.lib.Budget` under one contract (Card 0): reserve atomically before
# the send, charge every physical attempt, refund what never started. If a
# future contract change is needed, it is negotiated on an issue -- never a
# silent rewrite of either file.
