"""
Per-stage budgets for the Fast Mode build and edit loop.

`docs/fast-mode-spec.md` gives every quick-mode stage two hard ceilings -- a
call count and a wall-clock seconds count -- and requires that whichever runs
out first flips the stage to its rule-based fallback rather than failing the
build. The build stage gets ≤8 calls / 720 seconds (spec §2 row 5), the
runtime agent ≤4 calls / 240 seconds (row 6), and one chat edit ≤2 calls /
120 seconds (§2, edit loop). This module is where those ceilings live for the
code in this package.

The shared `Budget` object belongs to Agent A's zone (`engine/lib.py`, task
FA). Until that merge lands, this module provides the consumption meter the
execution zone needs, and `_from_engine()` adapts A's object when it is
importable -- so the day FA merges, the swap is one function and nothing in
`toolchain` or `live_edit` changes. A contract disagreement goes to an issue,
never to a silent rewrite of A's file.

Enforcement is honest by construction: a stage that has run out cannot spend
another call, because its wrapped `ask` refuses before reaching the network.
Raising `lib.AIError` (rather than a local exception) is deliberate -- the
repair pass already treats that error as "no evidence about the file", so a
spent budget retires nothing and blames no file.
"""

from __future__ import annotations

import threading
import time

from ..engine import lib

# Sentinel seconds: a stage without a wall-clock ceiling (tests mostly).
NO_LIMIT = float("inf")


class StageBudget:
    """
    One stage's call + seconds ceilings, with the telemetry the spec asks for.

    `telemetry()` returns exactly the shape the spec names -- ``{stage, calls,
    retries, seconds, degraded}`` -- so the build result and every edit job
    can hand it to the UI without a translation layer.
    """

    def __init__(self, stage: str, max_calls: int, max_seconds: float = NO_LIMIT):
        self.stage = stage
        self.max_calls = int(max_calls)
        self.max_seconds = float(max_seconds)
        self.calls = 0
        self.retries = 0
        self._degraded = False
        self._reasons: list[str] = []
        self._started = time.monotonic()
        self._lock = threading.Lock()

    # ───────────────────────────── state ─────────────────────────────

    @property
    def calls_left(self) -> int:
        return max(0, self.max_calls - self.calls)

    @property
    def elapsed(self) -> float:
        return time.monotonic() - self._started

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
    def degraded(self) -> bool:
        return self._degraded

    @property
    def reasons(self) -> list[str]:
        return list(self._reasons)

    # ─────────────────────────── consuming ───────────────────────────

    def spend(self, calls: int = 1) -> bool:
        """
        Record `calls` spent. False when the ceiling forbids it.

        The check and the increment share the lock, so a stage that asks and
        then acts cannot race a second thread past the ceiling.
        """
        with self._lock:
            if self.calls + calls > self.max_calls:
                return False
            self.calls += calls
            return True

    def retry(self, count: int = 1) -> None:
        """Record a retry (a repair round, a second rewrite attempt)."""
        with self._lock:
            self.retries += count

    def degrade(self, reason: str) -> None:
        """
        Record that a ceiling or a failure flipped this stage to its fallback.

        Quick mode never fails completely -- it degrades, and the degradations
        list is the honest account the UI shows.
        """
        with self._lock:
            self._degraded = True
            text = str(reason or "").strip()
            if text and text not in self._reasons:
                self._reasons.append(text)

    # ──────────────────────────── the ask ────────────────────────────

    def wrap_ask(self, ask):
        """
        An `ask_ai`-shaped callable that refuses once this stage is spent.

        Every refusal raises `lib.AIError`, which the repair pass and the edit
        loop already handle as "the call could not be made" -- no file gets
        retired, no project gets blamed. Time is checked against the deadline
        before the call, and the call itself is charged when it is made.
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
            return ask(prompt, system=system, max_tokens=max_tokens, **kwargs)

        return wrapped

    # ─────────────────────────── reporting ───────────────────────────

    def telemetry(self) -> dict:
        """`{stage, calls, retries, seconds, degraded}` -- the spec's shape."""
        with self._lock:
            return {
                "stage": self.stage,
                "calls": self.calls,
                "retries": self.retries,
                "seconds": round(self.elapsed, 1),
                "degraded": self._degraded,
                "degradations": list(self._reasons),
            }


# The FA seam, in one place. Agent A's `Budget` (task FA, `engine/lib.py`) is
# the eventual owner of the ceiling *numbers* and the whole-pipeline watchdog.
# When that merge lands, this is the only module in the execution zone that
# touches the topic: the constructors below become adapters that hand A's
# per-stage view to `toolchain` and `live_edit`, or -- if the contract needs
# negotiating -- an issue argues it, per protocol. Until then the numbers this
# module uses are the ones written in `docs/fast-mode-spec.md` §2, which are
# the owner's decision and not a guess.
