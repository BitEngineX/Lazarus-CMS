#!/usr/bin/env python3
"""E2E flow 4 (quick-path subset) -- generated site: render -> publish ->
serve -> probe, plus the honesty gates around it (offline, zero API calls).

Contract: docs/qa/e2e-program.md section 6 (Team 4 -- Gate). run-1 covers the
quick profile only: the quick site IS the generated product for quick builds
(ten server-rendered templates, zero npm). The standard-profile loop (venv,
npm, generated pytest suite actually executed -- TDC-02 territory) needs
network + container isolation and stays BLOCKED for run-1; see
docs/qa/e2e-run-1.md.

Probes (measurement run, same reading rules as flow 3):

  F4-A  render the full quick site from a fixture blueprint, publish it,
        serve the published artifact over real HTTP, and probe the index
        and secondary pages for 200 + real content
  F4-B  runtime.run_tests on a project with no venv -- the documented
        no-op Step.ok=True is exactly the TDC-02 "quick green no-op"
        class (ledger row 16); recorded here as dynamic baseline
  F4-C  runtime.import_check fail-closed check: a backend that does not
        import must come back as a FAILED step (the quick gate that keeps
        a dead API from being called a site)
  F4-D  restart loop: stop the serving process, re-serve the same published
        artifact, probe 200 again (the minimal MRT-10-adjacent shape)

Exit code 0 = harness ran to completion; product behaviour is what the JSON
says. Scratch workspace removed unless --keep.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

HARNESS_VERSION = "flow4/1.0 (run-1, quick-path subset)"

BLUEPRINT = {
    "design_context": {"project_name": "E2E Probe Site", "stack": {}},
    "api": {"endpoints": [
        {"id": "items_list", "method": "GET", "path": "/api/items"},
        {"id": "item_create", "method": "POST", "path": "/api/items"},
    ]},
    "ui": {"screens": [
        {"id": "home", "name": "Home", "route": "/", "purpose": "landing"},
        {"id": "items", "name": "Items list", "route": "/items",
         "purpose": "the items list"},
        {"id": "about", "name": "About", "route": "/about",
         "purpose": "about the site"},
    ]},
}

PROPOSAL = {
    "project_brief": {
        "project_name": "E2E Probe Site",
        "one_liner": "a two-page probe site for the flow-4 harness",
        "core_features": ["listing", "about"],
        "content_language": "English",
    },
}


def git_signature() -> dict:
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                             cwd=REPO_ROOT, capture_output=True, text=True,
                             timeout=10).stdout.strip()
        branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
                                cwd=REPO_ROOT, capture_output=True,
                                text=True, timeout=10).stdout.strip()
    except Exception:
        sha, branch = "unknown", "unknown"
    return {"main_sha": sha, "branch": branch,
            "date": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def build_project(workspace: Path) -> Path:
    """A quick program's tree (same layout the tests' FakeProject uses)."""
    root = workspace / "project"
    src = root / "src"
    src.mkdir(parents=True, exist_ok=True)
    engine = root / "engine"
    engine.mkdir(exist_ok=True)
    (engine / "proposal.json").write_text(
        json.dumps(PROPOSAL, ensure_ascii=False), "utf-8")
    (engine / "blueprint.json").write_text(
        json.dumps(BLUEPRINT, ensure_ascii=False), "utf-8")
    (engine / "program.json").write_text("{}", "utf-8")
    return root


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def get(url: str, timeout: float = 5.0) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except Exception as exc:
        return -1, f"{type(exc).__name__}: {exc}"


def wait_http(url: str, deadline_s: float = 15.0) -> bool:
    end = time.time() + deadline_s
    while time.time() < end:
        code, _ = get(url, timeout=2)
        if code == 200:
            return True
        time.sleep(0.15)
    return False


def probe_render_publish_serve(workspace: Path) -> dict:
    """F4-A: the full quick loop over real files and a real socket."""
    from lazarus.engine.editor import Editor
    from lazarus.modules import quickbuild, toolchain

    root = build_project(workspace)

    class _P:  # the two paths quickbuild/render_site needs
        src = root / "src"
        program_path = root / "engine" / "program.json"
        blueprint_path = root / "engine" / "blueprint.json"
        proposal_path = root / "engine" / "proposal.json"
        name = "E2E Probe Site"

    pages = quickbuild.render_site(_P)
    index = pages.get("frontend/dist/index.html", "")
    n_pages = len(pages)
    has_widget = "loading" in index and "script" in index

    editor = Editor(str(_P.src))
    for relative, text in sorted(pages.items()):
        editor.overwrite(relative, text)

    output_dir = workspace / "output" / "e2e-probe-site"
    pub = toolchain.publish(_P.src, output_dir)
    published_files = sorted(str(p.relative_to(output_dir))
                             for p in output_dir.rglob("*") if p.is_file())

    port = free_port()
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind",
         "127.0.0.1", "-d", str(output_dir)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True)
    try:
        up = wait_http(f"http://127.0.0.1:{port}/")
        code_index, body_index = get(f"http://127.0.0.1:{port}/")
        code_second, body_second = get(f"http://127.0.0.1:{port}/items.html")
        return {
            "probe": "F4-A quick site: render -> publish -> serve -> probe",
            "observed": {
                "pages_rendered": n_pages,
                "index_has_widget_probe": has_widget,
                "publish_step_ok": pub.ok,
                "publish_detail": (pub.detail or "")[:120],
                "published_files": published_files[:8],
                "server_up": up,
                "get_root_status": code_index,
                "get_root_has_site_name": "E2E Probe Site" in body_index,
                "get_second_page_status": code_second,
                "second_page_status_text": body_second[:60] if code_second < 0
                else "",
            },
            "verdict_note": "the quick product (SSR templates) is reachable "
                            "over real HTTP from the published artifact",
        }
    finally:
        try:
            server.send_signal(signal.SIGTERM)
            server.wait(timeout=8)
        except Exception:
            try:
                server.kill()
            except Exception:
                pass


def probe_tests_noop(workspace: Path) -> dict:
    """F4-B: run_tests without a venv -- the documented quick no-op."""
    from lazarus.modules import runtime

    root = build_project(workspace)  # same tree F4-A built (idempotent)
    step = runtime.run_tests(root / "src")
    return {
        "probe": "F4-B run_tests with no venv (quick path)",
        "observed": {
            "step_name": step.name, "step_ok": step.ok,
            "detail": (step.detail or "")[:120],
        },
        "verdict_note": "dynamic baseline for TDC-02's quick half (ledger "
                        "row 16): a no-op reports ok=True -- green without "
                        "any test having run",
    }


def probe_import_failclosed(workspace: Path) -> dict:
    """F4-C: a backend that cannot import must come back FAILED."""
    from lazarus.modules import runtime

    root = workspace / "f4c"
    src = root / "src"
    (src / "backend").mkdir(parents=True)
    (src / "backend" / "app.py").write_text(
        "from backend import missing_module_xyz\n", "utf-8")  # dead import
    (src / "backend" / "__init__.py").write_text("", "utf-8")
    step = runtime.import_check(src)
    return {
        "probe": "F4-C import_check on a backend that does not import",
        "observed": {
            "step_ok": step.ok,
            "detail_names_broken_module": "missing_module_xyz"
            in (step.detail or ""),
        },
        "verdict_note": "the quick import gate is fail-closed: a dead "
                        "backend is a failed step, not a silent site",
    }


def probe_restart_loop(workspace: Path) -> dict:
    """F4-D: stop the server, re-serve the same artifact, probe again."""
    output_dir = workspace / "output" / "e2e-probe-site"
    if not output_dir.is_dir():
        return {"probe": "F4-D restart loop", "observed": {"skipped": True},
                "verdict_note": "F4-A did not publish; nothing to re-serve"}
    ports, results = [], []
    for attempt in (1, 2):
        port = free_port()
        ports.append(port)
        server = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port), "--bind",
             "127.0.0.1", "-d", str(output_dir)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True)
        try:
            up = wait_http(f"http://127.0.0.1:{port}/")
            code, body = get(f"http://127.0.0.1:{port}/index.html")
            results.append({"attempt": attempt, "up": up, "status": code,
                            "has_site_name": "E2E Probe Site" in body})
        finally:
            try:
                server.send_signal(signal.SIGTERM)
                server.wait(timeout=8)
            except Exception:
                try:
                    server.kill()
                except Exception:
                    pass
    return {
        "probe": "F4-D re-serve the same published artifact twice",
        "observed": {"serves": results},
        "verdict_note": "the published artifact is stable across restarts "
                        "(minimal MRT-10-adjacent shape)",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--keep", action="store_true",
                        help="keep the scratch workspace and print its path")
    args = parser.parse_args()

    workspace = Path(tempfile.mkdtemp(prefix="lazarus-e2e-flow4-"))
    report = {
        "harness": HARNESS_VERSION,
        "flow": "4 (generated site build/runtime -- quick-path subset)",
        "signature": git_signature(),
        "probes": [],
    }
    failures = 0
    for probe in (probe_render_publish_serve, probe_tests_noop,
                  probe_import_failclosed, probe_restart_loop):
        try:
            report["probes"].append(probe(workspace))
        except Exception as exc:
            failures += 1
            report["probes"].append({
                "probe": f"{probe.__name__} (harness error)",
                "observed": {"error": f"{type(exc).__name__}: {exc}"[:400]},
            })
    report["harness_completed"] = failures == 0
    if args.keep:
        report["workspace"] = str(workspace)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not args.keep:
        shutil.rmtree(workspace, ignore_errors=True)
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
