"""
Lazarus Engine - the file system the generated project is built into.

The compiler proves, statically, that no two instructions write the same
`fs:` path without an explicit EXTEND. This module is where that proof becomes
an enforced rule at runtime, because two things the compiler cannot see are
true once execution starts: the text being written was produced by a language
model, and the executor is a program that could be wrong.

So every mutation here is:

  * **confined** - it lands under one root, or it is refused. Not clamped, not
    sanitised into something nearby; refused, with nothing changed.
  * **atomic** - a temp file and `os.replace`, so an interrupt cannot leave a
    half-written source file that imports cleanly for the first 300 lines.
  * **write-once** - `create` refuses a path that exists. Overwriting is a
    separate, named call, which is what makes an accidental clobber impossible
    rather than unlikely.
  * **reversible** - the previous bytes go into a journal on disk before the
    new bytes go into the file. A build that goes wrong at file 41 of 58 is
    undone by `rollback()`, not by hand.

The journal is on disk rather than in memory on purpose. A crash is exactly
when reversibility matters, and an in-process undo list dies with the process
that needed it.

This module makes no API calls and knows nothing about prompts. It is the
storage layer the executor is built on, and it is fully testable offline.
"""

from __future__ import annotations

import json
import os
import shutil
import stat as stat_module
import time
from itertools import count

from .lib import atomic_write

# ══════════════════════════════════════════════════════════════════════
#  What a path is not allowed to be
# ══════════════════════════════════════════════════════════════════════

# Windows resolves these to devices no matter which directory they appear in,
# so `output/CON` is not a file inside the sandbox - it is the console. The
# check applies on every platform: a project generated on Linux should still
# be checkoutable on Windows, and a file named `aux.py` makes it not.
_RESERVED = {"con", "prn", "aux", "nul",
             *(f"com{n}" for n in range(1, 10)),
             *(f"lpt{n}" for n in range(1, 10))}

# `:` would open an alternate data stream on NTFS; the rest are rejected by
# one filesystem or another, and control characters are never intentional.
_FORBIDDEN = set('<>:"|?*') | {chr(c) for c in range(32)}

# A model that has lost the thread can emit a very large file. These bound the
# damage rather than describe an expectation: real source files are far below.
MAX_FILE_BYTES = 2_000_000
MAX_FILES = 2_000

JOURNAL_NAME = "editor_journal.json"

# Descriptor-safe confinement (EDT-PATH-002) needs POSIX openat semantics:
# O_NOFOLLOW refuses a link component at open time and O_DIRECTORY keeps the
# parent walk on directories only. Where both exist, writes land by rename()
# inside a pinned directory fd -- a parent swapped to a symlink between
# preflight and write cannot redirect them, because the fd IS the parent the
# preflight vetted. On platforms without these flags the editor keeps its
# historical preflight-only checks; that platform limitation is documented in
# the file's project-map entry.
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_DESCRIPTOR_SAFE = bool(_NOFOLLOW) and bool(_O_DIRECTORY)
_TMP_SEQ = count()


class EditorError(RuntimeError):
    """A file operation was refused. Nothing on disk changed."""


def _vet_relative(path: str) -> str:
    """
    Check a project-relative path and return it normalised with `/`.

    Raises rather than returning None: a refused write is a bug in the caller
    or a compromised model reply, and both deserve a stack trace naming the
    path instead of a falsy return that the next line ignores.
    """
    if not isinstance(path, str) or not path.strip():
        raise EditorError("empty path")

    text = path.replace("\\", "/").strip()
    if text.startswith("/"):
        raise EditorError(f"absolute path: {path}")
    if len(text) > 1 and text[1] == ":":
        raise EditorError(f"drive-qualified path: {path}")

    parts = [p for p in text.split("/") if p not in ("", ".")]
    if not parts:
        raise EditorError(f"path names no file: {path}")

    for part in parts:
        if part == "..":
            raise EditorError(f"path climbs out of the project: {path}")
        bad = _FORBIDDEN.intersection(part)
        if bad:
            raise EditorError(
                f"illegal character {sorted(bad)[0]!r} in path: {path}")
        if part != part.rstrip(". "):
            raise EditorError(f"segment ends in a dot or space: {path}")
        if part.split(".")[0].lower() in _RESERVED:
            raise EditorError(f"reserved device name in path: {path}")

    if len(parts) > 24:
        raise EditorError(f"path nested absurdly deep: {path}")
    return "/".join(parts)


# ══════════════════════════════════════════════════════════════════════
#  The editor
# ══════════════════════════════════════════════════════════════════════

# How many backups the editor keeps for undo. The journal may still reference
# older ones, but an undo beyond this window is past the tool's promise -- and
# without a bound, a project built many times would keep every previous
# version of every file forever. Sized to cover a whole reference build
# (~160 journal entries) plus headroom, so a full rollback still works.
BACKUP_KEEP = 200

# EDT-SCALE-005: the journal itself is a bounded resource. The audit caught
# it at 251 entries / 31KB with the whole file rewritten per record --
# unbounded growth, quadratic accumulated I/O. Entries beyond the undo
# window are dead weight (their backups are already pruned), so the journal
# keeps at most twice the window: every backup an undo can reach still has
# its entry, and the per-record rewrite writes a bounded file whatever the
# build's length.
JOURNAL_MAX_ENTRIES = 2 * BACKUP_KEEP


class Editor:
    """
    Every file operation the build is allowed to perform, and no others.

    One instance owns one project directory. Paths are always given relative
    to that directory, in `/` form, exactly as they appear in the compiler's
    `fs:` addresses - so `fs:backend/models/post.py` becomes
    `editor.create("backend/models/post.py", text)` with no translation step
    where a bug could hide.
    """

    def __init__(self, root: str, *, journal: bool = True) -> None:
        self.root = os.path.abspath(os.path.expanduser(root))
        self._journal_on = journal
        # EDT-SCALE-005: how many entries the cap has dropped from the front
        # of the journal. mark()/revert_to() speak in ABSOLUTE entry counts,
        # so the offset keeps savepoints meaningful across trims.
        self._journal_offset = 0
        self._state_dir = os.path.join(self.root, ".lazarus")
        self._journal_path = os.path.join(self._state_dir, JOURNAL_NAME)
        self._backup_dir = os.path.join(self._state_dir, "backups")
        os.makedirs(self.root, exist_ok=True)
        self._entries: list[dict] = []
        if self._journal_on:
            self._load_journal()

    # ─────────────────────────── addressing ───────────────────────────

    def _full(self, path: str) -> str:
        """
        The absolute path, proven to be inside the project.

        `Tools._resolve` did this with `Path.resolve()` and a parent check,
        which is right about symlinks pointing outward and silent about a
        symlink that stays inside - a link at `frontend/src` aimed at
        `backend/` means writing a React component overwrites a Flask module,
        and the containment check is perfectly happy about it. So no component
        of the path may be a link at all. The project is generated from
        nothing; it has no legitimate reason to contain one.
        """
        relative = _vet_relative(path)
        current = self.root
        for part in relative.split("/"):
            current = os.path.join(current, part)
            if os.path.islink(current):
                raise EditorError(f"symlink in path, refused: {path}")

        # Belt and braces: even with no link found above, confirm the result
        # is under the root. A race between the walk and the write would have
        # to beat this too.
        full = os.path.abspath(current)
        base = os.path.abspath(self.root)
        if full != base and not full.startswith(base + os.sep):
            raise EditorError(f"path escapes the project: {path}")
        if os.path.commonpath([full, os.path.abspath(self._state_dir)]) == \
                os.path.abspath(self._state_dir):
            raise EditorError(f"path is inside the editor's own state: {path}")
        return full

    # ───────────── descriptor-safe confinement (EDT-PATH-002) ─────────────

    def _open_parent(self, path: str):
        """
        The directory fd of `path`'s final component's parent, walked one
        component at a time under O_NOFOLLOW, plus that component's name.

        A text path can only promise what the filesystem held when the check
        ran; a directory fd pins the actual inode chain the write will land
        in. Missing intermediate directories are created as the walk descends
        (mkdir under dir_fd, preserving `_put`'s old makedirs behaviour), and
        any component that is a link fails the open with ELOOP -- the same
        refusal `_full()` gives at preflight time, now enforced at write time.
        """
        relative = _vet_relative(path)
        parts = relative.split("/")
        if ".lazarus" in parts:
            raise EditorError(f"path is inside the editor's own state: {path}")
        try:
            fd = os.open(self.root, os.O_RDONLY | _O_DIRECTORY | _NOFOLLOW)
        except OSError as exc:
            raise EditorError(f"project root is not a safe directory: {path}") from exc
        for part in parts[:-1]:
            try:
                nested = os.open(part, os.O_RDONLY | _O_DIRECTORY | _NOFOLLOW,
                                 dir_fd=fd)
            except FileNotFoundError:
                try:
                    os.mkdir(part, 0o777, dir_fd=fd)
                except FileExistsError:
                    pass  # someone created it first; opening below decides
                try:
                    nested = os.open(part, os.O_RDONLY | _O_DIRECTORY
                                     | _NOFOLLOW, dir_fd=fd)
                except OSError as exc:
                    os.close(fd)
                    raise EditorError(
                        f"symlink in path, refused: {path}") from exc
            except OSError as exc:
                os.close(fd)
                raise EditorError(f"symlink in path, refused: {path}") from exc
            os.close(fd)
            fd = nested
        return fd, parts[-1]

    def _stat_entry(self, parent_fd, name):
        """None (absent), 'file' or 'link' for `name` inside the directory
        fd -- never following a link to decide."""
        try:
            st = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        except FileNotFoundError:
            return None
        return "link" if stat_module.S_ISLNK(st.st_mode) else "file"

    def _confined_read_bytes(self, parent_fd, name, path):
        """The entry's bytes through the pinned directory fd, links refused."""
        try:
            fd = os.open(name, os.O_RDONLY | _NOFOLLOW, dir_fd=parent_fd)
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise EditorError(f"symlink in path, refused: {path}") from exc
        with os.fdopen(fd, "rb") as handle:
            return handle.read()

    def _write_confined(self, parent_fd, name, text, path) -> None:
        """Land `text` by rename() inside the pinned directory (EDT-PATH-002).

        The temp is created O_CREAT|O_EXCL|O_NOFOLLOW on the same dir_fd at
        0600 (the mode the mkstemp it replaces always produced), written, then
        os.replace'd onto the final name with both dir_fds pinned. rename()
        swaps the directory entry itself and never follows a symlink
        destination, so a parent swapped to a link after preflight cannot
        redirect the bytes: this fd is the parent the preflight vetted.
        """
        tmp = f".{name}.tmp{os.getpid()}x{next(_TMP_SEQ)}"
        fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | _NOFOLLOW,
                     0o600, dir_fd=parent_fd)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
            os.replace(tmp, name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
        except BaseException:
            try:
                os.unlink(tmp, dir_fd=parent_fd)
            except OSError:
                pass
            raise

    def _back_up_fd(self, parent_fd, name, path, *, existed):
        """Copy the current bytes aside through the pinned directory fd.
        Returns None when there was nothing to save."""
        if not self._journal_on or not existed:
            return None
        data = self._confined_read_bytes(parent_fd, name, path)
        if data is None:
            return None
        os.makedirs(self._backup_dir, exist_ok=True)
        backup_name = f"{len(self._entries):04d}_{path.replace('/', '__')}"
        with open(os.path.join(self._backup_dir, backup_name), "wb") as handle:
            handle.write(data)
        return backup_name

    # ──────────────────────────── reading ─────────────────────────────

    def exists(self, path: str) -> bool:
        if _DESCRIPTOR_SAFE:
            parent_fd, name = self._open_parent(path)
            try:
                return self._stat_entry(parent_fd, name) == "file"
            finally:
                os.close(parent_fd)
        try:
            return os.path.isfile(self._full(path))
        except EditorError:
            return False

    def read(self, path: str) -> str:
        if _DESCRIPTOR_SAFE:
            parent_fd, name = self._open_parent(path)
            try:
                if self._stat_entry(parent_fd, name) != "file":
                    raise EditorError(f"no such file: {path}")
                data = self._confined_read_bytes(parent_fd, name, path)
            finally:
                os.close(parent_fd)
            return data.decode("utf-8")
        full = self._full(path)
        if not os.path.isfile(full):
            raise EditorError(f"no such file: {path}")
        with open(full, "r", encoding="utf-8") as handle:
            return handle.read()

    def read_or_none(self, path: str) -> str | None:
        """The file's text, or None if it is not there.

        The assembler asks this when rendering an EXTEND: an absent file is an
        ordinary answer there, not an error, because a dry run legitimately
        has nothing on disk yet.
        """
        try:
            return self.read(path)
        except EditorError:
            return None

    def files(self) -> list[str]:
        """Every project file, relative and sorted. The editor's own state
        directory is not part of the project and is never listed."""
        found = []
        for folder, dirs, names in os.walk(self.root):
            dirs[:] = [d for d in dirs if d != ".lazarus"]
            for name in names:
                full = os.path.join(folder, name)
                found.append(os.path.relpath(full, self.root).replace("\\", "/"))
        return sorted(found)

    # ──────────────────────────── journal ─────────────────────────────

    def _load_journal(self) -> None:
        if not os.path.isfile(self._journal_path):
            return
        try:
            with open(self._journal_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            data = None
        if not self._journal_is_trustworthy(data):
            # EDT-JRN-003: a journal that was written for another root --
            # or that is not the shape this editor writes -- must never be
            # replayed here: the audit's repro deleted a legitimate
            # victim.txt by undoing a foreign project's entry. Quarantine
            # the file for inspection, then start fresh and say why.
            self._quarantine_journal()
            reason = ("previous journal was unreadable"
                      if data is None else
                      "previous journal was written for another root or "
                      "has an unrecognized shape")
            self._entries = [{"op": "journal_reset", "path": "",
                              "backup": None, "at": _stamp(),
                              "note": reason}]
            return
        self._entries = data.get("entries") or []

    def _journal_is_trustworthy(self, data) -> bool:
        """
        The strict shape a replayable journal must have (EDT-JRN-003).

        An object whose `root` is this project (compared by realpath, so a
        moved-but-same project still matches) and whose entries are all
        dicts carrying a string `op` and a string `path`. Anything else --
        a list, a foreign root, an entry that is not an entry -- is not a
        ledger this editor may execute against this tree.
        """
        if not isinstance(data, dict):
            return False
        recorded = data.get("root")
        if not isinstance(recorded, str) or not recorded:
            return False
        try:
            if os.path.realpath(recorded) != os.path.realpath(self.root):
                return False
        except OSError:
            return False
        entries = data.get("entries")
        if not isinstance(entries, list):
            return False
        for entry in entries:
            if not isinstance(entry, dict):
                return False
            if not isinstance(entry.get("op"), str) \
                    or not isinstance(entry.get("path"), str):
                return False
        return True

    def _quarantine_journal(self) -> None:
        """Move the rejected journal aside, keeping it for inspection."""
        try:
            stamp = _stamp().replace(" ", "_").replace(":", "")
            os.replace(self._journal_path, os.path.join(
                self._state_dir, f"editor_journal.json.rejected-{stamp}"))
        except OSError:
            pass  # a journal we cannot even move is one we will overwrite

    def _record(self, op: str, path: str, backup: str | None) -> None:
        if not self._journal_on:
            return
        self._entries.append({"op": op, "path": path, "backup": backup,
                              "at": _stamp()})
        # EDT-SCALE-005: the journal is capped -- oldest entries leave first
        # (their backups are already pruned), and the offset keeps absolute
        # savepoints meaningful.
        dropped = len(self._entries) - JOURNAL_MAX_ENTRIES
        if dropped > 0:
            self._journal_offset += dropped
            self._entries = self._entries[dropped:]
        os.makedirs(self._state_dir, exist_ok=True)
        atomic_write(self._journal_path,
                      json.dumps({"root": self.root,
                                  "offset": self._journal_offset,
                                  "entries": self._entries},
                                 indent=2, ensure_ascii=False))
        self._prune_backups()

    def _prune_backups(self) -> None:
        """Forget backups no undo within the window can reach.

        The journal is the ledger and keeps every entry; the backup *bytes*
        are the expensive part. Keeping only the backups the most recent
        `BACKUP_KEEP` entries reference bounds the disk without shrinking
        what an undo of the last few operations can restore.
        """
        keep = {e.get("backup") for e in self._entries[-BACKUP_KEEP:]
                if e.get("backup")}
        try:
            for name in os.listdir(self._backup_dir):
                if name not in keep:
                    os.unlink(os.path.join(self._backup_dir, name))
        except OSError:
            pass  # a backup dir that cannot be read is not worth failing over

    def _back_up(self, path: str, full: str) -> str | None:
        """Copy a file's current bytes aside and return the backup's name.

        Returns None when there is nothing to save, which is what makes an
        undo of a `create` a delete rather than a restore.
        """
        if not self._journal_on or not os.path.isfile(full):
            return None
        os.makedirs(self._backup_dir, exist_ok=True)
        name = f"{len(self._entries):04d}_{path.replace('/', '__')}"
        shutil.copy2(full, os.path.join(self._backup_dir, name))
        return name

    @property
    def journal(self) -> list[dict]:
        """The mutations so far, oldest first. A copy: callers report on this,
        they do not edit it."""
        return [dict(entry) for entry in self._entries]

    # ──────────────────────────── writing ─────────────────────────────

    def _check_room(self, text: str, path: str, *, new_file: bool) -> None:
        if not isinstance(text, str):
            raise EditorError(f"content for {path} is {type(text).__name__}, "
                              f"not text")
        size = len(text.encode("utf-8"))
        if size > MAX_FILE_BYTES:
            raise EditorError(f"{path} is {size:,} bytes, over the "
                              f"{MAX_FILE_BYTES:,} limit")
        if new_file and len(self.files()) >= MAX_FILES:
            raise EditorError(f"project already holds {MAX_FILES} files")

    def _put(self, path: str, full: str, text: str, op: str) -> None:
        """The single point where bytes reach the disk.

        On POSIX this is descriptor-confined (EDT-PATH-002): the parent chain
        is walked under O_NOFOLLOW, the previous bytes (if any) are backed up
        through that same fd, and the new bytes land by rename() inside it.
        The audit's race -- a parent directory swapped to a symlink between
        `_full()` and the write -- now dies right here, because the fd pins
        the directory the preflight actually vetted. The existence decisions
        (create refuses an existing entry, extend requires one) are re-made
        under the fd, so they cannot race the write either. On platforms
        without openat/O_NOFOLLOW the historical preflight-only path remains.
        """
        if _DESCRIPTOR_SAFE:
            parent_fd, name = self._open_parent(path)
            try:
                state = self._stat_entry(parent_fd, name)
                if state == "link":
                    raise EditorError(f"symlink in path, refused: {path}")
                if op == "create" and state is not None:
                    raise EditorError(f"already exists: {path} "
                                      "(use overwrite() or extend() to change it)")
                if op == "extend" and state is None:
                    raise EditorError(
                        f"cannot extend a file that is not there: {path}")
                backup = self._back_up_fd(parent_fd, name, path,
                                          existed=state == "file")
                self._write_confined(parent_fd, name, text, path)
                self._record(op, path, backup)
            finally:
                os.close(parent_fd)
            return
        backup = self._back_up(path, full)
        os.makedirs(os.path.dirname(full) or self.root, exist_ok=True)
        atomic_write(full, text)
        self._record(op, path, backup)

    def create(self, path: str, text: str) -> str:
        """
        Write a file that does not exist yet.

        This is the normal call, and it refuses an existing path on purpose.
        The compiler already guarantees one writer per `fs:` address, so a
        `create` landing on something is not a file to overwrite - it is proof
        that the program being executed is not the program that was verified.
        """
        full = self._full(path)
        if os.path.exists(full):
            raise EditorError(f"already exists: {path} "
                              f"(use overwrite() or extend() to change it)")
        self._check_room(text, path, new_file=True)
        self._put(path, full, text, "create")
        return path

    def overwrite(self, path: str, text: str) -> str:
        """Replace a file's entire contents. The old bytes go to the journal
        first, so this is undoable like everything else."""
        full = self._full(path)
        self._check_room(text, path, new_file=not os.path.exists(full))
        self._put(path, full, text, "overwrite" if os.path.exists(full)
                  else "create")
        return path

    def extend(self, path: str, text: str) -> str:
        """
        Append to a file, which is what the ISA's EXTEND means on disk.

        The assembler renders an EXTEND two ways: with the file so far quoted
        back, in which case the model returns the whole file and the executor
        calls `overwrite`; or without it, in which case the model returns only
        the new part and the executor calls this.
        """
        full = self._full(path)
        if not os.path.isfile(full):
            raise EditorError(f"cannot extend a file that is not there: {path}")
        current = self.read(path)
        joiner = "" if current.endswith("\n") or not current else "\n"
        self._check_room(current + joiner + text, path, new_file=False)
        self._put(path, full, current + joiner + text, "extend")
        return path

    def delete(self, path: str) -> str:
        if _DESCRIPTOR_SAFE:
            parent_fd, name = self._open_parent(path)
            try:
                if self._stat_entry(parent_fd, name) != "file":
                    raise EditorError(f"no such file: {path}")
                backup = self._back_up_fd(parent_fd, name, path, existed=True)
                os.unlink(name, dir_fd=parent_fd)
            finally:
                os.close(parent_fd)
            self._record("delete", path, backup)
            return path
        full = self._full(path)
        if not os.path.isfile(full):
            raise EditorError(f"no such file: {path}")
        backup = self._back_up(path, full)
        os.unlink(full)
        self._record("delete", path, backup)
        return path

    # ─────────────────────────── reversing ────────────────────────────

    def undo(self, count: int = 1) -> list[str]:
        """
        Reverse the last `count` mutations, newest first.

        Newest first is not a detail. Two writes to one file leave two journal
        entries, and replaying them in the order they happened would restore
        the older backup last - leaving the file at the state before the first
        write, having claimed to undo only the second.
        """
        if not self._journal_on:
            raise EditorError("this editor was opened with journalling off")

        undone = []
        for _ in range(max(0, count)):
            entry = next((e for e in reversed(self._entries)
                          if e.get("op") in ("create", "overwrite", "extend",
                                             "delete")), None)
            if entry is None:
                break
            self._reverse(entry)
            self._entries.remove(entry)
            undone.append(entry["path"])

        os.makedirs(self._state_dir, exist_ok=True)
        atomic_write(self._journal_path,
                      json.dumps({"root": self.root, "entries": self._entries},
                                 indent=2, ensure_ascii=False))
        return undone

    def rollback(self) -> list[str]:
        """Undo everything this journal knows about, back to the state the
        project was in before the build started.

        If a backup is missing (pruned because it was older than BACKUP_KEEP),
        the rollback stops and returns what was successfully undone. This
        prevents an EditorError from leaving the project in a half-rolled-back
        state.
        """
        undone = []
        for entry in reversed(self._entries):
            try:
                self._reverse(entry)
            except EditorError as exc:
                if "backup" in str(exc).lower() and "missing" in str(exc).lower():
                    # Backup was pruned; cannot undo further.
                    break
                raise
            self._entries.remove(entry)
            undone.append(entry["path"])

        os.makedirs(self._state_dir, exist_ok=True)
        atomic_write(self._journal_path,
                      json.dumps({"root": self.root, "entries": self._entries},
                                 indent=2, ensure_ascii=False))
        return undone

    # ─────────────────────────── savepoints ───────────────────────────

    def mark(self) -> int:
        """
        A savepoint, to be handed back to `revert_to`.

        One instruction is not one file. A split EMIT writes a file and then
        extends it, and REGISTER_ROUTE edits a factory that already exists -
        so `undo(1)` after a failed check would undo part of an instruction
        and leave the rest, which is worse than not undoing at all. Bracketing
        the instruction between `mark()` and `revert_to()` makes the unit of
        reversal the instruction, which is the unit the program is written in.

        This is also what a CHECKPOINT is on disk: mark at the barrier, and if
        anything before the next one fails its checks, revert to it.

        The value is ABSOLUTE (EDT-SCALE-005): trimmed entries count too, via
        the journal offset, so a savepoint survives the cap trimming the list
        in front of it.
        """
        return self._journal_offset + len(self._entries)

    def revert_to(self, mark: int) -> list[str]:
        """Undo every mutation made since `mark` (absolute, see `mark`)."""
        if mark < 0:
            raise EditorError(f"not a savepoint: {mark}")
        now = self._journal_offset + len(self._entries)
        if mark > now:
            raise EditorError(
                f"savepoint {mark} is ahead of the journal ({now} "
                f"entries); it belongs to a build that was already rolled back")
        return self.undo(now - mark)

    def _reverse(self, entry: dict) -> None:
        backup = entry.get("backup")

        if _DESCRIPTOR_SAFE:
            if backup is None:
                # Nothing was there before, so the reverse of writing it is
                # to remove it. A file already gone is the desired end state,
                # not a failure - undo has to be safe to run twice.
                parent_fd, name = self._open_parent(entry["path"])
                try:
                    if self._stat_entry(parent_fd, name) == "file":
                        os.unlink(name, dir_fd=parent_fd)
                finally:
                    os.close(parent_fd)
                return
            source = os.path.join(self._backup_dir, backup)
            if not os.path.isfile(source):
                raise EditorError(f"backup for {entry['path']} is missing; "
                                  f"cannot undo without inventing its contents")
            with open(source, "rb") as handle:
                data = handle.read()
            parent_fd, name = self._open_parent(entry["path"])
            try:
                self._write_confined(parent_fd, name,
                                     data.decode("utf-8"), entry["path"])
            finally:
                os.close(parent_fd)
            return

        full = self._full(entry["path"])
        if backup is None:
            # Nothing was there before, so the reverse of writing it is to
            # remove it. A file already gone is the desired end state, not a
            # failure - undo has to be safe to run twice.
            if os.path.isfile(full):
                os.unlink(full)
            return

        source = os.path.join(self._backup_dir, backup)
        if not os.path.isfile(source):
            raise EditorError(f"backup for {entry['path']} is missing; "
                              f"cannot undo without inventing its contents")
        os.makedirs(os.path.dirname(full) or self.root, exist_ok=True)
        shutil.copy2(source, full)

    # ──────────────────────────── reporting ───────────────────────────

    def report(self) -> dict:
        """What the build did to the disk, for the executor to print."""
        counts: dict[str, int] = {}
        for entry in self._entries:
            counts[entry["op"]] = counts.get(entry["op"], 0) + 1
        files = self.files()
        return {
            "root": self.root,
            "files": len(files),
            "bytes": sum(os.path.getsize(os.path.join(self.root, f))
                         for f in files),
            "mutations": len(self._entries),
            "by_op": counts,
        }


def _stamp() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")



