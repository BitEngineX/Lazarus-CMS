"""
SELF-HEAL: provider failover -- a dead endpoint must not kill a build.

The owner's live test (2026-10-17, their real kenari.id/septorlabs keys) showed
2 of 7 saved model entries alive: the primary they built with answered 503
"all_providers_failed" three builds in a row, and the engine died with it --
every later instruction failed, the tree shipped half-built. The 5 other
entries sat in `config["models"]` where `lib.use_config` never looked: the
engine is wired to exactly one endpoint and the rest are decoration.

The new contract: `use_config` turns the saved `models` list into an ordered
failover chain (deduped, primary excluded). `ask_ai` walks it when the
current endpoint dies -- fewer retries per fallback so the handover is fast --
and a fallback that answers is PROMOTED to primary for the rest of the run,
so one recovered provider heals everything after it. When every candidate is
dead, the error names them all: the user sees which endpoints were tried, not
just the last one's 503.
"""
import pytest

from lazarus.engine import lib


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
        self.text = str(payload)

    def json(self):
        return self._payload


class RoutingSession:
    """Answers per URL prefix, and records what was asked of whom."""

    def __init__(self, script_by_url):
        self.script_by_url = script_by_url
        self.requests = []

    def post(self, url, headers=None, json=None, timeout=None):
        self.requests.append(url)
        for prefix, replies in self.script_by_url.items():
            if url.startswith(prefix):
                assert replies, f"no scripted reply left for {prefix}"
                return replies.pop(0)
        raise AssertionError(f"unexpected endpoint {url}")


def _ok(content="fallback answered"):
    return FakeResponse(
        {"choices": [{"message": {"content": content}, "finish_reason": "stop"}]})


def _dead():
    return FakeResponse(
        {"error": {"code": "all_providers_failed",
                   "message": "upstream unavailable"}}, status_code=503)


@pytest.fixture(autouse=True)
def _endpoint(monkeypatch):
    lib.configure(url="http://primary/v1", key="k1", model="m-primary")
    lib.set_fallbacks([])
    lib.reset_stats()
    monkeypatch.setattr(lib.time, "sleep", lambda *_: None)
    yield
    lib.set_fallbacks([])


def test_use_config_builds_a_deduped_failover_chain_from_saved_models():
    class Cfg:
        data = {
            "api": {"url": "https://kenari.id/v1", "key": "K1",
                    "model": "agnes-2-5-flash:free"},
            "models": [
                # name carries the model id when `model` is empty
                {"name": "mimo-v2-6-flash:free", "url": "https://kenari.id/v1",
                 "key": "K2", "model": ""},
                # exact duplicate of the first: must be dropped
                {"name": "mimo-v2-6-flash:free", "url": "https://kenari.id/v1",
                 "key": "K2", "model": ""},
                # no key: unusable, dropped
                {"name": "ghost", "url": "https://ghost/v1", "key": ""},
                # same endpoint+key+model as the primary: not a fallback
                {"name": "agnes-2-5-flash:free", "url": "https://kenari.id/v1",
                 "key": "K1", "model": ""},
                # a real second provider
                {"name": "minimax-m2-free", "url": "https://septorlabs.com/v1",
                 "key": "K3", "model": ""},
            ],
        }

    lib.use_config(Cfg())

    chain = lib.fallbacks()
    assert [(f["url"], f["key"], f["model"]) for f in chain] == [
        ("https://kenari.id/v1/chat/completions", "K2", "mimo-v2-6-flash:free"),
        ("https://septorlabs.com/v1/chat/completions", "K3", "minimax-m2-free"),
    ], "use_config must distil the saved models list into a clean failover chain"


def test_primary_death_fails_over_and_the_fallback_answers(monkeypatch):
    lib.set_fallbacks([{"url": "http://fallback/v1", "key": "k2",
                        "model": "m-fallback"}])
    session = RoutingSession({
        "http://primary/v1": [_dead(), _dead(), _dead(), _dead(), _dead()],
        "http://fallback/v1": [_ok()],
    })
    monkeypatch.setattr(lib, "_session", lambda: session)

    assert lib.ask_ai("hello") == "fallback answered"
    assert sum(1 for r in session.requests if r.startswith("http://primary"))
    assert any(r.startswith("http://fallback") for r in session.requests)


def test_a_promoted_fallback_serves_the_next_call_without_retrying_the_corpse(
        monkeypatch):
    lib.set_fallbacks([{"url": "http://fallback/v1", "key": "k2",
                        "model": "m-fallback"}])
    session = RoutingSession({
        "http://primary/v1": [_dead(), _dead(), _dead(), _dead(), _dead()],
        "http://fallback/v1": [_ok("first"), _ok("second")],
    })
    monkeypatch.setattr(lib, "_session", lambda: session)

    assert lib.ask_ai("one") == "first"
    primaries_before = sum(1 for r in session.requests
                           if r.startswith("http://primary"))
    assert lib.ask_ai("two") == "second"
    primaries_after = sum(1 for r in session.requests
                          if r.startswith("http://primary"))
    assert primaries_after == primaries_before, (
        "a fallback that answered must be promoted: the next call must not "
        "burn its retries on the endpoint that just died")


def test_every_candidate_dead_names_all_endpoints_in_the_error(monkeypatch):
    lib.set_fallbacks([{"url": "http://fallback/v1", "key": "k2",
                        "model": "m-fallback"}])
    session = RoutingSession({
        "http://primary/v1": [_dead()] * 6,
        "http://fallback/v1": [_dead()] * 4,
    })
    monkeypatch.setattr(lib, "_session", lambda: session)

    with pytest.raises(lib.AIError) as err:
        lib.ask_ai("hello")
    message = str(err.value)
    assert "http://primary/v1" in message
    assert "http://fallback/v1" in message, (
        "the user must see every endpoint that was tried, not just the last")


def test_failover_is_reported_through_the_retry_listener(monkeypatch):
    lib.set_fallbacks([{"url": "http://fallback/v1", "key": "k2",
                        "model": "m-fallback"}])
    session = RoutingSession({
        "http://primary/v1": [_dead()] * 6,
        "http://fallback/v1": [_ok()],
    })
    monkeypatch.setattr(lib, "_session", lambda: session)
    seen = []
    lib.set_retry_listener(
        lambda kind, try_no, total, wait: seen.append(kind))

    lib.ask_ai("hello")
    lib.clear_retry_listener()

    assert "fallback" in seen, (
        "a mid-build handover is a user-visible event and must reach the "
        "job line like every other retry")
