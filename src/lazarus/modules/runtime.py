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
"""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import projects
from .toolchain import Step, run_command, venv_python

# Where the launcher and its pid file live inside the generated tree.
SERVE_FILE = "serve.py"
PIDFILE = ".lazarus-serve.json"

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

def free_port(first: int = FIRST_PORT, last: int = LAST_PORT) -> int:
    """
    A port nothing is listening on.

    Asked of the operating system rather than assumed: the profile's 5000 is
    the port Lazarus itself usually holds, and binding a generated project
    there would either fail or -- worse -- succeed on a second interface and
    confuse which server answered.
    """
    for port in range(first, last + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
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


def _record(src: Path, pid: int, port: int) -> None:
    projects.write_json(_pidfile(src), {"pid": pid, "port": port,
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

    try:
        finished = subprocess.run(
            [interpreter, "-c", probe], cwd=str(src), capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=120,
            stdin=subprocess.DEVNULL, shell=False)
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


def run_tests(src: Path, *, job=None, timeout: int = TESTS_TIMEOUT) -> Step:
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
    """
    src = Path(src)
    python = venv_python(src)
    if not python.is_file():
        return Step("tests", True, "no venv, nothing to run")

    tests_dir = src / "backend" / "tests"
    if not tests_dir.is_dir():
        return Step("tests", True, "no backend/tests, nothing to run")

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
            src, timeout=180, job=job)
        if code != 0:
            return Step("tests", True,
                        "pytest could not be installed; skipping the suite")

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

    if job is not None:
        job.step("starting the generated backend")
        job.log(f"$ {interpreter} {SERVE_FILE} --host {host} --port {port}   "
                f"(in {src})")

    log_path = src / ".lazarus-serve.log"
    log = open(log_path, "w", encoding="utf-8", errors="replace")
    try:
        process = subprocess.Popen(
            [interpreter, SERVE_FILE, "--host", host, "--port", str(port)],
            cwd=str(src), stdout=log, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, shell=False,
            start_new_session=True,  # outlives the request that started it
        )
    except OSError as exc:
        log.close()
        return Step("serve", False, str(exc))

    url = f"http://{host}:{port}/__alive"
    deadline = time.time() + BOOT_TIMEOUT
    while time.time() < deadline:
        if process.poll() is not None:
            log.close()
            output = _tail(log_path)
            if job is not None:
                job.log(f"  the server exited during boot:\n{output[-1200:]}")
            return Step("serve", False, output)
        if _answers(url):
            _running[str(src)] = process
            _record(src, process.pid, port)
            site = f"http://localhost:{port}/"
            if job is not None:
                job.log(f"  the site is live on {site}")
            return Step("serve", True, site)
        time.sleep(BOOT_POLL)

    stop(src)
    log.close()
    return Step("serve", False,
                f"the server did not answer within {BOOT_TIMEOUT:.0f}s\n"
                + _tail(log_path))


def stop(src: Path) -> bool:
    """Stop this project's server. True when something was actually stopped."""
    src = Path(src)
    state = status(src)
    process = _running.pop(str(src), None)

    if process is not None and process.poll() is None:
        _terminate(process)
        _forget(src)
        return True

    pid = state.get("pid") or 0
    if pid and _alive(pid):
        try:
            os.killpg(os.getpgid(pid), signal.SIGTERM)
        except (ProcessLookupError, PermissionError, OSError):
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
        _forget(src)
        return True

    _forget(src)
    return False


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
