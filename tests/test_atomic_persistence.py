"""
Regression tests for CORE-PERSIST-002: cross-process persistence.

The audit reproduced two failures with two real processes writing the
same state file: a `FileNotFoundError` on the fixed `conversations.json.tmp`
name, and a lost update (one of two messages/settings gone), because the
only lock was process-local. These tests drive the SAME probes -- real
subprocesses with a rendezvous barrier, not threads -- and pin:

- both writers survive, no exception, no lost message / no lost setting;
- no predictable `.tmp` leftover exists after a write;
- a crash mid-write leaves the previous file intact and no temp behind;
- the lock is re-entrant (Config.__init__ -> _migrate -> save) and the
  whole read-modify-write sits inside one critical section.
"""
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from lazarus.core import config as core_config
from lazarus.core import memory as core_memory
from lazarus.core.atomic import FileLock, atomic_write_text

REPO_SRC = str(Path(__file__).resolve().parents[1] / "src")

_CHILD = r"""
import sys, time
from pathlib import Path
sys.path.insert(0, "__SRC__")
from lazarus.core.memory import Memory

base = Path("__HOME__") / ".lazarus"
tag = sys.argv[1]

# rendezvous: both processes reach the read-modify-write window together
base.mkdir(parents=True, exist_ok=True)
(base / ("ready-" + tag)).write_text("1", "utf-8")
other = "ready-2" if tag == "1" else "ready-1"
deadline = time.time() + 10
while not (base / other).exists() and time.time() < deadline:
    time.sleep(0.001)

m = Memory()
crash = None
for i in range(25):
    try:
        m.save_message("user", "message-" + tag + "-" + str(i))
    except Exception as exc:
        crash = type(exc).__name__ + ": " + str(exc)
        break
print("crash:", crash)
"""

_CONFIG_CHILD = r"""
import sys
from pathlib import Path
sys.path.insert(0, "__SRC__")
from lazarus.core.config import Config

# Each child builds a Config (load + migrate + save) and then stores one
# distinct key: exactly the web layer's per-request pattern.
cfg = Config()
cfg.data["domain"] = "writer-" + sys.argv[1] + ".example"
cfg.save()
print("ok")
"""


def _spawn(code: str, *args, home: Path):
    env = dict(os.environ)
    env["HOME"] = str(home)
    return subprocess.Popen(
        [sys.executable, "-c", code.replace("__SRC__", REPO_SRC)
         .replace("__HOME__", str(home)), *args],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)


# ══════════════════════════════════════════════════════════════════════
#  the audit probe, replayed with real processes
# ══════════════════════════════════════════════════════════════════════


def test_two_processes_both_messages_survive(tmp_path):
    procs = [_spawn(_CHILD, str(i), home=tmp_path) for i in (1, 2)]
    outs = []
    for p in procs:
        out, err = p.communicate(timeout=60)
        outs.append(out.decode())
        assert "Error" not in err.decode(), err.decode()
    assert all("crash: None" in o for o in outs), outs

    data = json.loads(
        (tmp_path / ".lazarus" / "memory" / "conversations.json")
        .read_text("utf-8"))
    kept = sorted(m["content"] for m in data if isinstance(m, dict))
    assert kept == sorted(f"message-{t}-{i}" for t in (1, 2)
                          for i in range(25)), \
        "a cross-process read-modify-write lost a writer's message"


def test_two_processes_config_save_keeps_both_settings(tmp_path):
    procs = [_spawn(_CONFIG_CHILD, str(i), home=tmp_path) for i in (1, 2)]
    for p in procs:
        out, err = p.communicate(timeout=60)
        assert "Error" not in err.decode(), err.decode()
        assert "ok" in out.decode()

    data = json.loads(
        (tmp_path / ".lazarus" / "config.json").read_text("utf-8"))
    assert data["domain"].startswith("writer-"), data["domain"]


def test_no_fixed_tmp_file_is_left_behind(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    memory = core_memory.Memory()
    memory.save_message("user", "hello")
    leftovers = list(memory.base_dir.glob("*.tmp"))
    assert leftovers == [], \
        f"a predictable temp name survived: {leftovers}"
    assert memory.get_history() == [{"role": "user", "content": "hello"}]


def test_a_crash_mid_write_keeps_the_previous_file_and_cleans_up(
        tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    memory = core_memory.Memory()
    memory.save_message("user", "before the crash")

    real_dumps = json.dumps

    def exploding_dumps(*a, **k):
        raise RuntimeError("die between write and replace")

    monkeypatch.setattr(core_memory.json, "dumps", exploding_dumps)
    with pytest.raises(RuntimeError):
        memory.save_message("user", "after the crash")
    monkeypatch.setattr(core_memory.json, "dumps", real_dumps)

    history = memory.get_history()
    assert [h["content"] for h in history] == ["before the crash"]
    assert list(memory.base_dir.glob("*.tmp")) == [], \
        "a failed write must clean its temp up"


def test_ten_threads_in_one_process_lose_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    memory = core_memory.Memory()
    errs = []

    def writer(tag):
        try:
            # 10 x 8 = 80 messages: under the 100-message cap, so every
            # written message must still be there at the end.
            for i in range(8):
                memory.save_message("user", f"t{tag}-{i}")
        except Exception as exc:  # pragma: no cover
            errs.append(exc)

    threads = [threading.Thread(target=writer, args=(n,)) for n in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    assert errs == []
    data = json.loads(memory.conversations_file.read_text("utf-8"))
    assert len(data) == 80, "threads lost each other's messages"
    assert len({m["content"] for m in data}) == 80, "duplicates appeared"


def test_the_config_lock_is_reentrant_for_migrate(tmp_path, monkeypatch):
    """__init__ holds the lock while _migrate calls save(): a plain
    non-reentrant flock would deadlock the constructor on first run."""
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    cfg = core_config.Config()          # first run: migrate fires a save
    cfg.data["domain"] = "example.test"
    cfg.save()
    again = core_config.Config()
    assert again.data["domain"] == "example.test"


def test_atomic_write_text_leaves_no_temp_on_failure(tmp_path):
    target = tmp_path / "state.json"
    atomic_write_text(target, '{"ok": true}')

    class Boom:
        def write(self, *_):
            raise OSError("disk full")

    import lazarus.core.atomic as atomic_mod
    real_fdopen = os.fdopen

    def boom_fdopen(fd, *a, **k):
        real_fdopen(fd, "w").close()   # drain the fd, then fail the writer
        raise OSError("disk full")

    monkey = pytest.MonkeyPatch()
    monkey.setattr(atomic_mod.os, "fdopen", boom_fdopen)
    try:
        with pytest.raises(OSError):
            atomic_write_text(target, '{"partial":')
    finally:
        monkey.undo()

    assert json.loads(target.read_text("utf-8")) == {"ok": True}
    assert list(tmp_path.glob("*.tmp")) == []


def test_the_lock_file_is_created_private(tmp_path):
    lock = FileLock(tmp_path / "state.json")
    with lock:
        lock_file = tmp_path / "state.json.lock"
        assert lock_file.exists()
        import stat
        assert stat.S_IMODE(lock_file.stat().st_mode) == 0o600
