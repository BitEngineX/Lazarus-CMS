"""
MRT-04 -- a timed-out subprocess must not leave descendants behind.

The audit's repro: `subprocess.run(..., timeout=)` kills only the direct
child; anything that child spawned (npm lifecycles, pip hooks, a pytest run
that starts a server) survives as an orphan, still holding the build
directory, the venv, or a port.

The fix runs every build command in its own session (POSIX setsid) and, on
timeout, signals the whole process group: SIGTERM first, a short grace
window, then SIGKILL -- and the regression below watches the *grandchild's*
PID, not the child's, because the descendant is the one the old code
abandoned.
"""
import os
import sys
import time

import pytest

from lazarus.modules import toolchain


pytestmark = pytest.mark.skipif(os.name != "posix",
                                reason="process-group kill is POSIX-only")


@pytest.fixture
def tree_script(tmp_path):
    """
    A script that spawns a child which records its PID and sleeps.

    The parent waits for the PID file, so by the time the command under
    test times out, the grandchild exists and its PID is known to the test.
    """
    pidfile = tmp_path / "grandchild.pid"
    script = tmp_path / "tree.py"
    script.write_text(
        "import subprocess, sys, time\n"
        f"child = subprocess.Popen([sys.executable, '-c',\n"
        f"    \"import os, time; open({str(pidfile)!r}, 'w').write(str(os.getpid()));\"\n"
        "    ' time.sleep(600)'])\n"
        f"for _ in range(100):\n"
        f"    if {str(pidfile)!r} and __import__('os').path.exists({str(pidfile)!r}):\n"
        "        break\n"
        "    time.sleep(0.05)\n"
        "time.sleep(600)\n",
        encoding="utf-8")
    return script, pidfile


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def test_timeout_kills_the_child_and_its_descendants(tmp_path, tree_script):
    script, pidfile = tree_script
    code, output = toolchain.run_command(
        [sys.executable, str(script)], tmp_path, timeout=3)
    assert code == 124, output
    assert "timed out" in output

    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if not pidfile.exists():
            time.sleep(0.1)
            continue
        pid = int(pidfile.read_text().strip())
        if not _alive(pid):
            break
        time.sleep(0.1)
    assert pidfile.exists(), "the grandchild never recorded its PID"
    pid = int(pidfile.read_text().strip())
    assert not _alive(pid), (
        f"descendant {pid} survived the timeout -- the old bug, reproduced")


def test_a_command_that_finishes_is_untouched(tmp_path):
    """The happy path keeps its (code, tail) contract."""
    code, output = toolchain.run_command(
        [sys.executable, "-c", "print('alive and well')"], tmp_path, timeout=30)
    assert code == 0
    assert "alive and well" in output


def test_the_group_escalates_to_sigkill(tmp_path):
    """
    A child that ignores SIGTERM still dies inside the grace window: the
    group gets SIGKILL after TERM is refused.
    """
    pidfile = tmp_path / "stubborn.pid"
    script = tmp_path / "stubborn.py"
    script.write_text(
        "import signal, subprocess, sys, time\n"
        "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
        f"child = subprocess.Popen([sys.executable, '-c',\n"
        f"    \"import signal, os, time; signal.signal(signal.SIGTERM, signal.SIG_IGN);\"\n"
        f"    \"open({str(pidfile)!r}, 'w').write(str(os.getpid()));\"\n"
        "    ' time.sleep(600)'])\n"
        f"for _ in range(100):\n"
        f"    if __import__('os').path.exists({str(pidfile)!r}):\n"
        "        break\n"
        "    time.sleep(0.05)\n"
        "time.sleep(600)\n",
        encoding="utf-8")
    started = time.monotonic()
    code, output = toolchain.run_command(
        [sys.executable, str(script)], tmp_path, timeout=2)
    elapsed = time.monotonic() - started
    assert code == 124, output
    # TERM was ignored; the KILL escalation must still land promptly.
    assert elapsed < 30, f"the kill escalation took {elapsed:.1f}s"
    assert pidfile.exists()
    pid = int(pidfile.read_text().strip())
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline and _alive(pid):
        time.sleep(0.1)
    assert not _alive(pid), f"the SIGTERM-immune descendant {pid} survived"
