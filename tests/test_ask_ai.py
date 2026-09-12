"""
ask_ai's retry contract, exercised without a network.

The whole engine runs on a free reasoning model, which spends its token budget
thinking before it answers, out of the same allowance as the answer. When that
allowance is too small the reply is truncated mid-thought and comes back empty
-- the failure that made the proposal audit report "empty content" on a model
that was in fact working. These tests pin the fix: ask_ai grows the budget and
retries rather than resending the identical call that just failed, reads the
answer from whichever field the gateway used, and still fails closed when the
endpoint is genuinely mute.

No HTTP happens here: lib._session is replaced with a scripted fake, so this is
the one place the request/response contract is checked directly.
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


class FakeSession:
    """Replays a scripted list of responses and records every request body."""

    def __init__(self, script):
        self._script = list(script)
        self.requests = []

    def post(self, url, headers=None, json=None, timeout=None):
        # Snapshot the body: ask_ai reuses one payload dict and rewrites
        # max_tokens in place between attempts, so keeping the reference would
        # show every request at the final value. requests serialises the dict
        # at call time, so a copy here is what actually went on the wire.
        self.requests.append(dict(json))
        assert self._script, "more requests than scripted responses"
        return self._script.pop(0)

    @property
    def budgets(self):
        return [r["max_tokens"] for r in self.requests]


def _reply(content=None, reasoning=None, reasoning_content=None,
           finish_reason="stop"):
    message = {}
    if content is not None:
        message["content"] = content
    if reasoning is not None:
        message["reasoning"] = reasoning
    if reasoning_content is not None:
        message["reasoning_content"] = reasoning_content
    return FakeResponse(
        {"choices": [{"message": message, "finish_reason": finish_reason}]}
    )


@pytest.fixture(autouse=True)
def _endpoint(monkeypatch):
    """A key so ask_ai clears its own guard, and no real sleeps between tries."""
    lib.configure(url="http://stub/v1", key="test-key", model="stub")
    lib.reset_stats()
    monkeypatch.setattr(lib.time, "sleep", lambda *_: None)
    yield


def _script(monkeypatch, *replies):
    session = FakeSession(replies)
    monkeypatch.setattr(lib, "_session", lambda: session)
    return session


def test_empty_from_truncation_grows_the_budget_and_succeeds(monkeypatch):
    """The reported failure: empty + finish_reason 'length' must not just retry."""
    session = _script(
        monkeypatch,
        _reply(content="", finish_reason="length"),
        _reply(content='{"contradictions": []}', finish_reason="stop"),
    )

    out = lib.ask_ai("audit this", max_tokens=2000)

    assert out == '{"contradictions": []}'
    # Second attempt was sent at a bigger ceiling, not the same failing one.
    assert session.budgets == [2000, 4000]


def test_reasoning_field_is_read_when_content_is_empty(monkeypatch):
    _script(monkeypatch, _reply(content="", reasoning="the verdict"))
    assert lib.ask_ai("hi") == "the verdict"


def test_reasoning_content_field_is_read_when_content_is_empty(monkeypatch):
    _script(monkeypatch, _reply(content="", reasoning_content="the verdict"))
    assert lib.ask_ai("hi") == "the verdict"


def test_a_mute_endpoint_fails_closed_after_growing_to_the_ceiling(monkeypatch):
    """A model that answers nothing however much room it gets is still an error."""
    session = _script(
        monkeypatch,
        *[_reply(content="", finish_reason="length") for _ in range(5)],
    )

    with pytest.raises(lib.AIError) as caught:
        lib.ask_ai("hi", max_tokens=2000, retries=4)

    assert "empty content" in str(caught.value)
    # 2000 -> 4000 -> 8000 -> 16000, then held at the ceiling for the last try.
    assert session.budgets == [2000, 4000, 8000, 16000, 16000]
    assert session.budgets[-1] == lib.MAX_OUTPUT_TOKENS


def test_a_normal_answer_never_touches_the_budget(monkeypatch):
    session = _script(monkeypatch, _reply(content="hello"))
    assert lib.ask_ai("hi", max_tokens=4096) == "hello"
    assert session.budgets == [4096]
