"""
WEBCLI-04 — the failure catalog, not the failure itself.

A failed job's raw ``str(exc)`` travelled to the browser through three
channels at once: the poll JSON's ``error`` field, the poll's log tail
(which for a failed job is the traceback dump), and the chat history via
the sweep. Any secret a library quoted in its exception -- a config path,
an API key -- was therefore one failed build away from the screen of every
authenticated session, and stayed there in the history.

The contract pinned here:

* the poll payload carries the safe catalog translation plus a correlation
  id -- never raw exception text, never traceback frames, and no ``log``
  field at all (nothing in the page ever read it);
* the full traceback reaches the protected server log, keyed by the job
  id: the screen shows the handle, the log explains it;
* the history sweep records the same safe sentence, so nothing raw
  persists in the transcript.
"""
import json
import logging
import re
import time

import pytest

from lazarus.core.config import Config

_CSRF_INPUT = re.compile(r'name="csrf_token" value="([^"]+)"')

SECRET = "SENSITIVE /home/audit/.lazarus/config.json key=sk-demo"
MARKERS = ("SENSITIVE", "sk-demo", "config.json", "RuntimeError", "TRACEBACK")


@pytest.fixture
def app_ctx(tmp_path, monkeypatch):
    """The web harness, self-contained: temp home, completed setup, app."""
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    cfg = Config()
    cfg.complete_setup("ali", "testpass123")
    from lazarus.web.app import create_app
    app = create_app()
    app.config.update(TESTING=True)
    return app, cfg


@pytest.fixture
def auth_client(app_ctx):
    """A logged-in browser: session cookie plus the minted CSRF token."""
    app, _ = app_ctx
    c = app.test_client()
    page = c.get("/admin/login").get_data(as_text=True)
    found = _CSRF_INPUT.search(page)
    assert found, "login page rendered without a csrf_token field"
    r = c.post("/admin/login", data={
        "username": "ali", "password": "testpass123",
        "csrf_token": found.group(1)})
    assert r.status_code == 302, f"login failed: {r.status_code}"
    page = c.get("/admin").get_data(as_text=True)
    c.csrf_token = _CSRF_INPUT.search(page).group(1)
    return c


def _run_failing_job(message):
    """Run a job that dies with `message` and hand the finished job back."""
    from lazarus.modules import jobs

    def work(job):
        job.plan(3)
        job.at(1, "working")
        raise RuntimeError(message)

    job = jobs.registry.start("blueprint", work, label="blueprint")
    for _ in range(300):
        if jobs.registry.get(job.id).state != jobs.RUNNING:
            break
        time.sleep(0.02)
    assert jobs.registry.get(job.id).state == jobs.FAILED, "job never failed"
    return job


def test_poll_ships_the_catalog_not_the_failure(auth_client):
    """Nothing raw crosses the poll boundary; the correlation id does."""
    job = _run_failing_job(SECRET)
    data = auth_client.get(f"/api/build/{job.id}").get_json()
    raw = json.dumps(data, ensure_ascii=False)
    for marker in MARKERS:
        assert marker not in raw, f"raw marker {marker!r} leaked in the poll body"
    assert "log" not in data, "the job log (traceback included) must not ship"
    assert data["status"] == "error"
    assert "خطای غیرمنتظره" in data["error"], "the catalog must speak here"
    assert job.id in data["response"], "the correlation id reaches the screen"


def test_traceback_lands_in_the_protected_log(auth_client, caplog):
    """Diagnosability is preserved: frames + job id in the server log."""
    with caplog.at_level(logging.ERROR, logger="lazarus.modules.jobs"):
        job = _run_failing_job(SECRET)
    hits = [r for r in caplog.records
            if r.name == "lazarus.modules.jobs" and job.id in r.getMessage()]
    assert hits, "the job id must key the protected log entry"
    exc_text = "\n".join(r.exc_text or "" for r in hits)
    assert "Traceback" in exc_text, "the frames must reach the protected log"
    assert "SENSITIVE" in exc_text, "full detail lives in the log, keyed by id"


def test_history_sweep_records_the_safe_sentence(auth_client):
    """An un-polled failure reaches the transcript sanitised."""
    job = _run_failing_job(SECRET)
    # Nobody polled: the sweep on the next history read collects it.
    history = auth_client.get("/api/chat-history").get_json()["history"]
    line = next((m["content"] for m in history if job.id in m["content"]), None)
    assert line is not None, "the sweep must record the failed job"
    for marker in MARKERS:
        assert marker not in line, f"raw marker {marker!r} persisted in history"
    assert "خطای غیرمنتظره" in line
