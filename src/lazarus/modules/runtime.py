"""
Running the generated project, not just building it.

`toolchain` closes the gap between a repository and a buildable repository:
packages installed, JSX compiled, `dist/` published. It stops there, and what
it stops short of is the part a user calls a website. Publishing `dist/` gives
a page that renders and then fails every `fetch("/api/...")` it makes, because
nothing ever started Flask. A preview that looks finished and answers no data
is worse than an honest failure.

This module starts it.

The launcher is written by Lazarus, not by the model
----------------------------------------------------
`serve.py` is generated here, deterministically, from a template. It is the
one file in the tree that must be right for the site to come up at all, and a
model call is the wrong tool for a file with no room for interpretation: it
imports `create_app`, mounts `frontend/dist` at `/`, and serves the API under
the same origin so no CORS or proxy question arises in production.

Single origin is the point. `vite.config.js` proxies `/api` to Flask for `npm
run dev`, but a built `dist/` has no dev server and no proxy -- the browser
asks the origin it was served from. Serving both from one Flask process is
what makes the built site behave the way the dev server did.

Lifecycle
---------
One process per project, tracked in a module-level table and on disk, so a
second `install` does not leave two servers fighting over a port and a restart
of Lazarus can still find (and stop) what it started.

Stopping verifies identity before it signals. The pid file records a random
token that is also in the server's own argv, and `stop()` confirms the process
presents both before any signal goes out -- a recycled PID is refused instead
of signalled, and a server that ignores SIGTERM is escalated to SIGKILL.
"""

from __future__ import annotations

import os
import secrets
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from ..engine import sandbox
from ..engine.profiles import LAUNCHER_FILE
from ..engine.sandbox import SandboxPolicy
from . import projects
from .toolchain import BUILD_POLICY, INSTALL_POLICY, Step, run_command, venv_python

# MRT-03 (slice 2): the generated site's server must stay REACHABLE -- the
# parent's smoke check connects to its loopback listener -- so it runs with
# the scrubbed env and rlimits but no network namespace.
SERVE_POLICY = SandboxPolicy(allow_network=True)

# Where the launcher and its pid file live inside the generated tree.
SERVE_FILE = LAUNCHER_FILE
PIDFILE = ".lazarus-serve.json"

# Seconds of SIGTERM before SIGKILL, for a stop that holds only a PID (the
# in-memory `_terminate` keeps its own timeout on `Popen.wait`).
_STOP_GRACE = 8.0

# The generated project's own preferred port, from the profile. Taken as a
# starting point only: Lazarus itself is usually already on 5000.
FIRST_PORT = 5100
LAST_PORT = 5199

# How long to wait for Flask to answer after the process starts. Generous
# because the first request also creates the database and runs seeds.
BOOT_TIMEOUT = 45.0
BOOT_POLL = 0.4

# Bounded so a traceback cannot fill the job log, long enough to contain one.
_OUTPUT_TAIL = 4000

_running: dict[str, subprocess.Popen] = {}

# Launchers that are up but have not answered /__alive yet. A booting process
# is in neither `_running` nor the pidfile -- the health window is exactly
# when it is invisible to stop(). It is registered here the moment it is
# spawned and popped when the boot settles either way, so Stop pressed
# mid-boot still reaches the process it names (audit MRT-02).
_booting: dict[str, subprocess.Popen] = {}


# ══════════════════════════════════════════════════════════════════════
#  The launcher
# ══════════════════════════════════════════════════════════════════════

_SERVE_TEMPLATE = '''\
"""
Run this project: Flask API and the built frontend, one process, one origin.

Written by Lazarus, not by a model. Nothing here is generated per-project, so
there is nothing here to get wrong.

    python serve.py [--host 0.0.0.0] [--port 5100]

The API keeps its own prefix. Everything else falls through to the built
frontend, and any path that is not a real file returns index.html so a
client-side router can own its own URLs.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

DIST = ROOT / "frontend" / "dist"


def _load_app():
    """The generated Flask app, however this project chose to expose it."""
    try:
        from backend.app import create_app
    except ImportError:
        from backend.app import app as existing  # a module-level app is fine
        return existing
    return create_app()


def _prepare(app) -> None:
    """Migrations and seeds, when this project generated them."""
    for module_name, function_names in (
        ("backend.migrations.run", ("run", "main", "migrate", "upgrade")),
        ("backend.seed", ("seed", "main", "run")),
    ):
        try:
            module = __import__(module_name, fromlist=["*"])
        except ImportError:
            continue
        entry = next((getattr(module, n) for n in function_names
                      if callable(getattr(module, n, None))), None)
        if entry is None:
            continue
        try:
            with app.app_context():
                try:
                    entry()
                except TypeError:
                    entry(app)
        except Exception as exc:  # a failed seed must not stop the server
            print(f"[serve] {module_name} did not complete: {exc}", flush=True)


def _mount_frontend(app) -> None:
    """Serve frontend/dist for everything the API did not claim."""
    from flask import send_from_directory

    if not DIST.is_dir():
        print("[serve] no frontend/dist -- serving the API only", flush=True)
        return

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def _frontend(path: str):
        target = (DIST / path)
        if path and target.is_file():
            return send_from_directory(DIST, path)
        return send_from_directory(DIST, "index.html")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int,
                        default=int(os.environ.get("PORT", "5100")))
    parser.add_argument("--serve-token", default="",
                        help="recorded in .lazarus-serve.json so Lazarus can "
                             "verify this process's identity before stopping it")
    args = parser.parse_args()

    app = _load_app()
    _prepare(app)
    _mount_frontend(app)

    @app.route("/__alive")
    def _alive():
        return {"ok": True}

    print(f"[serve] listening on http://{args.host}:{args.port}", flush=True)
    app.run(host=args.host, port=args.port, debug=False, use_reloader=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def write_launcher(src: Path) -> Path:
    """Put `serve.py` in the project root, overwriting any earlier copy."""
    path = Path(src) / SERVE_FILE
    path.write_text(_SERVE_TEMPLATE, encoding="utf-8")
    return path


# ══════════════════════════════════════════════════════════════════════
#  Ports and health
# ══════════════════════════════════════════════════════════════════════

# Ports handed out recently. Between the bind-probe here and the server's own
# bind there is a window (TOCTOU): a second build thread asking in that window
# would be handed the same port. Reservations are in-process advice with a
# TTL, not locks -- two separate processes can still collide, and the boot
# probe in `start()` catches that the honest way.
_reservations: dict[int, float] = {}
_RESERVATION_TTL = 60.0


def free_port(first: int = FIRST_PORT, last: int = LAST_PORT) -> int:
    """
    A port nothing is listening on.

    Asked of the operating system rather than assumed: the profile's 5000 is
    the port Lazarus itself usually holds, and binding a generated project
    there would either fail or -- worse -- succeed on a second interface and
    confuse which server answered. Ports returned within the last minute are
    skipped, so concurrent builds in one process do not race for the same
    one.
    """
    now = time.monotonic()
    for stale in [p for p, t in _reservations.items()
                  if now - t > _RESERVATION_TTL]:
        _reservations.pop(stale, None)
    for port in range(first, last + 1):
        if port in _reservations:
            continue
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
            _reservations[port] = time.monotonic()
            return port
    raise RuntimeError(f"no free port between {first} and {last}")


def _answers(url: str, timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return 200 <= response.status < 500
    except urllib.error.HTTPError as exc:
        return 200 <= exc.code < 500  # a 404 still means Flask is listening
    except (urllib.error.URLError, OSError, ValueError):
        return False


# ══════════════════════════════════════════════════════════════════════
#  The pid file
# ══════════════════════════════════════════════════════════════════════

def _pidfile(src: Path) -> Path:
    return Path(src) / PIDFILE


def _record(src: Path, pid: int, port: int, token: str) -> None:
    projects.write_json(_pidfile(src), {"pid": pid, "port": port,
                                        "token": token,
                                        "started": time.time()})


def _forget(src: Path) -> None:
    try:
        _pidfile(src).unlink()
    except OSError:
        pass


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # someone else's process, but it exists
    return True


def _process_identity(pid: int) -> list[str]:
    """
    The process's argv, best effort: /proc first, `ps` as the fallback,
    empty when neither can answer.

    `os.kill(pid, 0)` proves a PID exists, not that it is the process this
    project started -- PIDs are recycled, and `stop()` trusting the number
    alone would signal an innocent process. The argv is the identity: the
    launcher we wrote, carrying the token we generated.
    """
    try:
        raw = (Path("/proc") / str(pid) / "cmdline").read_bytes()
    except OSError:
        raw = b""
    if raw:
        return [p.decode("utf-8", "replace") for p in raw.split(b"\0") if p]
    try:
        finished = subprocess.run(
            ["ps", "-p", str(pid), "-o", "command="],
            capture_output=True, text=True, timeout=5,
            stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return []
    if finished.returncode != 0:
        return []
    return finished.stdout.strip().split()


def _is_ours(pid: int, token: str = "", port: int = 0) -> bool:
    """
    True only when the PID provably points at this project's launcher.

    The token match is the proof for records this version wrote; the port
    match keeps records written by earlier versions working. An unreadable
    argv verifies to False -- the cost of refusing is a stale record on
    disk, the cost of not refusing is a dead innocent process.
    """
    argv = _process_identity(pid)
    if not argv or SERVE_FILE not in argv:
        return False
    if token:
        return token in argv
    return bool(port) and str(port) in argv


def status(src: Path) -> dict:
    """
    What is running for this project, as far as can be told.

    Read from disk rather than only from `_running` so the answer survives a
    Lazarus restart -- the process it started does not die with it.
    """
    src = Path(src)
    recorded = projects.read_json(_pidfile(src), default=None)
    if not isinstance(recorded, dict):
        return {"running": False, "pid": 0, "port": 0, "url": ""}

    pid = int(recorded.get("pid") or 0)
    port = int(recorded.get("port") or 0)
    if not pid or not _alive(pid):
        _forget(src)
        return {"running": False, "pid": 0, "port": 0, "url": ""}
    if not _is_ours(pid, str(recorded.get("token") or ""), port):
        _forget(src)  # a recycled PID: the record lies about a live process
        return {"running": False, "pid": 0, "port": 0, "url": ""}
    return {"running": True, "pid": pid, "port": port,
            "url": f"http://localhost:{port}/"}


# ══════════════════════════════════════════════════════════════════════
#  Import smoke test -- the cheapest real check there is
# ══════════════════════════════════════════════════════════════════════

def import_check(src: Path, *, job=None) -> Step:
    """
    Import the generated backend in its own venv and report what broke.

    This is the step that would have caught every failure the last build
    shipped: a blueprint decorated with a name that was never defined, a
    registry importing `m_admin_crud` when the file on disk is `admin_crud.py`,
    a package with no `controllers/` at all. All of them parse. All of them
    satisfy a substring assertion. All of them raise on the first import, which
    costs nothing to find out and is the difference between a site and a tree
    of files.

    The traceback is returned verbatim in `detail` because the repair pass
    hands it straight back to the model.
    """
    src = Path(src)
    python = venv_python(src)
    interpreter = str(python) if python.is_file() else sys.executable
    if job is not None:
        job.step("importing the generated backend")

    probe = (
        "import sys, traceback\n"
        "sys.path.insert(0, %r)\n"
        "try:\n"
        "    try:\n"
        "        from backend.app import create_app\n"
        "    except ImportError:\n"
        "        from backend.app import app as _a\n"
        "    else:\n"
        "        create_app()\n"
        "except Exception:\n"
        "    traceback.print_exc()\n"
        "    raise SystemExit(1)\n"
        "print('import ok')\n"
    ) % str(src)

    # MRT-03 (slice 2, RUN review amendment): importing the generated app is
    # generated-code execution too -- the same class the funnel covers. The
    # probe gets the scrubbed env and rlimits (BUILD_POLICY: no legitimate
    # egress from an import) exactly like every other child above.
    try:
        finished = subprocess.run(
            [interpreter, "-c", probe], cwd=str(src), capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=120,
            stdin=subprocess.DEVNULL, shell=False,
            env=sandbox.child_env(BUILD_POLICY),
            preexec_fn=sandbox.preexec_for(BUILD_POLICY))
    except (OSError, subprocess.SubprocessError) as exc:
        return Step("import", False, str(exc))

    output = ((finished.stdout or "") + (finished.stderr or "")).strip()
    if finished.returncode != 0:
        if job is not None:
            job.log(f"  the backend does not import:\n{output[-1200:]}")
        return Step("import", False, output[-_OUTPUT_TAIL:])
    return Step("import", True)


# ══════════════════════════════════════════════════════════════════════
#  The generated project's own tests
# ══════════════════════════════════════════════════════════════════════

# Long enough for a generated suite, short enough that a hung test cannot
# hold the one build slot forever.
TESTS_TIMEOUT = 300

# Detail prefix shared by every "the suite never ran" outcome. Callers key
# on it: repair has no file to blame here, and the unverified label only
# ever rides on a step that carries this prefix (audit TDC-02).
TESTS_SKIPPED = "tests skipped:"


def _never_ran(reason: str, unverified_ok: bool) -> Step:
    """
    The honest answer for a suite that never ran.

    Fail-closed by default: a green step here is how an unverified site
    shipped. With the caller's explicit opt-in the pipeline keeps going.
    Either way the step says on its face that nothing was verified --
    the label names the verification state, not the verdict.
    """
    detail = f"{TESTS_SKIPPED} {reason} -- the suite never ran (unverified)"
    return Step("tests", unverified_ok, detail)


def run_tests(src: Path, *, job=None, timeout: int = TESTS_TIMEOUT,
              unverified_ok: bool = False) -> Step:
    """
    Run the generated project's pytest suite in its own venv.

    The profile makes the backend ship with tests -- one per endpoint, plus
    the unauthenticated case -- so the project is verifiable by whoever
    receives it. "Verifiable" is the point of running them here: import_check
    proves the tree imports, tests prove the routes answer. A failure's
    traceback names the file it is about, which is exactly the input the
    repair pass needs, so a red suite becomes a rewrite instead of a dead
    end -- the unit-test feedback loop from the self-repair literature.

    pytest is not guaranteed to be in the generated requirements, so it is
    installed into the project's own venv when missing. That is third-party
    code running, so it is announced in the job log like every other step.

    A suite that never ran -- no venv, no generated tests, an uninstallable
    pytest -- is not a pass (audit TDC-02): it comes back failed with the
    TESTS_SKIPPED marker unless the caller passes `unverified_ok`, which is
    the explicit operator bypass and labels the step "(unverified)".
    """
    src = Path(src)
    python = venv_python(src)
    if not python.is_file():
        return _never_ran("no venv", unverified_ok)

    tests_dir = src / "backend" / "tests"
    if not tests_dir.is_dir():
        return _never_ran("no backend/tests", unverified_ok)

    if job is not None:
        job.step("checking pytest in the project venv")
    code, output = run_command([str(python), "-m", "pytest", "--version"],
                               src, timeout=60, job=job)
    if code != 0:
        if job is not None:
            job.step("installing pytest into the project venv")
            job.log("pip install pytest runs setup code from pytest's own "
                    "packages")
        code, output = run_command(
            [str(python), "-m", "pip", "install", "--disable-pip-version-check",
             "pytest"],
            src, timeout=180, job=job, policy=INSTALL_POLICY)
        if code != 0:
            return _never_ran("pytest could not be installed", unverified_ok)

    if job is not None:
        job.step("running the generated project's tests")
    code, output = run_command(
        [str(python), "-m", "pytest", "-q", "--tb=short", "--no-header"],
        src, timeout=timeout, job=job)
    if code != 0:
        return Step("tests", False, output[-_OUTPUT_TAIL:])
    tail = (output.strip().splitlines() or [""])[-1]
    return Step("tests", True, f"pytest: {tail}")


# ══════════════════════════════════════════════════════════════════════
#  Smoke probe: the site answers, not just the process
# ══════════════════════════════════════════════════════════════════════

def smoke_probe(src: Path, *, job=None, timeout: float = 15.0) -> Step:
    """
    GET / on the running site and report what came back.

    `start()` waits for /__alive, which proves Flask is listening -- and says
    nothing about the page a browser would get. This is the next rung: the
    root should serve the built frontend. A 500 there (a broken mount, a
    missing dist) is a site that looks up and answers nothing, which is
    exactly the failure to refuse to call "ready".
    """
    src = Path(src)
    state = status(src)
    if not state["running"]:
        return Step("smoke", True, "server not running; nothing to probe")
    url = f"http://localhost:{state['port']}/"
    if job is not None:
        job.step(f"probing {url}")
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            body = response.read(2000).decode("utf-8", "replace")
            code = response.status
    except urllib.error.HTTPError as exc:
        return Step("smoke", False, f"GET {url} -> {exc.code}")
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return Step("smoke", False, f"GET {url} failed: {exc}")
    if code >= 500:
        return Step("smoke", False, f"GET {url} -> {code}")
    return Step("smoke", True, f"GET / -> {code}, {len(body)} bytes")


# ══════════════════════════════════════════════════════════════════════
#  Start and stop
# ══════════════════════════════════════════════════════════════════════

def start(src: Path, *, job=None, host: str = "127.0.0.1",
          port: int | None = None) -> Step:
    """
    Start the generated backend and wait until it answers.

    Returns a failed Step with the process's own output when it dies during
    boot, rather than a bare "did not start": the reason is almost always in
    the first twenty lines it printed.
    """
    src = Path(src)
    existing = status(src)
    if existing["running"]:
        if job is not None:
            job.log(f"  already running on {existing['url']}")
        return Step("serve", True, existing["url"])

    if not (src / "backend").is_dir():
        return Step("serve", True, "no backend/ to run")

    write_launcher(src)
    python = venv_python(src)
    interpreter = str(python) if python.is_file() else sys.executable
    port = port or free_port()
    token = secrets.token_hex(16)

    if job is not None:
        job.step("starting the generated backend")
        job.log(f"$ {interpreter} {SERVE_FILE} --host {host} --port {port}   "
                f"(in {src})")

    log_path = src / ".lazarus-serve.log"
    log = open(log_path, "w", encoding="utf-8", errors="replace")
    try:
        process = subprocess.Popen(
            [interpreter, SERVE_FILE, "--host", host, "--port", str(port),
             "--serve-token", token],
            cwd=str(src), stdout=log, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, shell=False,
            start_new_session=True,  # outlives the request that started it
            # MRT-03 (slice 2): the generated backend is still a sandboxed
            # child -- rebuilt env, rlimits -- but with NO network namespace:
            # the parent's smoke check must reach its loopback listener, so
            # SERVE_POLICY allows networking on purpose.
            env=sandbox.child_env(SERVE_POLICY),
            preexec_fn=sandbox.preexec_for(SERVE_POLICY),
        )
    except OSError as exc:
        log.close()
        return Step("serve", False, str(exc))

    # Registered before the first health poll: between spawn and the first
    # successful /__alive answer, this handle is the only handle to the
    # process anywhere (audit MRT-02).
    _booting[str(src)] = process

    url = f"http://{host}:{port}/__alive"
    deadline = time.time() + BOOT_TIMEOUT
    try:
        while time.time() < deadline:
            if process.poll() is not None:
                log.close()
                output = _tail(log_path)
                if job is not None:
                    job.log(f"  the server exited during boot:\n{output[-1200:]}")
                return Step("serve", False, output)
            if _answers(url):
                _running[str(src)] = process
                _record(src, process.pid, port, token)
                site = f"http://localhost:{port}/"
                if job is not None:
                    job.log(f"  the site is live on {site}")
                return Step("serve", True, site)
            time.sleep(BOOT_POLL)

        # The health window expired while the launcher was still alive. This
        # process is in neither `_running` nor the pidfile, so stop(src)
        # cannot see it -- trusting stop() here orphaned every boot that
        # answered too late (audit MRT-02). The local Popen handle is the
        # only proof the process exists; terminate it directly.
        _terminate(process)
        log.close()
        return Step("serve", False,
                    f"the server did not answer within {BOOT_TIMEOUT:.0f}s\n"
                    + _tail(log_path))
    finally:
        _booting.pop(str(src), None)


def stop(src: Path) -> bool:
    """
    Stop this project's server. True when something was actually stopped.

    A live `Popen` handle is proof in itself. The pidfile path is not: before
    any signal, the recorded PID must present the launcher's argv and the
    record's token, so a recycled PID is refused rather than signalled. And
    the signal is a chain, not a single blow -- a server that ignores SIGTERM
    still gets SIGKILL.
    """
    src = Path(src)
    booting = _booting.pop(str(src), None)
    if booting is not None and booting.poll() is None:
        # Mid-boot: no pidfile, not in `_running` -- this handle is the only
        # way to reach the process (audit MRT-02).
        _terminate(booting)
        _forget(src)
        return True

    process = _running.pop(str(src), None)
    if process is not None and process.poll() is None:
        _terminate(process)
        _forget(src)
        return True

    recorded = projects.read_json(_pidfile(src), default=None)
    recorded = recorded if isinstance(recorded, dict) else {}
    pid = int(recorded.get("pid") or 0)
    if pid and _alive(pid) and _is_ours(pid, str(recorded.get("token") or ""),
                                        int(recorded.get("port") or 0)):
        _terminate_pid(pid)
        _forget(src)
        return True

    _forget(src)
    return False


def _terminate_pid(pid: int) -> None:
    """SIGTERM -> wait -> SIGKILL, for a process held only by a verified PID."""
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(os.getpgid(pid), sig)
        except (ProcessLookupError, PermissionError, OSError):
            try:
                os.kill(pid, sig)
            except OSError:
                pass
        if sig is signal.SIGKILL:
            return
        deadline = time.monotonic() + _STOP_GRACE
        while time.monotonic() < deadline:
            if not _alive(pid):
                return
            time.sleep(0.2)


def _terminate(process: subprocess.Popen) -> None:
    try:
        os.killpg(os.getpgid(process.pid), signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        process.terminate()
    try:
        process.wait(timeout=8)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            process.kill()


def _tail(path: Path, limit: int = _OUTPUT_TAIL) -> str:
    try:
        return path.read_text("utf-8", errors="replace").strip()[-limit:]
    except OSError:
        return ""
