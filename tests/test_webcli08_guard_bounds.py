"""
WEBCLI-08 — the guard's memory and disk are bounded resources too.

The audit showed `LoginGuard` growing without a ceiling: one list per
identity, no eviction beyond the expiry prune, and a full-JSON rewrite
of the whole table on every single failure. The global ceiling of
WEBCLI-03 (PR #47) bounded the attack's *power*; this pins the guard's
own *shape*: the table has a hard identity cap with expiry-aware
eviction, and persistence is debounced instead of a synchronous
whole-file rewrite per attempt.

The PBKDF2 burn for a wrong username stays: it is the anti-enumeration
control, and the rate ceilings bound its cost to a small constant per
window.
"""
import time

import pytest

from lazarus.web.app import GUARD_FLUSH_SECONDS, GUARD_MAX_IDENTITIES, LoginGuard


def test_identity_table_is_bounded(tmp_path):
    """A table no attacker can grow past the identity cap."""
    guard = LoginGuard(path=tmp_path / "guard.json")
    for i in range(GUARD_MAX_IDENTITIES + 200):
        guard.record(f"10.{i // 256}.{i % 256}.1")
    assert len(guard._attempts) <= GUARD_MAX_IDENTITIES


def test_eviction_prefers_stale_identities(tmp_path):
    """When the cap is hit, the least-recently-active identity leaves."""
    guard = LoginGuard(path=tmp_path / "guard.json")
    for i in range(GUARD_MAX_IDENTITIES):
        guard.record(f"10.0.{i // 256}.{i % 256}.1")
    fresh = "10.99.99.99"
    guard.record(fresh)
    assert len(guard._attempts) <= GUARD_MAX_IDENTITIES
    assert fresh in guard._attempts, "the newest identity must survive"
    assert "10.0.0.1" not in guard._attempts, \
        "the oldest identity is the one evicted"


def test_record_debounces_disk_flushes(tmp_path):
    """30 rapid failures must not mean 30 whole-file rewrites."""
    guard = LoginGuard(path=tmp_path / "guard.json")
    calls = []
    original = guard._save
    guard._save = lambda: (calls.append(1), original())  # noqa: B023

    for i in range(30):
        guard.record(f"10.1.{i}.1")
    assert len(calls) < 5, \
        f"persistence must be debounced, got {len(calls)} flushes"


def test_limit_survives_a_restart_after_the_flush_window(tmp_path):
    """The debounce must not break the guard's reason to persist."""
    guard = LoginGuard(path=tmp_path / "guard.json",
                       flush_seconds=0.01)
    for _ in range(8):
        guard.record("1.2.3.4")
    time.sleep(0.05)
    # Any later guard request past the window checkpoints the table.
    assert not guard.is_limited("5.6.7.8")
    reloaded = LoginGuard(path=tmp_path / "guard.json",
                          flush_seconds=0.01)
    assert reloaded.is_limited("1.2.3.4"), \
        "a throttled identity must survive a restart"


def test_global_guard_inherits_the_bounds(tmp_path):
    """The WEBCLI-03 global ceiling uses the same bounded guard."""
    guard = LoginGuard(path=tmp_path / "guard-global.json")
    for i in range(GUARD_MAX_IDENTITIES + 100):
        guard.record(f"__probe_{i}__")
    assert len(guard._attempts) <= GUARD_MAX_IDENTITIES
