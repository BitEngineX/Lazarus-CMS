"""
Provider fallback: one dead endpoint must not kill a build.

Measured with the owner's own keys on 2026-10-18: of the five endpoint/model
pairs configured in the settings page, one answered, two sat behind a
Cloudflare challenge and one had burned its daily quota -- and `ask_ai`
would only ever knock on the first door. A build that hit a dead endpoint
died with AIError half-way through a paid program, exactly like the bundle
the owner received.

Three seams are pinned here:

* `ask_ai` walks the fallback chain when the primary endpoint is out --
  every backup gets its own bounded retry budget, the hand-over is
  announced to the retry listener and counted, and the final error says how
  many endpoints were tried;
* `use_config` builds that chain from the curated `models` list the
  settings page already maintains -- junk rows and the primary itself are
  skipped, URLs are normalised the same way the primary's is;
* with no fallbacks configured, `ask_ai` behaves exactly as before: the
  error a single-endpoint failure raises stays byte-identical.
"""
import time
from types import SimpleNamespace

import pytest

from lazarus.engine import lib
from lazarus.engine.lib import AIError


class _Response:
    def __init__(self, status, text="", payload=None, headers=None):
        self.status_code = status
        self.text = text
        self._payload = payload
        self.headers = headers or {}

    def json(self):
        if self._payload is None:
            raise ValueError("no body")
        return self._payload


def _ok(text="ok"):
    return _Response(200, payload={
        "choices": [{"message": {"content": text}}]})


def _down():
    return _Response(503, text="heavy load")


class _RoutedSession:
    """Answers per host: the primary is down, the backup works."""

    def __init__(self, routes):
        self.routes = routes
        self.calls: list[str] = []

    def post(self, url, **kwargs):
        self.calls.append(url)
        for host, respond in self.routes.items():
            if host in url:
                return respond()
        return _ok("unrouted")


@pytest.fixture
def sleeps(monkeypatch):
    """Replace lib's time module so retries record instead of waiting."""
    waits = []
    monkeypatch.setattr(lib, "time", SimpleNamespace(
        sleep=waits.append, time=time.time, monotonic=time.monotonic))
    return waits


@pytest.fixture
def clean_fallbacks():
    """No test may leak its chain (or its promoted primary) into another.

    The failover walk promotes an endpoint that answered into `_settings`
    -- module-global by design -- so a fixture that only cleared the chain
    would leave the next test's `set_fallbacks` dropping its backup as
    "the primary". Both are reset."""
    lib.clear_fallbacks()
    lib.configure(url="http://stub-primary/v1", key="stub", model="stub")
    yield
    lib.clear_fallbacks()


# ═══════════════════════════════════════════════════════════════════════
#  the hand-over
# ═══════════════════════════════════════════════════════════════════════


def test_a_dead_primary_hands_over_to_the_backup(monkeypatch, sleeps,
                                                 clean_fallbacks):
    seen = []
    lib.set_retry_listener(lambda *args: seen.append(args))
    session = _RoutedSession({"primary": lambda: _down(),
                              "backup": lambda: _ok("from backup")})
    monkeypatch.setattr(lib, "_session", lambda: session)
    monkeypatch.setattr(lib, "credentials",
                        lambda: ("http://primary/v1/", "k", "m"))
    lib.set_fallbacks([{"url": "http://backup/v1/", "key": "k2",
                        "model": "m2"}])

    before = lib.stats_snapshot()["fallbacks"]
    assert lib.ask_ai("hello", retries=1) == "from backup"
    lib.clear_retry_listener()

    assert lib.stats_snapshot()["fallbacks"] - before == 1
    assert seen, "the hand-over must be announced to the listener"
    assert seen[-1][0] == "fallback"
    # every attempt hit the primary first; the answer came from the backup
    assert all("primary" in url for url in session.calls[:-1])
    assert "backup" in session.calls[-1]


def test_all_endpoints_down_reports_the_chain(monkeypatch, sleeps,
                                              clean_fallbacks):
    session = _RoutedSession({"primary": lambda: _down(),
                              "backup": lambda: _down()})
    monkeypatch.setattr(lib, "_session", lambda: session)
    monkeypatch.setattr(lib, "credentials",
                        lambda: ("http://primary/v1/", "k", "m"))
    lib.set_fallbacks([{"url": "http://backup/v1/", "key": "k2",
                        "model": "m2"}])

    with pytest.raises(AIError, match="configured endpoints failed"):
        lib.ask_ai("hello", retries=0)


def test_the_fallback_gets_its_own_bounded_retry_budget(monkeypatch, sleeps,
                                                        clean_fallbacks):
    """A backup inherits a capped budget, not the primary's full curve."""
    session = _RoutedSession({"primary": lambda: _down(),
                              "backup": lambda: _down()})
    monkeypatch.setattr(lib, "_session", lambda: session)
    monkeypatch.setattr(lib, "credentials",
                        lambda: ("http://primary/v1/", "k", "m"))
    lib.set_fallbacks([{"url": "http://backup/v1/", "key": "k2",
                        "model": "m2"}])

    with pytest.raises(AIError):
        lib.ask_ai("hello", retries=4)
    backup_calls = [url for url in session.calls if "backup" in url]
    assert len(backup_calls) <= 3, \
        "a fallback burns at most its own small budget, not five more"


# ═══════════════════════════════════════════════════════════════════════
#  the chain comes from the settings page
# ═══════════════════════════════════════════════════════════════════════


def test_use_config_builds_the_chain_from_the_curated_models(clean_fallbacks):
    class Config:
        data = {"api": {"url": "http://primary/v1", "key": "k",
                        "model": "m"},
                "models": [
                    {"name": "backup-a", "url": "http://backup-a/v1",
                     "key": "ka"},
                    # the primary itself: already first in line
                    {"name": "m", "url": "http://primary/v1", "key": "k"},
                    # junk rows the settings page would never produce
                    {"name": "no-url", "key": "kx"},
                    "junk",
                    {"name": "backup-b", "url": "http://backup-b/v1",
                     "key": "kb"},
                ]}

    lib.use_config(Config())
    assert lib.fallbacks() == (
        {"url": "http://backup-a/v1/chat/completions", "key": "ka",
         "model": "backup-a"},
        {"url": "http://backup-b/v1/chat/completions", "key": "kb",
         "model": "backup-b"},
    )


def test_use_config_with_no_models_list_clears_the_chain(clean_fallbacks):
    class Config:
        data = {"api": {"url": "http://primary/v1", "key": "k",
                        "model": "m"}}

    lib.set_fallbacks([{"url": "http://stale/v1/", "key": "k9",
                        "model": "m9"}])
    lib.use_config(Config())
    assert lib.fallbacks() == (), \
        "a config without a models list must not keep a stale chain alive"


# ═══════════════════════════════════════════════════════════════════════
#  no chain, no change
# ═══════════════════════════════════════════════════════════════════════


def test_without_fallbacks_the_single_endpoint_message_is_unchanged(
        monkeypatch, sleeps, clean_fallbacks):
    session = _RoutedSession({"primary": lambda: _down()})
    monkeypatch.setattr(lib, "_session", lambda: session)
    monkeypatch.setattr(lib, "credentials",
                        lambda: ("http://primary/v1/", "k", "m"))

    with pytest.raises(AIError, match=r"failed after 1 attempts: HTTP 503"):
        lib.ask_ai("hello", retries=0)
