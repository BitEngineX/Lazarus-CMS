"""
Retry liveness: what the owner reads while a model call waits.

Reported against 5.13.2: the build sat at "build · 0/26 · 0 INIT_BACKEND
bootstrap.backend.app" for minutes with zero movement -- it was not stuck,
it was waiting out HTTP 429 retries that `ask_ai` made in silence, and when
it finally died the chat received the raw English error with the provider's
JSON dump in it. Three seams are pinned here:

* `ask_ai` announces every retry sleep to a thread-local listener
  (what died, which try comes next, of how many, how long), never
  double-sleeps after a 429 (the limit's own wait IS the backoff), and
  never sleeps after the final attempt (nothing follows to wait for);
* a running job carries the note on its step line without moving the
  counters, and the next step clears it -- the bar reads "waiting",
  not "frozen";
* a rate-limited failure reaches the chat as one honest Persian sentence
  with a clock in it, not as a log dump.
"""
import time
from types import SimpleNamespace

import pytest

from lazarus.engine import lib
from lazarus.engine.lib import AIError
from lazarus.modules import jobs, session as S

from lazarus.web.app import _friendly_error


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


def _limited(headers=None):
    body = ('{"error":{"message":"Rate limit exceeded",'
            '"type":"rate_limit_error"}}')
    return _Response(429, text=body, headers=headers)


class _FakeSession:
    """Pops the next scripted response per call; the last one repeats."""

    def __init__(self, responses):
        self.responses = list(responses)

    def post(self, url, **kwargs):
        return self.responses.pop(0) if len(self.responses) > 1 \
            else self.responses[0]


@pytest.fixture
def listener():
    seen = []
    lib.set_retry_listener(lambda *args: seen.append(args))
    yield seen
    lib.clear_retry_listener()


@pytest.fixture
def sleeps(monkeypatch):
    """Replace lib's time module so retries record instead of waiting."""
    waits = []
    monkeypatch.setattr(lib, "time", SimpleNamespace(
        sleep=waits.append, time=time.time, monotonic=time.monotonic))
    return waits


@pytest.fixture
def endpoint(monkeypatch):
    def install(responses):
        fake = _FakeSession(responses)
        monkeypatch.setattr(lib, "credentials",
                            lambda: ("http://stub/v1/", "key", "model"))
        monkeypatch.setattr(lib, "_session", lambda: fake)
        return fake
    return install


# ═══════════════════════════════════════════════════════════════════════
#  ask_ai speaks
# ═══════════════════════════════════════════════════════════════════════


def test_rate_limit_retries_are_announced(endpoint, listener, sleeps):
    """Two 429s then success: the listener hears both waits, the second one
    carrying the provider's own Retry-After."""
    endpoint([_limited(headers={"Retry-After": "7"}), _limited(), _ok()])

    assert lib.ask_ai("hello") == "ok"
    assert listener == [("rate_limit", 2, 5, 7.0),
                        ("rate_limit", 3, 5, 12.0)]
    # The 429 wait IS the backoff: exactly one sleep per retry, not the
    # generic curve stacked on top of it.
    assert sleeps == [7.0, 12.0]


def test_the_final_attempt_sleeps_for_nothing(endpoint, listener, sleeps):
    """Every attempt 429s: the raise follows the last failure directly --
    a dead minute of sleeping before it helped nobody."""
    endpoint([_limited()])
    with pytest.raises(AIError, match="failed after 5 attempts"):
        lib.ask_ai("hello")
    assert len(sleeps) == 4, "attempt five must not wait for a retry that \
never comes"
    assert all(args[0] == "rate_limit" for args in listener)


def test_other_failures_keep_the_generic_backoff(endpoint, listener, sleeps):
    """A 5xx is not a clock: the generic curve applies, named honestly."""
    endpoint([_Response(500, text="boom"), _ok()])
    assert lib.ask_ai("hello") == "ok"
    assert len(listener) == 1
    kind, try_no, total, _wait = listener[0]
    assert (kind, try_no, total) == ("server", 2, 5)
    assert len(sleeps) == 1


def test_without_a_listener_nothing_changes(endpoint, sleeps, monkeypatch):
    """The CLI and the offline selftest set no listener: ask_ai must behave
    exactly as before -- same raises, no telemetry overhead."""
    endpoint([_limited(), _ok()])
    assert lib.ask_ai("hello") == "ok"
    assert sleeps == [7.0]  # the plain-429 backoff (2^0*5+2), once


# ═══════════════════════════════════════════════════════════════════════
#  the job line carries the note
# ═══════════════════════════════════════════════════════════════════════


def test_retry_note_rides_the_step_line_without_moving_counters():
    job = jobs.Job("build", label="build")
    job.plan(3)
    job.step("0 INIT_BACKEND bootstrap.backend.app")
    job.retry_note("⏳ محدودیت نرخ API — تلاش 2 از 5 · صبر 12 ثانیه")

    snap = job.snapshot()
    assert snap["now"] == ("0 INIT_BACKEND bootstrap.backend.app · "
                           "⏳ محدودیت نرخ API — تلاش 2 از 5 · صبر 12 ثانیه")
    assert snap["done"] == 0 and snap["total"] == 3, \
        "a wait is not progress and must not move the counter"

    job.step("1 INIT_MODELS core.models")
    assert "⏳" not in job.snapshot()["now"], "the next step clears the note"

    job.at(2, "2 VERIFY backend")
    job.retry_note("still waiting")
    assert job.snapshot()["now"] == "2 VERIFY backend · still waiting"
    assert job.snapshot()["done"] == 2


def test_a_registry_job_announces_retries_on_its_line(endpoint, sleeps):
    """The real wiring: work runs on a registry thread, the thread-local
    listener fires there, and the snapshot the poller reads shows the wait."""
    endpoint([_limited(headers={"Retry-After": "9"}), _ok()])
    registry = jobs.Registry()

    def work(job):
        return {"response": lib.ask_ai("hello"), "status": "done"}

    job = registry.start("build", work, label="build")
    for _ in range(500):
        if job.state != jobs.RUNNING:
            break
        time.sleep(0.01)

    assert job.state == jobs.DONE
    now = job.snapshot()["now"]  # no step() was called, so the note stands
    assert "محدودیت نرخ API" in now
    assert "تلاش 2 از 5" in now and "صبر 9" in now


# ═══════════════════════════════════════════════════════════════════════
#  the failure speaks one language
# ═══════════════════════════════════════════════════════════════════════


RAW_429 = ('failed after 5 attempts: HTTP 429: {"error":{"message":'
           '"Rate limit exceeded","type":"rate_limit_error"}}')


def test_friendly_error_names_the_rate_limit():
    message = _friendly_error(RAW_429)
    assert "محدودیت نرخ" in message
    assert "صبر کنید" in message
    assert "{" not in message, "the provider's JSON dump stays in the log"


def test_friendly_error_names_the_rate_limit_exception():
    message = _friendly_error(AIError(RAW_429))
    assert "محدودیت نرخ" in message and "429" in message


def test_friendly_error_translates_unknown_string_failures_safely():
    """WEBCLI-04: a stored job string never passes through raw.

    The raw text can quote paths, URLs or secrets a library chose to print;
    only the curated rate-limit clock survives verbatim, everything else
    becomes the catalog line and the log (keyed by the job id) holds the
    detail.
    """
    assert _friendly_error("an ordinary failure") == \
        "خطای غیرمنتظره‌ای رخ داد؛ جزئیات در لاگ سرور ثبت شد."
    assert "دسترس نیست" in _friendly_error(AIError("connection refused"))


# ═══════════════════════════════════════════════════════════════════════
#  the quick blueprint's degrade ledger, in one language
# ═══════════════════════════════════════════════════════════════════════


def test_quick_reason_patterns_translate():
    """Each ledger pattern the engine writes, and what the owner reads."""
    fa = S._quick_reason_fa
    assert "بودجهٔ 420 ثانیه‌ای تمام شد" in fa(
        "seconds budget of 420s ran out - filled from the templates")
    assert "سهمیهٔ 3 فراخوانی تمام شد" in fa(
        "call budget of 3 ran out - filled from the templates")
    assert "محدودیت نرخ گرفت" in fa(
        "the API is rate limiting - filled from the templates")
    assert "به درخواست شما متوقف شد" in fa(
        "stopped by request - filled from the templates")
    assert "دروازهٔ سریع با 2 خطا" in fa(
        "quick gate failed with 2 error(s) - the design needs the standard "
        "run")
    assert "3 صفحه بیش از سقف بود" in fa(
        "3 page(s) dropped - the quick cap is 8 pages")


def test_the_call_error_inside_a_reason_is_summarized():
    fa = S._quick_reason_fa
    out = fa("no usable map after 2 call(s): " + RAW_429)
    assert "پس از 2 فراخوانی نقشهٔ قابل‌استفاده نیامد" in out
    assert "محدودیت نرخ API (429)" in out
    assert "{" not in out, "the JSON dump never reaches a chat bubble"
    assert "پایان مهلت پاسخ" in fa(
        "no usable map after 1 call(s): request timed out")
    unknown = fa("some future reason the engine invented")
    assert unknown == "some future reason the engine invented", \
        "an unknown reason travels as-is, not mangled"


class FakeConfig:
    def __init__(self, base, key=""):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": key,
                             "model": "m"}}


@pytest.fixture
def config(tmp_path):
    return FakeConfig(tmp_path)


@pytest.fixture
def registry():
    return jobs.Registry()


def test_the_degraded_quick_message_is_one_language(config, registry,
                                                    monkeypatch):
    """
    The owner's chat, verbatim: "چون seconds budget of 420s ran out - filled
    from the templates؛ no usable map after 2 call(s): failed after 5
    attempts: HTTP 429: {...}" -- a Persian sentence with an English log
    line inside it. The reasons join the sentence in Persian now.
    """
    from lazarus.modules import projects, session as S

    def quick_outcome(*a, **k):
        return {"quick": {"calls": 2, "seconds": 421.0, "pages": 4,
                          "entities": 3, "degraded": True,
                          "degraded_reasons": [
                              "seconds budget of 420s ran out - filled "
                              "from the templates",
                              "no usable map after 2 call(s): " + RAW_429,
                          ]},
                "progress": {"completed": ["quick"]}}

    project = projects.get(config, "a blog")
    projects.set_current(config, project)
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    monkeypatch.setattr(S.proposal_engine, "load_proposal", lambda path: {})
    monkeypatch.setattr(S.blueprint_engine, "quick_blueprint", quick_outcome)

    sess = S.Session(config, registry=registry)
    sess.data["state"] = S.PROPOSAL_REVIEW
    sess.save()
    out = sess.handle("بله")
    job = registry.get(out["job"])
    for _ in range(500):
        if job.state != jobs.RUNNING:
            break
        time.sleep(0.01)

    assert job.state == jobs.DONE
    response = job.result["response"]
    assert "بودجهٔ 420 ثانیه‌ای تمام شد" in response
    assert "محدودیت نرخ API (429)" in response
    assert "filled from the templates" not in response
    assert "{" not in response
    assert job.snapshot()["error"] == ""
