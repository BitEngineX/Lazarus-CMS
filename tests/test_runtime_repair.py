"""
The runtime and repair layers, exercised without a network.

Three claims are checked here, and each one is a bug the last real build
shipped:

  * a tree whose backend does not import must be reported as broken, not
    published as a website;
  * a failure that names a file must produce a rewrite of *that* file, driven
    by the traceback rather than by an assertion list;
  * the launcher must serve the API and the built frontend from one origin, so
    the built site behaves the way the dev server did.

`ask` is a stub throughout. Nothing here spends a call.
"""

from __future__ import annotations

import http.server
import json
import re
import subprocess
import sys
import textwrap
import threading
import time
from pathlib import Path

import pytest

from lazarus.engine.editor import Editor
from lazarus.modules import repair as repair_module
from lazarus.modules import runtime, toolchain


class FakeJob:
    """Enough of a Job for the modules under test to log into."""

    def __init__(self):
        self.lines: list[str] = []
        self.steps: list[str] = []
        self.stopping = False

    def log(self, line: str) -> None:
        self.lines.append(line)

    def step(self, line: str) -> None:
        self.steps.append(line)

    def plan(self, total: int) -> None:
        pass


class FakeProject:
    def __init__(self, root: Path):
        self.root = root
        self.src = root / "src"
        self.src.mkdir(parents=True, exist_ok=True)
        engine = root / "engine"
        engine.mkdir(parents=True, exist_ok=True)
        self.program_path = engine / "program.json"


def _write(src: Path, relative: str, text: str) -> Path:
    path = src / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text), encoding="utf-8")
    return path


def _minimal_backend(src: Path, *, broken: bool = False) -> None:
    """
    The smallest tree that stands in for a generated backend.

    When `broken`, `routes/admin.py` is the exact shape the last build shipped:
    a decorator using a blueprint that is never constructed. It parses, and it
    raises on import.
    """
    _write(src, "backend/__init__.py", "")
    _write(src, "backend/app.py", """
        from flask import Flask

        from .routes import register_blueprints


        def create_app():
            app = Flask(__name__)
            register_blueprints(app)
            return app
    """)
    _write(src, "backend/routes/__init__.py", """
        from .admin import admin_bp


        def register_blueprints(app):
            app.register_blueprint(admin_bp)
    """)
    if broken:
        _write(src, "backend/routes/admin.py", """
            @admin_bp.route("/api/posts")
            def posts():
                return {"posts": []}
        """)
    else:
        _write(src, "backend/routes/admin.py", """
            from flask import Blueprint

            admin_bp = Blueprint("admin", __name__)


            @admin_bp.route("/api/posts")
            def posts():
                return {"posts": []}
        """)


# ══════════════════════════════════════════════════════════════════════
#  The import smoke test
# ══════════════════════════════════════════════════════════════════════

def test_import_check_passes_on_a_tree_that_imports(tmp_path):
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    pytest.importorskip("flask")

    step = runtime.import_check(project.src)
    assert step.ok, step.detail


def test_import_check_catches_the_undefined_blueprint(tmp_path):
    """The failure that shipped: valid Python, NameError on import."""
    project = FakeProject(tmp_path)
    _minimal_backend(project.src, broken=True)
    pytest.importorskip("flask")

    step = runtime.import_check(project.src)
    assert not step.ok
    assert "admin_bp" in step.detail
    assert "NameError" in step.detail


def test_import_check_reports_a_missing_module_by_name(tmp_path):
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    # The registry imports a name no file on disk has -- the `m_` bug.
    _write(project.src, "backend/routes/__init__.py", """
        from .m_admin import admin_bp


        def register_blueprints(app):
            app.register_blueprint(admin_bp)
    """)
    step = runtime.import_check(project.src)
    assert not step.ok
    assert "m_admin" in step.detail


# ══════════════════════════════════════════════════════════════════════
#  Blame: which file is a failure about
# ══════════════════════════════════════════════════════════════════════

def test_blame_picks_the_deepest_project_frame(tmp_path):
    project = FakeProject(tmp_path)
    _minimal_backend(project.src, broken=True)
    fixer = repair_module.Repair(project, ask=lambda *a, **k: "",
                                 editor=Editor(str(project.src)))

    traceback = (
        f'File "{project.src}/backend/app.py", line 3, in <module>\n'
        f'File "{project.src}/backend/routes/__init__.py", line 1, in <module>\n'
        f'File "{project.src}/backend/routes/admin.py", line 1, in <module>\n'
        "NameError: name 'admin_bp' is not defined\n"
    )
    assert fixer._blame(traceback) == "backend/routes/admin.py"


def test_blame_ignores_site_packages(tmp_path):
    project = FakeProject(tmp_path)
    _minimal_backend(project.src, broken=True)
    fixer = repair_module.Repair(project, ask=lambda *a, **k: "",
                                 editor=Editor(str(project.src)))

    traceback = (
        f'File "{project.src}/backend/routes/admin.py", line 1, in <module>\n'
        'File "/usr/lib/python3/site-packages/flask/app.py", line 99, in run\n'
        "NameError: name 'admin_bp' is not defined\n"
    )
    assert fixer._blame(traceback) == "backend/routes/admin.py"


def test_blame_returns_nothing_for_a_failure_about_no_file(tmp_path):
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    fixer = repair_module.Repair(project, ask=lambda *a, **k: "",
                                 editor=Editor(str(project.src)))
    assert fixer._blame("ERROR: Could not find a version that satisfies "
                        "the requirement flask==999") == ""


def test_blame_never_targets_the_launcher(tmp_path):
    """serve.py is written by Lazarus; a traceback must not get it rewritten."""
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    runtime.write_launcher(project.src)
    fixer = repair_module.Repair(project, ask=lambda *a, **k: "",
                                 editor=Editor(str(project.src)))

    traceback = f'File "{project.src}/serve.py", line 5, in <module>\nBoom\n'
    assert fixer._blame(traceback) == ""


# ══════════════════════════════════════════════════════════════════════
#  The repair loop
# ══════════════════════════════════════════════════════════════════════

def test_repair_fixes_the_undefined_blueprint_and_the_check_then_passes(tmp_path):
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _minimal_backend(project.src, broken=True)

    fixed_file = textwrap.dedent("""
        from flask import Blueprint

        admin_bp = Blueprint("admin", __name__)


        @admin_bp.route("/api/posts")
        def posts():
            return {"posts": []}
    """).strip() + "\n"

    calls: list[str] = []

    def ask(prompt, system=None, max_tokens=None):
        calls.append(prompt)
        return fixed_file

    job = FakeJob()
    fixer = repair_module.Repair(project, ask=ask, job=job,
                                 editor=Editor(str(project.src)))
    outcome = fixer.run(lambda: runtime.import_check(project.src))

    assert outcome["ok"], outcome["reason"]
    assert outcome["fixed"] == ["backend/routes/admin.py"]
    assert outcome["rounds"] == 1
    # The prompt carried the real error, not an assertion list.
    assert "NameError" in calls[0]
    # And it told the model what is actually next to the file.
    assert "Files that actually exist" in calls[0]


def test_repair_gives_up_rather_than_looping(tmp_path):
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _minimal_backend(project.src, broken=True)

    # A model that keeps returning the same broken file.
    def ask(prompt, system=None, max_tokens=None):
        return '@admin_bp.route("/api/posts")\ndef posts():\n    return {}\n'

    fixer = repair_module.Repair(project, ask=ask,
                                 editor=Editor(str(project.src)))
    outcome = fixer.run(lambda: runtime.import_check(project.src),
                        rounds=repair_module.MAX_ROUNDS)

    assert not outcome["ok"]
    assert outcome["rounds"] <= repair_module.MAX_ROUNDS


def test_repair_does_not_write_an_unparseable_reply(tmp_path):
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _minimal_backend(project.src, broken=True)
    before = (project.src / "backend/routes/admin.py").read_text("utf-8")

    fixer = repair_module.Repair(
        project, ask=lambda *a, **k: "def broken(:\n", 
        editor=Editor(str(project.src)))
    outcome = fixer.run(lambda: runtime.import_check(project.src), rounds=1)

    assert not outcome["ok"]
    assert (project.src / "backend/routes/admin.py").read_text("utf-8") == before


# ══════════════════════════════════════════════════════════════════════
#  The launcher
# ══════════════════════════════════════════════════════════════════════

def test_launcher_is_written_and_parses(tmp_path):
    project = FakeProject(tmp_path)
    path = runtime.write_launcher(project.src)
    assert path.is_file()
    compile(path.read_text("utf-8"), str(path), "exec")


def test_launcher_serves_api_and_frontend_from_one_origin(tmp_path):
    """
    The point of the launcher: one process, one origin.

    The built frontend has no dev server and therefore no proxy, so a page that
    fetches /api must reach Flask on the origin it was served from.
    """
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    dist = project.src / "frontend" / "dist"
    dist.mkdir(parents=True)
    (dist / "index.html").write_text("<h1>home</h1>", encoding="utf-8")
    runtime.write_launcher(project.src)

    sys.path.insert(0, str(project.src))
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "generated_serve", project.src / runtime.SERVE_FILE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        app = module._load_app()
        module._mount_frontend(app)
        client = app.test_client()

        assert client.get("/api/posts").status_code == 200
        assert b"home" in client.get("/").data
        # A client-side route is not a file, and must still get the shell.
        assert b"home" in client.get("/posts/hello-world").data
    finally:
        sys.path.remove(str(project.src))
        sys.modules.pop("backend", None)
        sys.modules.pop("backend.app", None)
        sys.modules.pop("backend.routes", None)
        sys.modules.pop("backend.routes.admin", None)


def test_free_port_returns_something_bindable():
    import socket

    port = runtime.free_port()
    assert runtime.FIRST_PORT <= port <= runtime.LAST_PORT
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", port))  # would raise if it were taken


def test_status_is_false_when_nothing_was_started(tmp_path):
    project = FakeProject(tmp_path)
    assert runtime.status(project.src)["running"] is False


def test_status_forgets_a_dead_pid(tmp_path):
    project = FakeProject(tmp_path)
    (project.src / runtime.PIDFILE).write_text(
        json.dumps({"pid": 999_999_999, "port": 5199}), encoding="utf-8")
    assert runtime.status(project.src)["running"] is False
    assert not (project.src / runtime.PIDFILE).exists()


# ══════════════════════════════════════════════════════════════════
#  stop() must verify identity before it signals
# ══════════════════════════════════════════════════════════════════

def _spawn(argv_tail: list[str]) -> subprocess.Popen:
    """A real, slow, killable process with an argv a test controls."""
    return subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(120)"] + argv_tail,
        stdin=subprocess.DEVNULL, start_new_session=True)


def _write_pidfile(src: Path, pid: int, port: int, token: str) -> None:
    (src / runtime.PIDFILE).write_text(json.dumps(
        {"pid": pid, "port": port, "token": token, "started": 0}),
        encoding="utf-8")


def test_stop_refuses_to_signal_a_recycled_pid(tmp_path):
    """
    The C1: the recorded server died, the OS handed its PID to an innocent
    process, and stop() used to SIGTERM that stranger on the strength of the
    number alone. Identity must be proven before any signal now.
    """
    innocent = _spawn([])  # argv carries neither serve.py nor the token
    try:
        project = FakeProject(tmp_path)
        _write_pidfile(project.src, innocent.pid, 5155, "deadbeef")
        assert runtime.stop(project.src) is False
        assert innocent.poll() is None          # the stranger lives
        assert not (project.src / runtime.PIDFILE).exists()  # the lie is gone
    finally:
        innocent.kill()
        innocent.wait()


def test_status_refuses_a_recycled_pid(tmp_path):
    """A recycled PID must not be reported as a live site either."""
    innocent = _spawn([])
    try:
        project = FakeProject(tmp_path)
        _write_pidfile(project.src, innocent.pid, 5155, "deadbeef")
        assert runtime.status(project.src)["running"] is False
        assert not (project.src / runtime.PIDFILE).exists()
    finally:
        innocent.kill()
        innocent.wait()


def test_stop_refuses_a_foreign_lazarus_server(tmp_path):
    """Right argv shape, wrong token: another project's server must survive."""
    foreign = _spawn([runtime.SERVE_FILE, "--port", "5166",
                      "--serve-token", "their-token"])
    try:
        project = FakeProject(tmp_path)
        _write_pidfile(project.src, foreign.pid, 5155, "our-token")
        assert runtime.stop(project.src) is False
        assert foreign.poll() is None
    finally:
        foreign.kill()
        foreign.wait()


def test_stop_kills_the_verified_server(tmp_path):
    """The happy path: argv and token both match, so the signal goes out."""
    ours = _spawn([runtime.SERVE_FILE, "--port", "5155",
                   "--serve-token", "our-token"])
    try:
        project = FakeProject(tmp_path)
        _write_pidfile(project.src, ours.pid, 5155, "our-token")
        assert runtime.stop(project.src) is True
        assert ours.wait(timeout=15) != 0       # terminated, not exited
        assert not (project.src / runtime.PIDFILE).exists()
    finally:
        if ours.poll() is None:
            ours.kill()
            ours.wait()


def test_stop_escalates_to_sigkill_when_sigterm_is_ignored(tmp_path,
                                                            monkeypatch):
    """A server that swallows SIGTERM still gets SIGKILL after the grace.

    TDC-03 hardening of the old probe. Two defects made the old version
    flaky-in-meaning rather than proof:

    1. Startup race: SIGTERM could arrive while the child was still in
       interpreter startup, before ``signal.SIG_IGN`` was installed -- the
       default disposition killed it, the SIGKILL branch never ran, and the
       test still passed. The escalation it claims to prove was unproven.
       Fix: a readiness file written by the child *after* the handler is
       armed; the parent refuses to call ``stop()`` before it exists.
    2. Outcome-not-evidence: ``wait() != 0`` is satisfied by any death.
       Fix: the child now records the SIGTERM it receives (polite stage
       proven, exactly once) and survives it; the only remaining sender is
       ``_terminate_pid``'s second stage, so a final disposition of exactly
       ``-9`` is the signature of SIGKILL.

    Cleanup of the real child is preserved regardless of assertion outcome.
    """
    grace = 0.5
    monkeypatch.setattr(runtime, "_STOP_GRACE", grace)
    ready = tmp_path / "sigterm_handler_armed"
    seen = tmp_path / "sigterm_delivered"
    stubborn = subprocess.Popen(
        [sys.executable, "-c",
         'import signal, sys, time\n'
         'def on_term(signum, frame):\n'
         '    with open(sys.argv[-1], "a", encoding="utf-8") as fh:\n'
         '        fh.write("TERM %.6f\\n" % time.monotonic())\n'
         'signal.signal(signal.SIGTERM, on_term)\n'
         'with open(sys.argv[-2], "w", encoding="utf-8") as fh:\n'
         '    fh.write("armed\\n")\n'
         'deadline = time.monotonic() + 120\n'
         'while time.monotonic() < deadline:\n'
         '    time.sleep(0.1)\n',
         runtime.SERVE_FILE, "--port", "5155", "--serve-token", "tok",
         str(ready), str(seen)],
        stdin=subprocess.DEVNULL, start_new_session=True)
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if ready.exists():
                break
            assert stubborn.poll() is None, \
                "stubborn child died before arming its SIGTERM handler"
            time.sleep(0.02)
        assert ready.exists(), "stubborn child never armed its SIGTERM handler"

        project = FakeProject(tmp_path)
        _write_pidfile(project.src, stubborn.pid, 5155, "tok")
        assert runtime.stop(project.src) is True
        # SIGKILL's exact disposition: nothing else in this test kills.
        assert stubborn.wait(timeout=15) == -9
        # The polite stage ran first, and ran exactly once.
        delivered = seen.read_text("utf-8").strip().splitlines()
        assert len(delivered) == 1 and delivered[0].startswith("TERM ")
        assert not (project.src / runtime.PIDFILE).exists()
    finally:
        if stubborn.poll() is None:
            stubborn.kill()
            stubborn.wait()


def test_free_port_does_not_hand_out_the_same_port_twice():
    """Two callers in one process race for the same bind otherwise (TOCTOU)."""
    first = runtime.free_port()
    second = runtime.free_port()
    assert first != second


# ══════════════════════════════════════════════════════════════════════
#  Boot-failure cleanup: no orphans (audit MRT-02)
# ══════════════════════════════════════════════════════════════════════
#
# The audit probe: a fresh launcher that never answers /__alive inside
# BOOT_TIMEOUT is terminated by nobody -- it is not in `_running` yet and
# has no pidfile, so stop(src) cannot see it. With `start_new_session=True`
# it even outlives the request that spawned it.

def _sleeping_backend(src: Path, seconds: int = 30) -> None:
    """A backend whose create_app() hangs: boot health can never pass."""
    _write(src, "backend/__init__.py", "")
    _write(src, "backend/app.py", f"""
        import time

        from flask import Flask


        def create_app():
            time.sleep({seconds})
            return Flask(__name__)
    """)


class _PopenRecorder:
    """A subprocess-module shim for `runtime` that remembers every spawn."""

    def __init__(self, monkeypatch):
        import types

        self.spawned: list[subprocess.Popen] = []
        real = runtime.subprocess

        class _RecordingPopen(subprocess.Popen):
            def __init__(self, *a, **k):
                super().__init__(*a, **k)
                self.spawned.append(self)

        shim = types.SimpleNamespace(
            Popen=_RecordingPopen, run=real.run, DEVNULL=real.DEVNULL,
            STDOUT=real.STDOUT, TimeoutExpired=real.TimeoutExpired,
            SubprocessError=real.SubprocessError, PIPE=real.PIPE)
        # The recorder must see the spawns the shim makes.
        _RecordingPopen.spawned = self.spawned
        monkeypatch.setattr(runtime, "subprocess", shim)

    def last(self) -> subprocess.Popen | None:
        return self.spawned[-1] if self.spawned else None


def test_boot_health_timeout_leaves_no_orphan(tmp_path, monkeypatch):
    """
    MRT-02, the audit reproduction: BOOT_TIMEOUT shorter than a hung
    create_app(). start() must come back a failed step with the freshly
    spawned launcher already dead -- no child alive after start returns,
    no pidfile lie, no process nobody can stop.
    """
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _sleeping_backend(project.src)
    monkeypatch.setattr(runtime, "BOOT_TIMEOUT", 0.25)
    recorder = _PopenRecorder(monkeypatch)

    step = runtime.start(project.src)

    assert not step.ok
    assert not (project.src / runtime.PIDFILE).exists()
    assert runtime.status(project.src)["running"] is False
    # The booting registration is settled state: cleaned up either way.
    assert runtime._booting == {}, "stale booting registration"
    child = recorder.last()
    assert child is not None, "the launcher was never spawned"
    try:
        assert child.poll() is not None, (
            "the boot-failed process outlived start(): orphaned")
    finally:
        if child.poll() is None:  # only reachable on the old, broken code
            child.kill()
            child.wait()


def test_stop_reaches_a_server_that_is_still_booting(tmp_path, monkeypatch):
    """
    MRT-02, the operator's side: Stop pressed while the launcher is mid-boot
    (no pidfile yet, not in `_running`). The booting process must be
    reachable through its registration and killed, and start() must come
    back a failed step instead of reporting a site that is being torn down.
    """
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _sleeping_backend(project.src)
    monkeypatch.setattr(runtime, "BOOT_TIMEOUT", 10.0)
    recorder = _PopenRecorder(monkeypatch)

    results: list = []

    def boot():
        results.append(runtime.start(project.src))

    thread = threading.Thread(target=boot, daemon=True)
    thread.start()
    try:
        deadline = time.time() + 15
        while recorder.last() is None and time.time() < deadline:
            time.sleep(0.05)
        time.sleep(0.3)  # let it be genuinely mid-boot, health not passing
        assert runtime.stop(project.src) is True, (
            "stop() could not reach a server that is still booting")
        thread.join(timeout=15)
        assert results and not results[0].ok
    finally:
        runtime.stop(project.src)


def test_boot_timeout_terminates_without_relying_on_the_registry(tmp_path,
                                                                 monkeypatch):
    """
    MRT-02 hardening: the timeout path must terminate the local Popen handle
    directly, not look the process up again. Whatever happens to the booting
    registry meanwhile -- a concurrent stop() consuming the entry, a lost
    record -- the child must still not outlive start().
    """
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _sleeping_backend(project.src)
    monkeypatch.setattr(runtime, "BOOT_TIMEOUT", 1.5)
    recorder = _PopenRecorder(monkeypatch)

    results: list = []

    def boot():
        results.append(runtime.start(project.src))

    thread = threading.Thread(target=boot, daemon=True)
    thread.start()
    try:
        deadline = time.time() + 10
        while recorder.last() is None and time.time() < deadline:
            time.sleep(0.02)
        # The registration is gone (any concurrent consumer); the child is
        # still booting. The timeout path must not need the registry.
        runtime._booting.pop(str(project.src), None)
        thread.join(timeout=15)
        assert results and not results[0].ok
        child = recorder.last()
        assert child.poll() is not None, (
            "the timeout path relied on the booting registry and lost the child")
    finally:
        runtime.stop(project.src)
#  The tests gate never lies: "never ran" is not a pass (audit TDC-02)
# ══════════════════════════════════════════════════════════════════════

def _fake_venv(src: Path, exit_code: int = 0) -> Path:
    """A `.venv/bin/python` that answers nothing: exit_code for every call."""
    python = src / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True, exist_ok=True)
    python.write_text(f"#!/bin/sh\nexit {exit_code}\n", encoding="utf-8")
    python.chmod(0o755)
    return python


def test_run_tests_without_a_venv_fails_closed(tmp_path):
    """No venv means the suite never ran. That is a state, not a pass."""
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)

    step = runtime.run_tests(project.src)

    assert step.ok is False
    assert "never ran" in step.detail
    assert runtime.TESTS_SKIPPED in step.detail


def test_run_tests_without_a_generated_suite_fails_closed(tmp_path):
    """A venv without backend/tests proves nothing either."""
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    _fake_venv(project.src)

    step = runtime.run_tests(project.src)

    assert step.ok is False
    assert "never ran" in step.detail


def test_run_tests_with_a_broken_pytest_fails_closed(tmp_path):
    """
    pytest missing from the venv and uninstallable used to be a green
    'skipping the suite'. The suite still never ran: the step must fail.
    """
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    _fake_venv(project.src, exit_code=1)
    (project.src / "backend" / "tests").mkdir()

    step = runtime.run_tests(project.src)

    assert step.ok is False
    assert "never ran" in step.detail


def test_standard_build_does_not_publish_when_the_suite_never_ran(
        tmp_path, monkeypatch):
    """
    The chain's gate: import fine, no venv for the suite -- the build stops
    before publish instead of shipping a site whose endpoints were never
    exercised by anything.
    """
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    output = tmp_path / "output"
    _patch_happy_install(monkeypatch)

    result = toolchain.build(project, output)

    assert not result["ok"]
    assert result["failed"] == "tests"
    assert "never ran" in result["reason"]


def test_unverified_opt_in_ships_with_the_label(tmp_path, monkeypatch):
    """
    The explicit operator bypass: allow_unverified=True keeps the pipeline
    running, and the step says out loud that the suite never ran.
    """
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    output = tmp_path / "output"
    _patch_happy_install(monkeypatch)

    result = toolchain.build(project, output, allow_unverified=True)

    assert result["ok"], result["reason"]
    tests_step = next(s for s in result["steps"] if s["name"] == "tests")
    assert "never ran" in tests_step["detail"]
    assert "unverified" in tests_step["detail"]


# ══════════════════════════════════════════════════════════════════════
#  The sequence
# ══════════════════════════════════════════════════════════════════════

def test_build_refuses_to_publish_a_tree_that_does_not_import(tmp_path,
                                                              monkeypatch):
    """
    The claim that matters most: a broken tree is a failure, not a site.

    Publishing it produced a page that rendered and answered no data, which is
    the outcome this whole layer exists to prevent.
    """
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _minimal_backend(project.src, broken=True)
    output = tmp_path / "output"

    published: list[str] = []
    monkeypatch.setattr(toolchain, "install_backend",
                        lambda src, job=None: toolchain.Step("pip", True))
    monkeypatch.setattr(toolchain, "install_frontend",
                        lambda src, job=None: toolchain.Step("npm install", True))
    monkeypatch.setattr(toolchain, "build_frontend",
                        lambda src, job=None: toolchain.Step("npm run build", True))
    monkeypatch.setattr(toolchain, "publish",
                        lambda src, out, job=None: published.append("yes")
                        or toolchain.Step("publish", True))
    monkeypatch.setattr(runtime, "start",
                        lambda src, job=None, **kw: toolchain.Step("serve", True))

    result = toolchain.build(project, output, repair=False)

    assert not result["ok"]
    assert result["failed"] == "import"
    assert published == []          # nothing was published
    assert result["url"] == ""      # and nothing claims to be live


def test_build_repairs_then_publishes_and_serves(tmp_path, monkeypatch):
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _minimal_backend(project.src, broken=True)
    output = tmp_path / "output"

    fixed_file = textwrap.dedent("""
        from flask import Blueprint

        admin_bp = Blueprint("admin", __name__)


        @admin_bp.route("/api/posts")
        def posts():
            return {"posts": []}
    """).strip() + "\n"

    monkeypatch.setattr(toolchain, "install_backend",
                        lambda src, job=None: toolchain.Step("pip", True))
    monkeypatch.setattr(toolchain, "install_frontend",
                        lambda src, job=None: toolchain.Step("npm install", True))
    monkeypatch.setattr(toolchain, "build_frontend",
                        lambda src, job=None: toolchain.Step("npm run build", True))
    monkeypatch.setattr(toolchain, "publish",
                        lambda src, out, job=None: toolchain.Step("publish", True))
    monkeypatch.setattr(
        runtime, "start",
        lambda src, job=None, **kw: toolchain.Step("serve", True,
                                                  "http://localhost:5123/"))

    # No venv in this tree: the tests gate is deliberately bypassed --
    # this test is about the import-repair mechanics, not the gate.
    result = toolchain.build(project, output,
                             ask=lambda *a, **k: fixed_file,
                             allow_unverified=True)

    assert result["ok"], result["reason"]
    assert result["url"] == "http://localhost:5123/"
    # build() records repair history per failing step ({"import": {...}}),
    # which is what session.py reads; the import repair is the one that
    # blamed and rewrote the decorator file.
    import_outcome = result["repairs"].get("import") or {}
    assert import_outcome.get("ok") is True
    assert import_outcome.get("fixed") == ["backend/routes/admin.py"]


# The corrected contents for the cascade test, keyed by the path the repair
# prompt names. Each file is broken in a way that only surfaces after the file
# before it imports cleanly, so the interpreter reveals them one at a time.
_CASCADE_FIXES = {
    "backend/service.py": textwrap.dedent("""
        DB = []

        POSTS = list(DB)


        def load_posts():
            return list(POSTS)
    """).strip() + "\n",
    "backend/routes/admin.py": textwrap.dedent("""
        from flask import Blueprint

        from ..service import load_posts

        admin_bp = Blueprint("admin", __name__)


        @admin_bp.route("/api/posts")
        def posts():
            return {"posts": load_posts()}
    """).strip() + "\n",
    "backend/routes/reports.py": textwrap.dedent("""
        from flask import Blueprint

        reports_bp = Blueprint("reports", __name__)


        @reports_bp.route("/api/reports")
        def reports():
            return {"reports": []}
    """).strip() + "\n",
    "backend/app.py": textwrap.dedent("""
        from flask import Flask

        from .routes import register_blueprints

        MAX_PAGE_SIZE = 20


        def create_app():
            app = Flask(__name__)
            register_blueprints(app)
            return app
    """).strip() + "\n",
}


def _cascade_backend(src) -> None:
    """Four files, each raising NameError on import, revealed one per pass."""
    _write(src, "backend/__init__.py", "")
    _write(src, "backend/app.py", """
        from flask import Flask

        from .routes import register_blueprints

        DEFAULT_PAGE_SIZE = MAX_PAGE_SIZE


        def create_app():
            app = Flask(__name__)
            register_blueprints(app)
            return app
    """)
    _write(src, "backend/routes/__init__.py", """
        from .admin import admin_bp
        from .reports import reports_bp


        def register_blueprints(app):
            app.register_blueprint(admin_bp)
            app.register_blueprint(reports_bp)
    """)
    _write(src, "backend/routes/admin.py", """
        from ..service import load_posts

        admin_bp = Blueprint("admin", __name__)


        @admin_bp.route("/api/posts")
        def posts():
            return {"posts": load_posts()}
    """)
    _write(src, "backend/routes/reports.py", """
        reports_bp = Blueprint("reports", __name__)


        @reports_bp.route("/api/reports")
        def reports():
            return {"reports": []}
    """)
    _write(src, "backend/service.py", """
        POSTS = list(DB)


        def load_posts():
            return list(POSTS)
    """)


def test_build_repairs_a_cascade_longer_than_one_pass(tmp_path, monkeypatch):
    """
    The failure that killed the last live build, at full scale.

    One Repair.run is three rounds, and a NameError cascade surfaces one file
    per round: fix the blueprint and the next import names the registry. Four
    broken files therefore cannot converge inside a single pass -- the build
    must keep repairing while each pass rewrites something and the call budget
    lasts, instead of reporting a failure the user has to re-click four times.
    """
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _cascade_backend(project.src)
    output = tmp_path / "output"

    calls: list[str] = []

    def cascade_ask(prompt, system="", max_tokens=0, **_):
        found = re.search(r"contents of `([^`]+)`", prompt)
        assert found, f"repair prompt names no file: {prompt[:200]}"
        calls.append(found.group(1))
        return _CASCADE_FIXES[found.group(1)]

    monkeypatch.setattr(toolchain, "install_backend",
                        lambda src, job=None: toolchain.Step("pip", True))
    monkeypatch.setattr(toolchain, "install_frontend",
                        lambda src, job=None: toolchain.Step("npm install", True))
    monkeypatch.setattr(toolchain, "build_frontend",
                        lambda src, job=None: toolchain.Step("npm run build", True))
    monkeypatch.setattr(toolchain, "publish",
                        lambda src, out, job=None: toolchain.Step("publish", True))
    monkeypatch.setattr(
        runtime, "start",
        lambda src, job=None, **kw: toolchain.Step("serve", True,
                                                  "http://localhost:5124/"))

    result = toolchain.build(project, output, ask=cascade_ask,
                             allow_unverified=True)

    assert result["ok"], result["reason"]
    import_outcome = result["repairs"].get("import") or {}
    assert import_outcome.get("ok") is True
    assert sorted(import_outcome.get("fixed") or []) == sorted(_CASCADE_FIXES)
    # One call per file: the first pass spent its three rounds on service,
    # admin and reports; only a second pass could reach app.py.
    assert sorted(calls) == sorted(_CASCADE_FIXES)


def test_repair_survives_an_api_outage(tmp_path):
    """
    An API outage mid-repair is not evidence that a file is unfixable.

    ask_ai already retried with backoff underneath; when it still raises, the
    rewrite must fail gracefully (a logged reason, not a crashed install job)
    and the per-file retirement counter must stay at zero -- the attempts are
    persisted, so an outage that counted as convergence evidence would retire
    the file for every future install.
    """
    from lazarus.engine.lib import AIError

    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _minimal_backend(project.src, broken=True)

    def boom(*a, **k):
        raise AIError("quota exhausted after retries")

    fixer = repair_module.Repair(project, ask=boom, job=FakeJob())
    outcome = fixer.run(
        lambda: runtime.import_check(project.src, job=FakeJob()))

    assert outcome["ok"] is False
    assert outcome["fixed"] == []
    assert fixer.attempts.get("backend/routes/admin.py", 0) == 0

    # A later install, on a recovered API, can still rewrite the file.
    fixed_file = textwrap.dedent("""
        from flask import Blueprint

        admin_bp = Blueprint("admin", __name__)


        @admin_bp.route("/api/posts")
        def posts():
            return {"posts": []}
    """).strip() + "\n"
    recovered = repair_module.Repair(
        project, ask=lambda *a, **k: fixed_file, job=FakeJob())
    again = recovered.run(
        lambda: runtime.import_check(project.src, job=FakeJob()))
    assert again["ok"] is True
    assert again["fixed"] == ["backend/routes/admin.py"]


def test_build_still_stops_at_a_failed_install(tmp_path, monkeypatch):
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    output = tmp_path / "output"

    monkeypatch.setattr(
        toolchain, "install_backend",
        lambda src, job=None: toolchain.Step("pip", False, "no such package"))
    reached: list[str] = []
    monkeypatch.setattr(toolchain, "install_frontend",
                        lambda src, job=None: reached.append("npm")
                        or toolchain.Step("npm install", True))

    result = toolchain.build(project, output, repair=False)

    assert not result["ok"]
    assert result["failed"] == "pip"
    assert reached == []  # nothing downstream ran


# ══════════════════════════════════════════════════════════════════════
#  The todo ledger, which nothing used to read
# ══════════════════════════════════════════════════════════════════════

def _program_with_finding(where: str, *, severity: str = "critical") -> dict:
    return {"todo": [{
        "check": "contract_conformance",
        "section": "backend",
        "status": "open",
        "findings": [{"severity": severity, "where": where,
                      "what": "the endpoint ignores its declared auth level",
                      "fix": "apply the decorator"}],
    }]}


def test_open_findings_are_sorted_worst_first():
    program = {"todo": [
        {"status": "open", "findings": [
            {"severity": "warning", "where": "a", "what": "w"},
            {"severity": "critical", "where": "b", "what": "c"},
        ]},
        {"status": "clear", "findings": [
            {"severity": "critical", "where": "ignored", "what": "closed"}]},
    ]}
    found = repair_module._open_findings(program)
    assert [row[0] for row in found] == ["critical", "warning"]
    assert [row[1] for row in found] == ["b", "a"]


def test_a_finding_is_acted_on_and_marked_addressed(tmp_path):
    """The eight VERIFY calls stop being a no-op."""
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    program = _program_with_finding("backend/routes/admin.py")

    fixed = ('from flask import Blueprint\n\n'
             'admin_bp = Blueprint("admin", __name__)\n\n\n'
             '@admin_bp.route("/api/posts")\n'
             'def posts():\n    return {"posts": []}\n')
    prompts: list[str] = []

    def ask(prompt, system=None, max_tokens=None):
        prompts.append(prompt)
        return fixed

    fixer = repair_module.Repair(project, ask=ask,
                                 editor=Editor(str(project.src)))
    outcome = fixer.from_todo(program)

    assert outcome["fixed"] == ["backend/routes/admin.py"]
    assert program["todo"][0]["status"] == "addressed"
    # The audit's own words reached the model.
    assert "declared auth level" in prompts[0]


def test_a_finding_naming_a_class_is_matched_to_its_file(tmp_path):
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    _write(project.src, "backend/services/post_service.py", """
        class PostService:
            def list(self):
                return []
    """)
    program = _program_with_finding("PostService")

    fixer = repair_module.Repair(
        project, ask=lambda *a, **k: "class PostService:\n    pass\n",
        editor=Editor(str(project.src)))
    outcome = fixer.from_todo(program)

    assert outcome["fixed"] == ["backend/services/post_service.py"]


def test_a_finding_about_nothing_on_disk_is_left_alone(tmp_path):
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    program = _program_with_finding("SomethingThatWasNeverWritten")

    called: list[str] = []
    fixer = repair_module.Repair(
        project, ask=lambda *a, **k: called.append("asked") or "",
        editor=Editor(str(project.src)))
    outcome = fixer.from_todo(program)

    assert outcome["fixed"] == []
    assert outcome["skipped"] == 1
    assert called == [], "a call was spent on a file that does not exist"
    assert program["todo"][0]["status"] == "open", "the finding was lost"


def test_a_todo_pass_is_bounded(tmp_path):
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    for index in range(8):
        _write(project.src, f"backend/utils/helper{index}.py", "VALUE = 1\n")
    program = {"todo": [{
        "check": "c", "section": "backend", "status": "open",
        "findings": [{"severity": "critical", "where": f"helper{i}",
                      "what": "unused"} for i in range(8)],
    }]}

    fixer = repair_module.Repair(project, ask=lambda *a, **k: "VALUE = 2\n",
                                 editor=Editor(str(project.src)))
    outcome = fixer.from_todo(program, limit=3)

    assert len(outcome["fixed"]) == 3
    assert outcome["skipped"] == 5


def test_low_severity_notes_are_not_acted_on(tmp_path):
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    program = _program_with_finding("backend/routes/admin.py", severity="note")

    called: list[str] = []
    fixer = repair_module.Repair(
        project, ask=lambda *a, **k: called.append("asked") or "",
        editor=Editor(str(project.src)))
    outcome = fixer.from_todo(program)

    assert outcome["considered"] == 0
    assert called == []


# ══════════════════════════════════════════════════════════════════════
#  The repair economy (T3.5)
# ══════════════════════════════════════════════════════════════════════

_FIXED_APP = textwrap.dedent("""
    from flask import Flask

    from .routes import register_blueprints

    MAX_PAGE_SIZE = 20


    def create_app():
        app = Flask(__name__)
        register_blueprints(app)
        return app
""").strip() + "\n"


def _patch_happy_install(monkeypatch):
    monkeypatch.setattr(toolchain, "install_backend",
                        lambda src, job=None: toolchain.Step("pip", True))
    monkeypatch.setattr(toolchain, "install_frontend",
                        lambda src, job=None: toolchain.Step("npm install", True))
    monkeypatch.setattr(toolchain, "build_frontend",
                        lambda src, job=None: toolchain.Step("npm run build", True))
    monkeypatch.setattr(toolchain, "publish",
                        lambda src, out, job=None: toolchain.Step("publish", True))
    monkeypatch.setattr(runtime, "start",
                        lambda src, job=None, **kw: toolchain.Step("serve", True,
                                                                  "http://localhost:5123/"))


def test_the_tests_phase_converges_like_the_import_phase(tmp_path, monkeypatch):
    """
    The asymmetry the review measured: the import loop repaired while it made
    progress (a cascade, many files), the tests loop got ONE run and one
    re-check -- three files against fifteen. Both phases now share the same
    progress-driven loop, and this cascade of two broken endpoints repairs
    inside a single install.
    """
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    _write(project.src, "backend/routes/reports.py", """
        from flask import Blueprint

        reports_bp = Blueprint("reports", __name__)


        @reports_bp.route("/api/reports")
        def reports():
            return {"reports": []}
    """)
    output = tmp_path / "output"
    _patch_happy_install(monkeypatch)

    def fake_run_tests(src, job=None, **_):
        admin = (project.src / "backend/routes/admin.py").read_text("utf-8")
        if "# REPAIRED-ADMIN" not in admin:
            return toolchain.Step("tests", False,
                                  f'File "{project.src}/backend/routes/admin.py",'
                                  ' line 1, in <module>\n'
                                  "AssertionError: posts endpoint is broken")
        reports = (project.src / "backend/routes/reports.py").read_text("utf-8")
        if "# REPAIRED-REPORTS" not in reports:
            return toolchain.Step("tests", False,
                                  f'File "{project.src}/backend/routes/reports.py",'
                                  ' line 1, in <module>\n'
                                  "AssertionError: reports endpoint is broken")
        return toolchain.Step("tests", True)

    monkeypatch.setattr(runtime, "run_tests", fake_run_tests)

    def ask(prompt, system=None, max_tokens=None):
        # Dispatch on the error text: every prompt carries the failure
        # verbatim, and file names are NOT unique -- a repair prompt lists
        # neighbouring files as context. The marker rides at the END:
        # extract_code cuts a reply to the code it recognises.
        if "posts endpoint" in prompt:
            return _FIXED_ADMIN + "\n# REPAIRED-ADMIN\n"
        assert "reports endpoint" in prompt
        return _FIXED_REPORTS + "\n# REPAIRED-REPORTS\n"

    result = toolchain.build(project, output, ask=ask)

    assert result["ok"], result["reason"]
    tests_outcome = result["repairs"].get("tests") or {}
    assert tests_outcome.get("ok") is True
    assert tests_outcome.get("fixed") == ["backend/routes/admin.py",
                                          "backend/routes/reports.py"]


_FIXED_ADMIN = textwrap.dedent("""
    from flask import Blueprint

    admin_bp = Blueprint("admin", __name__)


    @admin_bp.route("/api/posts")
    def posts():
        return {"posts": []}
""").strip() + "\n"

_FIXED_REPORTS = textwrap.dedent("""
    from flask import Blueprint

    reports_bp = Blueprint("reports", __name__)


    @reports_bp.route("/api/reports")
    def reports():
        return {"reports": []}
""").strip() + "\n"


def test_install_repairs_stop_at_the_convergence_reserve(tmp_path, monkeypatch):
    """
    pip/npm repairs each carry their own rounds, and one stubborn dependency
    could spend the whole budget before the phase that decides whether the
    site works ever ran. Below the reserve, install-step repairs decline and
    say so; the convergence loops keep their calls.
    """
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    output = tmp_path / "output"

    spent: list[int] = []

    class BankruptRepair(repair_module.Repair):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.calls_left = toolchain.RESERVE_FOR_CONVERGENCE

    monkeypatch.setattr(repair_module, "Repair", BankruptRepair)
    monkeypatch.setattr(toolchain, "install_backend",
                        lambda src, job=None: toolchain.Step("pip", False,
                            f'File "{src}/backend/app.py", line 1, in <module>\nBoom'))
    monkeypatch.setattr(toolchain, "install_frontend",
                        lambda src, job=None: toolchain.Step("npm install", True))
    monkeypatch.setattr(toolchain, "build_frontend",
                        lambda src, job=None: toolchain.Step("npm run build", True))

    def ask(*args, **kwargs):
        spent.append(1)
        return _FIXED_APP

    monkeypatch.setattr(toolchain, "publish",
                        lambda src, out, job=None: toolchain.Step("publish", True))
    monkeypatch.setattr(runtime, "start",
                        lambda src, job=None, **kw: toolchain.Step("serve", True,
                                                                  "http://x/"))

    result = toolchain.build(project, output, ask=ask)

    assert spent == [], "a repair call was spent below the reserve"
    pip_repair = result["repairs"].get("pip") or {}
    assert "reserve" in pip_repair.get("reason", "")
    # With the repair declined the broken step stops the build honestly --
    # the reserve protects the convergence loops' budget, not the outcome.
    assert not result["ok"]
    assert result["failed"] == "pip"


def test_the_check_runs_once_after_repair_not_twice(tmp_path, monkeypatch):
    """
    Repair.run already re-runs the check after its last rewrite; the caller
    used to run it a second time -- a whole extra pip/import pass to learn
    the same thing twice. The outcome now carries the final step.
    """
    pytest.importorskip("flask")
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    output = tmp_path / "output"

    state = {"pip_calls": 0}

    def fake_pip(src, job=None):
        state["pip_calls"] += 1
        if state["pip_calls"] == 1:
            return toolchain.Step("pip", False,
                                  f'File "{src}/backend/app.py", line 1, in <module>\nBoom')
        return toolchain.Step("pip", True)

    _patch_happy_install(monkeypatch)
    monkeypatch.setattr(toolchain, "install_backend", fake_pip)

    result = toolchain.build(project, output,
                             ask=lambda *a, **k: _FIXED_APP,
                             allow_unverified=True)

    assert result["ok"], result["reason"]
    assert state["pip_calls"] == 2, (
        "the check ran again after repair had already re-run it")


def test_a_large_file_is_windowed_around_the_frame_not_decapitated(tmp_path):
    """
    `current[:12000]` showed the model the head of a big file and accepted a
    rewrite without its bottom half -- the repair itself deleted code. The
    window now follows the traceback frame, and a failure that names no line
    in the file is declined rather than rewritten from a truncated view.
    """
    project = FakeProject(tmp_path)
    big = "\n".join(f"x_{index} = {index}" for index in range(1500)) + "\n"
    _write(project.src, "backend/big.py", big)
    fixer = repair_module.Repair(project, ask=lambda *a, **k: "",
                                 editor=Editor(str(project.src)))

    error = (f'File "{project.src}/backend/big.py", line 1400, in <module>\n'
             "NameError: boom")
    view = fixer._visible_code("backend/big.py", big, error)

    assert len(view) <= repair_module._MAX_VISIBLE_CHARS
    assert "x_1399 = 1399" in view, "the window missed the failing line"
    assert "x_0 = 0" not in view, "the head is not what the model needs here"


def test_a_large_file_with_no_anchor_line_is_declined_without_a_call(tmp_path):
    project = FakeProject(tmp_path)
    big = "\n".join(f"x_{index} = {index}" for index in range(1500)) + "\n"
    _write(project.src, "backend/big.py", big)

    spent: list[int] = []
    fixer = repair_module.Repair(
        project, ask=lambda *a, **k: spent.append(1) or "x",
        editor=Editor(str(project.src)))

    assert fixer._rewrite("backend/big.py", "NameError: boom") is False
    assert spent == []


def test_repair_state_survives_a_crashed_write(tmp_path, monkeypatch):
    """
    The state file used to be written with a bare `write_text`: a crash
    mid-write left truncated JSON, the loader silently dropped it, and every
    retirement counter quietly reset. Atomic now; a failed write keeps the
    previous state instead of half of the new one.
    """
    project = FakeProject(tmp_path)
    _minimal_backend(project.src)
    fixer = repair_module.Repair(project, ask=lambda *a, **k: "",
                                 editor=Editor(str(project.src)))

    fixer.attempts["backend/app.py"] = 1
    fixer._save_state()
    before = fixer._state_path.read_text(encoding="utf-8")

    def explode(path, text):
        raise OSError("disk went away mid-write")

    from lazarus.engine import lib as lazarus_lib
    monkeypatch.setattr(lazarus_lib, "atomic_write", explode)
    fixer.attempts["backend/app.py"] = 2
    fixer._save_state()          # must neither raise nor touch the file

    assert fixer._state_path.read_text(encoding="utf-8") == before

    monkeypatch.undo()
    reloaded = repair_module.Repair(project, ask=lambda *a, **k: "",
                                    editor=Editor(str(project.src)))
    assert reloaded.attempts.get("backend/app.py") == 1


# ══════════════════════════════════════════════════════════════════════
#  The Runtime Agent contract (audit MRT-01)
# ══════════════════════════════════════════════════════════════════════
#
# The audit probe: toolchain handed the agent a bare Path, the agent handed
# Repair a Path where a Project was expected, and the install job died on
# 'PosixPath' object has no attribute 'src' -- with the site already running
# and the session stuck at BUILT, never LIVE.

class _HealthySite(http.server.BaseHTTPRequestHandler):
    """Every route answers 200: the site the agent should pass, not repair."""

    def do_GET(self):
        body = b"ok"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class _InstallConfig:
    """Enough config for Session._start_install: an output dir, no API key."""

    def __init__(self, base: Path):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": "", "model": "m"}}


def _healthy_site():
    """A real localhost server the agent can probe over HTTP. Yields the URL."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _HealthySite)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    return server, thread, url


def test_runtime_agent_contract_takes_the_project_object(tmp_path):
    """
    The typed contract: `run()` takes the same Project object toolchain
    already holds. On the old code this raised AttributeError on the
    Project's missing `.parent` -- the exact shape of the MRT-01 crash.
    A healthy site must come back ok with zero repair calls spent.
    """
    from lazarus.modules import runtime_agent

    project = FakeProject(tmp_path)
    server, thread, url = _healthy_site()
    try:
        runtime_agent.install_site(url)
        spent: list = []
        agent = runtime_agent.run(project, lambda *a, **k: spent.append(1) or "")
        assert agent["ok"] is True
        assert agent["errors"] == []
        assert agent["rounds"] == 1
        assert spent == [], "a healthy site must not spend a repair call"
    finally:
        runtime_agent.install_site("")
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_runtime_agent_contract_rejects_a_bare_path_legibly(tmp_path):
    """
    The audit's reproduction, kept as a boundary test: a bare Path -- what
    the standard wiring used to pass -- is refused with a legible TypeError
    at the door, not an obscure AttributeError three frames inside Repair.
    """
    from lazarus.modules import runtime_agent

    with pytest.raises(TypeError, match="project object"):
        runtime_agent.run(tmp_path / "proj" / "src", lambda *a, **k: "")


def test_standard_install_reaches_live_with_the_runtime_agent(tmp_path,
                                                              monkeypatch):
    """
    End to end, start to LIVE: a real generated backend, a real Flask server,
    the runtime agent probing it over HTTP, and the session settling at LIVE.
    On the old code the agent's crash escaped toolchain.build, the job thread
    died with a traceback, and the session stayed at BUILT.
    """
    pytest.importorskip("flask")
    from lazarus.modules import jobs, projects, session as session_module

    project = projects.Project(tmp_path / "projects" / "demo",
                               name="demo").create()
    _minimal_backend(project.src)
    dist = project.src / "frontend" / "dist"
    dist.mkdir(parents=True)
    (dist / "index.html").write_text("<h1>demo</h1>", encoding="utf-8")
    projects.write_json(project.program_path, {})  # no todo findings

    # Integration (MRT-01 x TDC-02): the honest tests gate refuses a suite
    # that never ran, and a fake venv would break the serve step too. This
    # test's subject is the runtime agent recording, so the suite is
    # staged as really-run-and-green at the run_tests seam instead.
    monkeypatch.setattr(
        "lazarus.modules.runtime.run_tests",
        lambda src, job=None, **kw: toolchain.Step("tests", True, "pytest: 3 passed"))

    monkeypatch.setattr(toolchain, "install_backend",
                        lambda src, job=None: toolchain.Step("pip", True))
    monkeypatch.setattr(toolchain, "install_frontend",
                        lambda src, job=None: toolchain.Step("npm install", True))
    monkeypatch.setattr(toolchain, "build_frontend",
                        lambda src, job=None: toolchain.Step("npm run build", True))

    config = _InstallConfig(tmp_path)
    registry = jobs.Registry()
    sess = session_module.Session(config, project, registry=registry)
    sess.data["state"] = session_module.BUILT
    sess.save()

    out = sess._start_install()
    job = registry.get(out.get("job") or "")
    assert job is not None, out
    deadline = time.time() + 60
    while job.state == jobs.RUNNING and time.time() < deadline:
        time.sleep(0.1)

    try:
        assert job.state == jobs.DONE, (
            f"install job {job.state}: {job.error}\n" + "\n".join(job.snapshot()["log"][-8:]))
        assert not job.error, job.error
        # The agent really ran and its outcome is on the record: a healthy
        # site means ok, nothing fixed and no error text persisted.
        program = projects.read_json(project.program_path, {}) or {}
        agent_outcome = (program.get("repairs") or {}).get("runtime_agent")
        assert agent_outcome is not None, "the agent outcome is not on the record"
        assert agent_outcome.get("ok") is True, agent_outcome
        assert agent_outcome.get("fixed") == [] and agent_outcome.get("reason") == "", \
            agent_outcome
        # The whole point: the session is LIVE, not stuck at BUILT.
        settled = session_module.Session(config, project, registry=registry)
        assert settled.state == session_module.LIVE, settled.data["state"]
        assert settled.data.get("site_url"), "LIVE without a site url"
    finally:
        runtime.stop(project.src)


def test_a_crashed_runtime_agent_is_recorded_and_live_still_happens(tmp_path,
                                                                    monkeypatch):
    """
    The other half of MRT-01: whatever the agent does, it must not drag the
    install job down -- the site is serving, so the session must reach LIVE.
    The crash is recorded as a failed verification, not swallowed.
    """
    pytest.importorskip("flask")
    from lazarus.modules import jobs, projects, session as session_module

    project = projects.Project(tmp_path / "projects" / "demo",
                               name="demo").create()
    _minimal_backend(project.src)
    dist = project.src / "frontend" / "dist"
    dist.mkdir(parents=True)
    (dist / "index.html").write_text("<h1>demo</h1>", encoding="utf-8")
    projects.write_json(project.program_path, {})

    # Integration (MRT-01 x TDC-02): same staged-green suite seam as above;
    # this test's subject is the crashed-agent recording contract.
    monkeypatch.setattr(
        "lazarus.modules.runtime.run_tests",
        lambda src, job=None, **kw: toolchain.Step("tests", True, "pytest: 3 passed"))

    monkeypatch.setattr(toolchain, "install_backend",
                        lambda src, job=None: toolchain.Step("pip", True))
    monkeypatch.setattr(toolchain, "install_frontend",
                        lambda src, job=None: toolchain.Step("npm install", True))
    monkeypatch.setattr(toolchain, "build_frontend",
                        lambda src, job=None: toolchain.Step("npm run build", True))

    def explode(*a, **k):
        raise RuntimeError("agent exploded mid-probe")

    monkeypatch.setattr("lazarus.modules.runtime_agent.run", explode)

    config = _InstallConfig(tmp_path)
    registry = jobs.Registry()
    sess = session_module.Session(config, project, registry=registry)
    sess.data["state"] = session_module.BUILT
    sess.save()

    out = sess._start_install()
    job = registry.get(out.get("job") or "")
    deadline = time.time() + 60
    while job.state == jobs.RUNNING and time.time() < deadline:
        time.sleep(0.1)

    try:
        assert job.state == jobs.DONE, (
            f"install job {job.state}: {job.error}")
        program = projects.read_json(project.program_path, {}) or {}
        agent_outcome = (program.get("repairs") or {}).get("runtime_agent") or {}
        assert agent_outcome.get("ok") is False, agent_outcome
        assert "crashed" in agent_outcome.get("reason", ""), agent_outcome
        settled = session_module.Session(config, project, registry=registry)
        assert settled.state == session_module.LIVE, settled.data["state"]
    finally:
        runtime.stop(project.src)
