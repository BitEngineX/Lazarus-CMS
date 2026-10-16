"""
MRT-10 -- after the runtime agent repairs the site, the site must actually
run the repaired code, and the agent's verdict must move the build.

The audit's repro had two halves:

* the agent's restart was a no-op -- `install_site(url)` is called without a
  process, so `_site_process is None` made `_restart_site()` return before
  touching anything, and even the terminate-only path never STARTED anything
  (the comment said "restarted by the caller or toolchain"; the caller only
  re-probed). The site kept serving pre-repair code;
* `agent["ok"]` landed only in the repairs dict, outside `all(step.ok)` --
  an agent that probed for eight rounds and never got a clean pass left the
  build green and the session LIVE.

The fix: the agent restarts through the OFFICIAL per-project lifecycle
(`runtime.stop` + `runtime.start`, the pidfile-token contract), re-registers
the URL from status, decides its verdict with one final free probe, and the
build records the verdict as a step (a crash stays non-gating -- MRT-01).
"""
import http.server
import threading
import time
from pathlib import Path

import pytest

from lazarus.modules import projects, runtime, toolchain


# ───────────────────────── the restart itself ──────────────────────────────


class _AgentProject:
    """The duck type runtime_agent.run expects: .src and .program_path."""

    def __init__(self, root: Path):
        self.src = root / "src"
        self.src.mkdir(parents=True, exist_ok=True)
        (self.src / "backend").mkdir(exist_ok=True)
        (self.src / "backend" / "app.py").write_text(
            "RAISE_MARK = True\n", encoding="utf-8")
        self.program_path = root / "program.json"


def test_the_agent_restarts_through_the_official_lifecycle(tmp_path,
                                                           monkeypatch):
    """stop+start of the project's own server, then the URL re-registered."""
    from lazarus.modules import runtime_agent

    project = _AgentProject(tmp_path)
    calls = []
    monkeypatch.setattr(runtime, "stop", lambda src: calls.append("stop"))
    monkeypatch.setattr(runtime, "start",
                        lambda src, **kw: calls.append("start")
                        or toolchain.Step("serve", True, "http://x:5/"))
    monkeypatch.setattr(runtime, "status",
                        lambda src: {"running": True, "pid": 1, "port": 5,
                                     "url": "http://127.0.0.1:5/"})

    runtime_agent._restart_site(project.src)

    assert "stop" in calls and "start" in calls, \
        f"the official lifecycle was not used: {calls}"
    assert runtime_agent._site_url == "http://127.0.0.1:5", \
        "the restarted URL was not re-registered"


def test_the_verdict_after_the_last_round_is_a_real_probe(tmp_path,
                                                          monkeypatch):
    """
    Rounds exhausted with repairs recorded: the loop ends right after a
    restart, before anyone re-probed. One final free probe decides --
    a site that still answers 500 is NOT ok, however many files were fixed.
    """
    from lazarus.modules import runtime_agent

    project = _AgentProject(tmp_path)
    runtime_agent.install_site("http://127.0.0.1:1/")
    monkeypatch.setattr(runtime_agent, "_collect_endpoints", lambda: ["/"])
    monkeypatch.setattr(runtime_agent, "_get", lambda path, timeout=10: (500, "boom"))
    # a repair that "succeeds" every round
    monkeypatch.setattr(runtime_agent, "_find_file_in_traceback",
                        lambda src, tb: "backend/app.py")
    monkeypatch.setattr(runtime_agent, "_repair_file",
                        lambda src, rel, err, ask=None: True)
    monkeypatch.setattr(runtime_agent, "_restart_site", lambda src=None: None)

    try:
        agent = runtime_agent.run(project, lambda *a, **k: "", max_rounds=1)
    finally:
        runtime_agent.install_site("")

    assert agent["ok"] is False, (
        "a site still answering 500 after the last repair was reported ok "
        f"-- {agent}")
    assert agent["fixed"], "the repair did happen and must stay on the record"


# ───────────── the real thing: build, serve, repair, restart ───────────────


class _InstallConfig:
    def __init__(self, base: Path):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": "", "model": "m"}}


def _marker_backend(src: Path) -> None:
    """
    A backend whose /api/posts returns 500 until the marker file says fixed.
    The response carries the marker content, so the test can tell whether
    the running server is executing the repaired code or stale code.
    """
    app = src / "backend" / "app.py"
    app.parent.mkdir(parents=True, exist_ok=True)
    app.write_text(
        "from flask import Flask\n"
        "from pathlib import Path\n"
        "\n"
        "def create_app():\n"
        "    app = Flask(__name__)\n"
        "\n"
        "    @app.route('/api/posts')\n"
        "    def posts():\n"
        "        marker = Path(__file__).resolve().parent.parent / 'marker.txt'\n"
        "        state = marker.read_text(encoding='utf-8').strip() \\\n"
        "            if marker.exists() else 'broken'\n"
        "        if state != 'fixed':\n"
        "            raise RuntimeError('marker says ' + state)\n"
        "        return {'state': state}\n"
        "\n"
        "    return app\n",
        encoding="utf-8")


def _install_harness(tmp_path, monkeypatch):
    """The MRT-01 harness: real Flask server, the repair gates staged green."""
    pytest.importorskip("flask")
    from lazarus.modules import jobs, session as session_module

    project = projects.Project(tmp_path / "projects" / "demo",
                               name="demo").create()
    _marker_backend(project.src)
    dist = project.src / "frontend" / "dist"
    dist.mkdir(parents=True)
    (dist / "index.html").write_text("<h1>demo</h1>", encoding="utf-8")
    projects.write_json(project.program_path, {})

    monkeypatch.setattr(
        "lazarus.modules.runtime.run_tests",
        lambda src, job=None, **kw: toolchain.Step("tests", True,
                                                   "pytest: 3 passed"))
    monkeypatch.setattr(toolchain, "install_backend",
                        lambda src, job=None: toolchain.Step("pip", True))
    monkeypatch.setattr(toolchain, "install_frontend",
                        lambda src, job=None: toolchain.Step("npm install",
                                                             True))
    monkeypatch.setattr(toolchain, "build_frontend",
                        lambda src, job=None: toolchain.Step("npm run build",
                                                             True))

    def _fake_repair_file(project_src, relative, error_text, ask=None):
        # the "model's fix": flip the marker; the server must be restarted
        # before this change is visible
        marker = project_src / "marker.txt"
        marker.write_text("fixed", encoding="utf-8")
        return True

    from lazarus.modules import runtime_agent
    monkeypatch.setattr(runtime_agent, "_repair_file", _fake_repair_file)
    monkeypatch.setattr(runtime_agent, "_find_file_in_traceback",
                        lambda src, tb: "backend/app.py")

    return project, session_module


def _run_install(project, session_module, tmp_path):
    from lazarus.modules import jobs
    config = _InstallConfig(tmp_path)
    registry = jobs.Registry()
    sess = session_module.Session(config, project, registry=registry)
    sess.data["state"] = session_module.BUILT
    sess.save()
    out = sess._start_install()
    job = registry.get(out.get("job") or "")
    deadline = time.time() + 90
    while job.state == jobs.RUNNING and time.time() < deadline:
        time.sleep(0.1)
    return sess, job, config, registry


def test_after_a_real_repair_the_site_serves_the_new_code(tmp_path,
                                                          monkeypatch):
    """The restarted server executes the repaired code -- 200, marker fixed."""
    from lazarus.modules import jobs
    project, session_module = _install_harness(tmp_path, monkeypatch)
    try:
        sess, job, config, registry = _run_install(project, session_module,
                                                   tmp_path)
        assert job.state == jobs.DONE, job.error
        state = runtime.status(project.src)
        assert state["running"], "the site must still be up after the agent"
        import urllib.request
        with urllib.request.urlopen(state["url"].rstrip("/") + "/api/posts",
                                    timeout=10) as resp:
            body = resp.read().decode("utf-8", errors="replace")
        assert resp.status == 200, \
            f"the site still answers the pre-repair failure: {resp.status}"
        assert "fixed" in body, f"stale code served: {body!r}"
    finally:
        runtime.stop(project.src)


def test_a_failing_agent_verdict_moves_the_build_status(tmp_path,
                                                        monkeypatch):
    """Eight rounds of still-broken site: the build is NOT a success."""
    from lazarus.modules import jobs
    project, session_module = _install_harness(tmp_path, monkeypatch)
    # the repair "happens" but the marker says the bug persists: the site
    # keeps answering 500, round after round
    from lazarus.modules import runtime_agent
    monkeypatch.setattr(runtime_agent, "_repair_file",
                        lambda src, rel, err, ask=None: False)
    try:
        sess, job, config, registry = _run_install(project, session_module,
                                                   tmp_path)
        assert job.state == jobs.DONE, job.error
        settled = session_module.Session(config, project,
                                         registry=registry)
        assert settled.state != session_module.LIVE, (
            "the agent reported a still-broken site and the build stayed "
            f"green: {settled.data.get('state')}")
        program = projects.read_json(project.program_path, {}) or {}
        verdict = (program.get("repairs") or {}).get("runtime_agent") or {}
        assert verdict.get("ok") is False, verdict
    finally:
        runtime.stop(project.src)
