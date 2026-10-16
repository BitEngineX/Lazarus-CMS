"""Memory - persistent storage for conversations and knowledge"""
import json
import logging
import os
import tempfile
import threading
import time
from pathlib import Path

from .atomic import FileLock, atomic_write_text


# One lock for every instance: the web layer constructs a fresh `Memory()`
# per call, so a per-instance lock would let two threads read-modify-write
# the same file concurrently and lose messages. A module-level lock serialises
# them all within this process.
_LOCK = threading.Lock()

# CORE-PERSIST-001: conversations and facts can hold private material, so
# everything under ~/.lazarus/memory is user-only -- directory 0o700, data/
# backup/temp files 0o600 -- enforced on creation AND migrated on every
# startup, independent of the process umask.
_PRIVATE_DIR_MODE = 0o700
_PRIVATE_FILE_MODE = 0o600

log = logging.getLogger(__name__)


def _file_lock(path: Path) -> FileLock:
    """The cross-process lock for one state file (CORE-PERSIST-002).

    The web layer may run several WSGI worker processes against the same
    `~/.lazarus`; a process-local threading.Lock cannot see the others.
    The lock file is stable (`<file>.lock`), so every writer in every
    process queues on the same flock and a read-modify-write can no
    longer lose one writer's update.
    """
    return FileLock(path)


class Memory:
    """
    Persistent memory - stores conversations and facts.
    Like hard drive in a computer.
    """

    def __init__(self):
        self.base_dir = Path.home() / ".lazarus" / "memory"
        # mkdir's `mode` is masked by the process umask, so an explicit chmod
        # is the only real guarantee of 0o700 -- including for a directory an
        # older version may have created world-readable (0755).
        self.base_dir.mkdir(parents=True, exist_ok=True, mode=_PRIVATE_DIR_MODE)
        self._enforce_private_mode(self.base_dir, _PRIVATE_DIR_MODE)
        self.conversations_file = self.base_dir / "conversations.json"
        self.facts_file = self.base_dir / "facts.json"
        # Startup migration: files left by older versions carry 0o644
        # (conversations.json / facts.json plus their .broken/.tmp siblings).
        for legacy in sorted(self.base_dir.glob("*.json*")):
            self._enforce_private_mode(legacy, _PRIVATE_FILE_MODE)

    @staticmethod
    def _enforce_private_mode(path, mode):
        """chmod `path` to `mode`, tolerating filesystems that refuse it."""
        if os.name != "posix":
            return
        try:
            path.chmod(mode)
        except OSError as exc:
            log.warning("could not enforce mode %o on %s: %s", mode, path, exc)

    def _load_json(self, path, default):
        """
        The file's JSON, or `default` after quarantining a corrupt one.

        The config.py contract, applied to memory: a file that died mid-write
        (or was hand-edited badly) must not turn every later read into a 500
        -- the chat page would stay broken until someone deleted the file by
        hand. The corrupt bytes get a `.broken` backup, the reader starts
        fresh, and the transcript that survived is what the next write keeps.
        """
        if not path.exists():
            return default
        try:
            return json.loads(path.read_text("utf-8"))
        except (OSError, ValueError):
            backup = path.with_suffix(path.suffix + ".broken")
            try:
                self._private_write_text(backup, path.read_text("utf-8"))
            except OSError:
                pass
            return default

    def _load_conversations(self):
        data = self._load_json(self.conversations_file, [])
        return data if isinstance(data, list) else []

    def _private_write_text(self, path, text):
        """Atomically write `text` to `path` with mode 0o600, umask-proof.

        mkstemp creates the temp inside `path.parent` (same filesystem, so the
        rename stays atomic) already at 0o600, and the renamed destination
        inherits that mode -- private history is never briefly world-readable,
        neither as the temp nor as the final file (CORE-PERSIST-001).
        """
        fd, tmp_name = tempfile.mkstemp(
            dir=path.parent, prefix=path.name + ".", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp:
                tmp.write(text)
            os.replace(tmp_name, path)
        except BaseException:
            # cleanup must also cover KeyboardInterrupt/SystemExit: a leftover
            # temp is harmless (0o600, .json*.tmp), but tidiness is free here.
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

    def _atomic_write(self, path, data):
        """Write via a unique temp file + rename, so a crash mid-write can
        never leave a truncated JSON behind -- and two processes can never
        collide on one fixed `.tmp` name (CORE-PERSIST-002, the shared
        SEC↔STATE helper). The temp is born 0600 and the rename carries
        that mode to the destination, so the file is private the whole
        time (CORE-PERSIST-001)."""
        atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False))

    def _load_facts(self):
        data = self._load_json(self.facts_file, {})
        if not isinstance(data, dict):
            return {}
        # CORE-PERSIST-004: only well-formed records survive. A hand-edited
        # `{"bad": "not-a-record"}` used to TypeError every facts consumer
        # (string indices); dropping the malformed records keeps the good
        # facts and lets the next save_fact persist the cleaned set.
        return {k: v for k, v in data.items()
                if isinstance(v, dict) and "value" in v}

    def save_message(self, role, content):
        """Save a message to conversation history"""
        with _LOCK, _file_lock(self.conversations_file):
            conversations = self._load_conversations()
            conversations.append({
                "role": role,
                "content": content,
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            })
            # Keep last 100 messages
            conversations = conversations[-100:]
            self._atomic_write(self.conversations_file, conversations)

    def get_history(self, limit=20):
        """Get recent conversation history"""
        conversations = self._load_conversations()
        return [{"role": m["role"], "content": m["content"]}
                for m in conversations[-limit:]
                if isinstance(m, dict) and "role" in m and "content" in m]

    def save_fact(self, key, value):
        """Save a fact (like user preferences)"""
        with _LOCK, _file_lock(self.facts_file):
            facts = self._load_facts()
            facts[key] = {"value": value, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
            self._atomic_write(self.facts_file, facts)

    def get_fact(self, key):
        """Get a saved fact"""
        facts = self._load_facts()
        if key in facts:
            return facts[key]["value"]
        return None

    def get_all_facts(self):
        """Get all saved facts"""
        facts = self._load_facts()
        return {k: v["value"] for k, v in facts.items()}

    def clear(self):
        """Clear all memory"""
        with _LOCK, _file_lock(self.conversations_file), \
                _file_lock(self.facts_file):
            self._atomic_write(self.conversations_file, [])
            self._atomic_write(self.facts_file, {})
