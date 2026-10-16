#!/usr/bin/env python3
"""E2E flow 3 -- multi-process topology probes (offline, zero API calls).

Contract: docs/qa/e2e-program.md section 5 (Team 4 -- Gate). This harness
never runs inside pytest and never needs a provider key: everything here is
real processes, real sockets, real shared storage.

Probes (run-1 is a *measurement* run: each probe records observed behaviour;
"verdict" notes map observations to findings-ledger rows, they do not rank):

  F3-A  concurrent Config read-modify-write from two processes on shared
        HOME (ledger row 9, CORE-PERSIST-002: fixed .tmp name, no lock)
  F3-B  concurrent Memory.save_message from two processes on shared HOME
        (same finding class, conversations file)
  F3-C  login rate-limit isolation across two real admin instances on the
        same storage (ledger rows 19/26, WEBCLI-03/08: per-process in-memory
        budget, disk persistence is write-only)
  F3-D  concurrent runtime.stop() on the same pidfile from two callers
        (stop-path race shape next to MRT-05, ledger row 21)

Exit code 0 means "the harness itself ran to completion"; product behaviour
is whatever the JSON report says it is. Output: a single JSON object on
stdout; the scratch workspace is removed unless --keep is given.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

HARNESS_VERSION = "flow3/1.0 (run-1)"
CFG_ROUNDS = 25
MEM_ROUNDS = 25
LOGIN_HAMMER = 12  # LoginGuard default max_attempts is 8


def git_signature() -> dict:
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                             cwd=REPO_ROOT, capture_output=True, text=True,
                             timeout=10).stdout.strip()
        branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
                                cwd=REPO_ROOT, capture_output=True, text=True,
                                timeout=10).stdout.strip()
    except Exception:
        sha, branch = "unknown", "unknown"
    return {"main_sha": sha, "branch": branch,
            "date": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def child_env(home: Path) -> dict:
    env = dict(os.environ)
    env["HOME"] = str(home)
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    env.pop("VIRTUAL_ENV", None)
    return env


# ── child payloads ────────────────────────────────────────────────────────
CONFIG_RACE_CHILD = """
import json, os, sys
sys.path.insert(0, os.environ["PYTHONPATH"])
from lazarus.core.config import Config
tag = sys.argv[1]
exceptions, saved = [], 0
for i in range(int(os.environ["CFG_ROUNDS"])):
    try:
        c = Config()
        c.data[f"probe_{tag}"] = i
        c.data["counter"] = int(c.data.get("counter") or 0) + 1
        c.save()
        saved += 1
    except Exception as exc:
        exceptions.append(f"{type(exc).__name__}: {exc}"[:120])
print(json.dumps({"tag": tag, "saved": saved, "exceptions": exceptions[:5],
                  "n_exceptions": len(exceptions)}))
"""

MEMORY_RACE_CHILD = """
import json, os, sys
sys.path.insert(0, os.environ["PYTHONPATH"])
from lazarus.core.memory import Memory
tag = sys.argv[1]
exceptions, saved = [], 0
for i in range(int(os.environ["MEM_ROUNDS"])):
    try:
        Memory().save_message("user", f"m-{tag}-{i}")
        saved += 1
    except Exception as exc:
        exceptions.append(f"{type(exc).__name__}: {exc}"[:120])
print(json.dumps({"tag": tag, "saved": saved, "exceptions": exceptions[:5],
                  "n_exceptions": len(exceptions)}))
"""


def probe_config_race(home: Path) -> dict:
    env = child_env(home)
    env["CFG_ROUNDS"] = str(CFG_ROUNDS)
    a = subprocess.Popen([sys.executable, "-c", CONFIG_RACE_CHILD, "a"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, env=env, cwd=str(REPO_ROOT))
    b = subprocess.Popen([sys.executable, "-c", CONFIG_RACE_CHILD, "b"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, env=env, cwd=str(REPO_ROOT))
    ra = json.loads(a.communicate(timeout=180)[0].strip().splitlines()[-1])
    rb = json.loads(b.communicate(timeout=180)[0].strip().splitlines()[-1])
    cfg = json.loads((home / ".lazarus" / "config.json").read_text("utf-8"))
    broken = sorted(p.name for p in (home / ".lazarus").glob("*.broken"))
    expected = 2 * CFG_ROUNDS
    return {
        "probe": "F3-A config read-modify-write, 2 processes x 25 rounds",
        "observed": {
            "saves": {"a": ra.get("saved"), "b": rb.get("saved")},
            "child_exceptions": {"a": ra.get("n_exceptions"),
                                 "b": rb.get("n_exceptions")},
            "first_exception": (ra.get("exceptions") or rb.get("exceptions")
                                or [None])[0],
            "final_counter": cfg.get("counter"),
            "expected_counter_if_linearizable": expected,
            "lost_updates": expected - int(cfg.get("counter") or 0),
            "broken_backups": broken,
        },
        "verdict_note": "dynamic baseline for CORE-PERSIST-002 (ledger row 9): "
                        "fixed .tmp name + no cross-process lock",
    }


def probe_memory_race(home: Path) -> dict:
    env = child_env(home)
    env["MEM_ROUNDS"] = str(MEM_ROUNDS)
    a = subprocess.Popen([sys.executable, "-c", MEMORY_RACE_CHILD, "a"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, env=env, cwd=str(REPO_ROOT))
    b = subprocess.Popen([sys.executable, "-c", MEMORY_RACE_CHILD, "b"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, env=env, cwd=str(REPO_ROOT))
    ra = json.loads(a.communicate(timeout=180)[0].strip().splitlines()[-1])
    rb = json.loads(b.communicate(timeout=180)[0].strip().splitlines()[-1])
    conv = json.loads((home / ".lazarus" / "memory" / "conversations.json")
                      .read_text("utf-8"))
    n_msgs = sum(1 for m in conv
                 if isinstance(m, dict)
                 and str(m.get("content", "")).startswith("m-"))
    return {
        "probe": "F3-B concurrent Memory.save_message, 2 processes x 25",
        "observed": {
            "saves": {"a": ra.get("saved"), "b": rb.get("saved")},
            "child_exceptions": {"a": ra.get("n_exceptions"),
                                 "b": rb.get("n_exceptions")},
            "messages_on_disk": n_msgs,
            "expected_if_linearizable": 2 * MEM_ROUNDS,
            "lost_messages": 2 * MEM_ROUNDS - n_msgs,
        },
        "verdict_note": "dynamic baseline for the CORE-PERSIST-002 class "
                        "(conversations.json, same fixed-tmp pattern)",
    }


def wait_http(url: str, deadline_s: float = 30.0) -> bool:
    import urllib.request
    end = time.time() + deadline_s
    while time.time() < end:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.2)
    return False


def free_port() -> int:
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def seed_admin_config(home: Path) -> None:
    """Pre-seed a non-first-run config so /admin/login is reachable."""
    code = (
        "import sys; sys.path.insert(0, %r)\n"
        "from lazarus.core.config import Config\n"
        "c = Config()\n"
        "c.data['is_first_run'] = False\n"
        "c.data['username'] = 'qa-e2e'\n"
        "c.data['password_hash'] = c.hash_password('qa-e2e-pass')\n"
        "c.save()\n" % str(REPO_ROOT / "src")
    )
    proc = subprocess.run([sys.executable, "-c", code], env=child_env(home),
                          cwd=str(REPO_ROOT), capture_output=True, text=True,
                          timeout=60)
    if proc.returncode != 0:
        raise RuntimeError(f"config seed failed: {proc.stderr[-400:]}")


def spawn_admin(port: int, home: Path) -> subprocess.Popen:
    env = child_env(home)
    env.pop("PYTHONPATH", None)  # run the real module entry, not a shim
    proc = subprocess.Popen(
        [sys.executable, "-m", "lazarus", "--host", "127.0.0.1",
         "--port", str(port)],
        env=env, cwd=str(REPO_ROOT), stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, start_new_session=True)
    if not wait_http(f"http://127.0.0.1:{port}/admin/login"):
        proc.send_signal(signal.SIGTERM)
        raise RuntimeError(f"admin instance on :{port} never answered")
    return proc


def csrf_from_login(session, base: str) -> str:
    html = session.get(f"{base}/admin/login", timeout=10).text
    m = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    if not m:
        m = re.search(r'value="([^"]+)"[^>]*name="csrf_token"', html)
    return m.group(1) if m else ""


def probe_limiter_isolation(home: Path) -> dict:
    import requests
    port_a, port_b = free_port(), free_port()
    seed_admin_config(home)
    inst_a, inst_b = spawn_admin(port_a, home), spawn_admin(port_b, home)
    try:
        base_a = f"http://127.0.0.1:{port_a}"
        base_b = f"http://127.0.0.1:{port_b}"
        # hammer instance A with failed logins until the limiter answers 429
        codes_a, got_429_at = [], None
        s = requests.Session()
        for i in range(LOGIN_HAMMER):
            token = csrf_from_login(s, base_a)
            r = s.post(f"{base_a}/admin/login",
                       data={"username": "wrong", "password": "wrong",
                             "csrf_token": token}, timeout=10)
            codes_a.append(r.status_code)
            if r.status_code == 429:
                got_429_at = i + 1
                break
        # fresh session on instance B: is its budget also exhausted?
        s2 = requests.Session()
        token_b = csrf_from_login(s2, base_b)
        r_b = s2.post(f"{base_b}/admin/login",
                      data={"username": "wrong", "password": "wrong",
                            "csrf_token": token_b}, timeout=10)
        return {
            "probe": "F3-C login limiter across two admin instances, shared HOME",
            "observed": {
                "instance_a_codes": codes_a,
                "instance_a_429_after": got_429_at,
                "instance_b_first_failed_login": r_b.status_code,
                "guard_file": str(home / ".lazarus" / "guard.json"),
            },
            "verdict_note": "WEBCLI-03/08 class (ledger rows 19/26): "
                            "in-memory budget is per process; guard.json is "
                            "write-only so instance B starts fresh",
        }
    finally:
        for proc in (inst_a, inst_b):
            try:
                proc.send_signal(signal.SIGTERM)
                proc.wait(timeout=8)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass


def probe_stop_race(home: Path) -> dict:
    """Two concurrent runtime.stop() callers on one verified pidfile."""
    from lazarus.modules import runtime
    src = home / "stop-probe" / "src"
    src.mkdir(parents=True, exist_ok=True)
    victim = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(120)",
         runtime.SERVE_FILE, "--port", "5199", "--serve-token", "tok"],
        stdin=subprocess.DEVNULL, start_new_session=True)
    code = (
        "import json, os, sys\n"
        "sys.path.insert(0, os.environ['PYTHONPATH'])\n"
        "from pathlib import Path\n"
        "from lazarus.modules import runtime\n"
        f"src = Path({str(src)!r})\n"
        "ok, err = None, None\n"
        "try:\n"
        "    ok = runtime.stop(src)\n"
        "except Exception as exc:\n"
        "    err = f'{type(exc).__name__}: {exc}'[:200]\n"
        "print(json.dumps({'stopped': ok, 'error': err}))\n"
    )
    try:
        (src / runtime.PIDFILE).write_text(json.dumps(
            {"pid": victim.pid, "port": 5199, "token": "tok", "started": 0}),
            encoding="utf-8")
        env = child_env(home)
        a = subprocess.Popen([sys.executable, "-c", code],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, env=env, cwd=str(REPO_ROOT))
        b = subprocess.Popen([sys.executable, "-c", code],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, env=env, cwd=str(REPO_ROOT))
        ra = json.loads(a.communicate(timeout=120)[0].strip().splitlines()[-1])
        rb = json.loads(b.communicate(timeout=120)[0].strip().splitlines()[-1])
        return {
            "probe": "F3-D concurrent runtime.stop() on one pidfile",
            "observed": {
                "caller_a": ra, "caller_b": rb,
                "victim_alive": victim.poll() is None,
                "pidfile_removed": not (src / runtime.PIDFILE).exists(),
            },
            "verdict_note": "stop-path race shape next to MRT-05 (ledger "
                            "row 21): both callers verified the same identity",
        }
    finally:
        if victim.poll() is None:
            victim.kill()
            victim.wait()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--keep", action="store_true",
                        help="keep the scratch workspace and print its path")
    args = parser.parse_args()

    workspace = Path(tempfile.mkdtemp(prefix="lazarus-e2e-flow3-"))
    home = workspace / "home"
    home.mkdir()
    report = {
        "harness": HARNESS_VERSION,
        "flow": "3 (multi-process topology)",
        "signature": git_signature(),
        "probes": [],
    }
    failures = 0
    for probe in (probe_config_race, probe_memory_race,
                  probe_limiter_isolation, probe_stop_race):
        try:
            report["probes"].append(probe(home))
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
