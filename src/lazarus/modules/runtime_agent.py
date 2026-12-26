"""
Runtime agent: test the deployed site and repair what breaks.

After toolchain.build() publishes the site, this module exercises it like a
user would -- hits every route, checks the responses, and when something
fails, reads the error, finds the file, and asks the AI to fix it. The fix
is applied, the site is restarted, and the test runs again. Loop until the
site answers cleanly or the call budget runs out.

This is what turns "the build succeeded" into "the site actually works".
"""

from __future__ import annotations

import re
import subprocess
import time
import urllib.request
import urllib.error
from pathlib import Path


# How many repair rounds before we give up on the site being perfect.
MAX_ROUNDS = 8

# How many API calls the agent may spend. Separate from the build budget:
# a build that used everything has nothing left to repair with, so this
# reserve is enforced by Repair itself.
RESERVE = 12

# The site under test. Set by install_site() after toolchain.build().
_site_url = ""
_site_process: subprocess.Popen | None = None


def install_site(url: str, process: subprocess.Popen | None = None) -> None:
    """Register the site the agent should test."""
    global _site_url, _site_process
    _site_url = url.rstrip("/")
    _site_process = process


def _get(path: str, timeout: int = 10) -> tuple[int, str]:
    """GET one path. Returns (status_code, body). Network errors are status 0."""
    url = f"{_site_url}{path}" if _site_url else path
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except Exception:
        return 0, ""


def _extract_traceback(body: str) -> str | None:
    """Pull a Python traceback out of an error page or log."""
    # Flask debug pages contain <pre> with the traceback.
    m = re.search(r"<pre[^>]*>(.*?)</pre>", body, re.DOTALL)
    if m:
        return m.group(1).strip()
    # Plain text traceback.
    m = re.search(r"(Traceback \(most recent call last\):.*?)(?:\n\n|\Z)",
                  body, re.DOTALL)
    if m:
        return m.group(1).strip()
    return None


def _find_file_in_traceback(project_src: Path, traceback_text: str) -> str | None:
    """Find the project file a traceback points at.

    site-packages files are ignored -- the bug is in the generated code,
    not in Flask or SQLAlchemy.
    """
    # Last frame in the project, not in site-packages.
    frames = re.findall(r'File "([^"]+)", line \d+', traceback_text)
    for frame in reversed(frames):
        if "site-packages" in frame:
            continue
        try:
            rel = str(Path(frame).relative_to(project_src))
            return rel
        except ValueError:
            continue
    return None


def _collect_endpoints(project=None) -> list[str]:
    """
    Endpoints to test: the blueprint's own routes when it has any.

    The hardcoded blog list was the old behaviour and probed endpoints a
    site never declared (and missed the ones it did). `/` is always probed.
    A `{id}` path is probed with `1` -- a 404 there is fine (under 500), a
    500 is a real finding.
    """
    paths: list[str] = ["/"]
    blueprint_path = getattr(project, "blueprint_path", None) if project is not None else None
    blueprint: dict = {}
    if blueprint_path is not None:
        try:
            from . import projects
            blueprint = projects.read_json(blueprint_path, default={}) or {}
        except Exception:
            blueprint = {}
    for row in ((blueprint.get("api") or {}).get("endpoints") or []):
        if not isinstance(row, dict):
            continue
        path = str(row.get("path") or "").strip()
        if not path.startswith("/"):
            continue
        path = re.sub(r"\{[^}]+\}", "1", path)
        if path not in paths:
            paths.append(path)
    for screen in ((blueprint.get("ui") or {}).get("screens") or []):
        if not isinstance(screen, dict):
            continue
        route = str(screen.get("route") or "").strip()
        if route.startswith("/") and "{" not in route and route not in paths:
            paths.append(route)
    if len(paths) == 1:
        # No blueprint to read (standalone caller): the legacy basics.
        paths += ["/admin", "/api/posts"]
    return paths[:24]


def _endpoints_for(project) -> list[str]:
    """Blueprint endpoints when available, else the legacy zero-arg probe."""
    try:
        return _collect_endpoints(project)
    except TypeError:
        # A caller (or test) that replaced `_collect_endpoints` with a
        # zero-argument probe keeps working.
        return _collect_endpoints()


def run(project, ask, *, job=None, max_rounds: int | None = None) -> dict:
    """
    Test the deployed site and repair failures.

    The typed contract: `project` is the same project object `toolchain.build`
    already holds -- anything with `.src` and `.program_path` (the
    `projects.Project` shape). The first wiring passed a bare `Path` here and
    derived Repair's argument from `parent.parent`, which blew up inside
    `Repair.__init__` with 'PosixPath has no attribute src' and dragged the
    whole install job down before the session could reach LIVE (audit MRT-01).
    A wrong-typed argument is now refused at the boundary with a legible
    TypeError instead of a crash three frames deep.

    `max_rounds` caps the probe/repair loop for callers with their own
    budget -- the quick build passes its 2-round cap here (audit MRT-09);
    the default stays MAX_ROUNDS.

    Returns {"ok": bool, "rounds": int, "fixed": [str], "errors": [str]}.
    """
    src = getattr(project, "src", None)
    if src is None or not hasattr(project, "program_path"):
        raise TypeError(
            "runtime_agent.run() expects the project object (with .src and "
            f".program_path), got {type(project).__name__}; a bare Path used "
            "to crash inside Repair and abort the install before LIVE")
    project_src = Path(src)

    if not _site_url:
        return {"ok": True, "rounds": 0, "fixed": [], "errors": [],
                "reason": "no site URL registered"}

    rounds = max_rounds if max_rounds and max_rounds > 0 else MAX_ROUNDS

    from .repair import Repair
    fixer = Repair(project, ask=ask, job=job)
    fixed: list[str] = []
    errors: list[str] = []

    for round_num in range(1, rounds + 1):
        if job is not None and job.stopping:
            break
        if fixer.calls_left <= 0:
            errors.append("repair budget exhausted")
            break

        # Test every endpoint.
        endpoints = _endpoints_for(project)
        failures: list[tuple[str, int, str]] = []  # (path, status, traceback)
        for path in endpoints:
            status, body = _get(path)
            if status >= 500 or status == 0:
                tb = _extract_traceback(body) or f"HTTP {status}"
                failures.append((path, status, tb))

        if not failures:
            # All endpoints respond without server errors.
            return {"ok": True, "rounds": round_num, "fixed": fixed,
                    "errors": errors}

        # Repair each failure.
        for path, status, traceback_text in failures:
            if fixer.calls_left <= 0:
                break
            errors.append(f"{path}: {traceback_text[:200]}")
            target = _find_file_in_traceback(project_src, traceback_text)
            if not target:
                continue
            # Ask the AI to fix the file against the real error.
            fix_outcome = _repair_file(project_src, target, traceback_text, ask)
            if fix_outcome:
                fixed.append(target)

        # Restart the site so the fix takes effect (MRT-10: through the
        # official per-project lifecycle -- stop, start, re-register).
        _restart_site(project_src)

    # MRT-10: the loop can end right after a repair+restart, before anyone
    # re-probed. The verdict is decided by one final free probe (no API
    # calls -- it is plain HTTP against the local site), not by the count
    # of repairs: a site that still answers 500 is not ok, however many
    # files were rewritten.
    for path in _endpoints_for(project):
        status, body = _get(path)
        if status >= 500 or status == 0:
            errors.append(f"{path}: still failing after the last restart")
            return {"ok": False, "rounds": rounds, "fixed": fixed,
                    "errors": errors}
    return {"ok": True, "rounds": rounds, "fixed": fixed, "errors": errors}


def _repair_file(project_src: Path, relative: str, error_text: str,
                 ask) -> bool:
    """Ask the AI to fix one file against a real error. Returns True if changed."""
    file_path = project_src / relative
    if not file_path.exists():
        return False
    try:
        current = file_path.read_text(encoding="utf-8")
    except Exception:
        return False

    prompt = f"""The file `{relative}` in a Flask application has a runtime error.

Error:
```
{error_text}
```

Current file content:
```python
{current}
```

Fix the error. Reply with ONLY the corrected file content, no explanation."""

    try:
        reply = ask(prompt, system="You are a Python debugging expert. Fix the bug.", max_tokens=8000)
    except Exception:
        return False

    # Extract code from reply.
    from .executor import extract_code
    new_code = extract_code(reply, relative)
    if not new_code or new_code == current:
        return False

    # Safety: don't write obviously broken code.
    try:
        compile(new_code, str(file_path), "exec")
    except SyntaxError:
        return False

    file_path.write_text(new_code, encoding="utf-8")
    return True


def _restart_site(project_src=None) -> None:
    """
    Restart the generated site process so fixes take effect.

    MRT-10: through the OFFICIAL per-project lifecycle -- `runtime.stop`
    (the pidfile-token contract, safe against recycled PIDs) then
    `runtime.start` (which waits for the boot and registers the new
    process) -- and the URL is re-registered from status, because a restart
    may land on a different port. The old code terminated a handle that the
    standard path never even registered (`_site_process` stayed None, so
    this was a no-op) and never started anything: the site kept serving
    pre-repair code while the agent probed the corpse.
    """
    global _site_url, _site_process
    if project_src is not None:
        from . import runtime  # local: runtime lazily imports toolchain
        runtime.stop(Path(project_src))
        runtime.start(Path(project_src))
        state = runtime.status(Path(project_src))
        if state.get("running"):
            install_site(state["url"])
        else:
            _site_url = ""
        return
    # Legacy: a caller that registered its own Popen handle. Terminate it;
    # the launcher is restarted by whoever owns the lifecycle.
    if _site_process is None:
        return
    try:
        _site_process.terminate()
        _site_process.wait(timeout=5)
    except Exception:
        try:
            _site_process.kill()
        except Exception:
            pass
