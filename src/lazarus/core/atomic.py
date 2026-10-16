"""
Safe persistence primitives for the core state files (Card 0 family).

The audit (CORE-PERSIST-002) showed why `Path.write_text` + a fixed
`.tmp` name is not enough once more than one process can write:

- a fixed temp name means two writers replace each other's temp file and
  one of them dies with `FileNotFoundError`;
- even with a unique temp, two processes that read the same snapshot,
  mutate, and write it back lose one writer's update, because nothing
  serialises the read-modify-write.

So this module provides the two pieces every core state file needs, and
nothing else:

- `atomic_write_text` -- a unique temp file (created 0600 by mkstemp) in
  the destination's directory, then `os.replace`. A crash mid-write can
  leave no half-written JSON and no predictable temp to collide over.
- `FileLock` -- a re-entrant per-thread lock backed by `fcntl.flock`, so
  the read, the mutate and the replace of one read-modify-write sit
  inside ONE cross-process critical section. Re-entrancy matters because
  `Config._migrate()` calls `save()` while `__init__` already holds the
  lock; a plain flock on a second fd would deadlock the same thread.

On platforms without fcntl (Windows) the cross-process half degrades to
the per-process lock only; the unique temp still removes the exception
race. Durability under power loss (fsync) is deliberately out of scope
here -- that is RISK-UNVERIFIED-002, an unverified finding, not this one.
"""
from __future__ import annotations

import os
import tempfile
import threading
from pathlib import Path

try:  # POSIX: the real cross-process lock
    import fcntl
except ImportError:  # pragma: no cover - Windows only
    fcntl = None


class FileLock:
    """A re-entrant per-thread lock, serialised across processes by flock."""

    def __init__(self, path: Path | str):
        self._path = Path(str(path) + ".lock")
        self._open_gate = threading.Lock()
        self._local = threading.local()

    # ── context manager ──────────────────────────────────────────────
    def __enter__(self) -> "FileLock":
        self.acquire()
        return self

    def __exit__(self, *exc) -> None:
        self.release()

    # ── locking ──────────────────────────────────────────────────────
    def acquire(self) -> None:
        depth = getattr(self._local, "depth", 0)
        if depth:
            # Same thread already holds it: nest without a second flock
            # (flock is per open file description -- a second exclusive
            # flock from this very thread would deadlock on itself).
            self._local.depth = depth + 1
            return
        self._open_gate.acquire()
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(str(self._path), os.O_CREAT | os.O_RDWR, 0o600)
        finally:
            self._open_gate.release()
        if fcntl is not None:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
            except OSError:  # pragma: no cover - exotic filesystems
                os.close(fd)
                raise
        self._local.fd = fd
        self._local.depth = 1

    def release(self) -> None:
        depth = getattr(self._local, "depth", 0)
        if depth == 0:
            return
        if depth > 1:
            self._local.depth = depth - 1
            return
        fd = getattr(self._local, "fd", None)
        if fd is not None:
            try:
                if fcntl is not None:
                    fcntl.flock(fd, fcntl.LOCK_UN)
            finally:
                os.close(fd)
        self._local.fd = None
        self._local.depth = 0


def atomic_write_text(path: Path | str, text: str) -> None:
    """
    Write `text` to `path` through a unique 0600 temp file + os.replace.

    The unique temp is the half of CORE-PERSIST-002 that survives even
    writers that never heard of the lock: no fixed name, so two writers
    cannot collide on `foo.json.tmp`, and the destination is replaced in
    one atomic step. Callers that read-modify-write must also hold the
    matching FileLock -- that is the other half, and it lives at the call
    site because only the caller knows what "read" means.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, tmp = tempfile.mkstemp(dir=str(path.parent),
                                   suffix=path.suffix + ".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
