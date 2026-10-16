"""CORE-PERSIST-001 regression: ~/.lazarus/memory must be user-private.

Audit probe (docs/audit/subreports/01-core-persistence.md): with the stock
umask 022, Memory used to create 0755 ~/.lazarus/memory and 0644 data files,
so any local account that could traverse the service home could read the
conversation history and facts. Everything under the memory dir must now be
0700 / 0600 -- on creation, after migration of old files, and for the
.broken quarantine backups -- independent of the process umask.
"""
import os
import stat

import pytest

from lazarus.core.memory import Memory

pytestmark = pytest.mark.skipif(
    os.name != "posix", reason="POSIX permission bits")


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    old = os.umask(0o022)  # the audit's reproduction umask
    yield tmp_path
    os.umask(old)


def mode_of(path):
    return stat.S_IMODE(os.stat(path).st_mode)


def test_created_directory_and_files_are_private(home):
    """Fresh writes under umask 022: dir 0700, data files 0600, no leftovers."""
    memory = Memory()
    memory.save_message("user", "private conversation")
    memory.save_fact("token", "private-fact")

    assert mode_of(memory.base_dir) == 0o700
    assert mode_of(memory.conversations_file) == 0o600
    assert mode_of(memory.facts_file) == 0o600
    assert list(memory.base_dir.glob("*.tmp")) == []


def test_existing_world_readable_memory_is_migrated_on_startup(home):
    """An 'old version' layout (0755 dir, 0644 files) is tightened in-place,
    and the data survives the migration untouched."""
    base = home / ".lazarus" / "memory"
    base.mkdir(parents=True, exist_ok=True)
    base.chmod(0o755)
    conv = base / "conversations.json"
    facts = base / "facts.json"
    conv.write_text('[{"role": "user", "content": "private"}]', "utf-8")
    facts.write_text('{"k": {"value": "v"}}', "utf-8")
    conv.chmod(0o644)
    facts.chmod(0o644)

    memory = Memory()

    assert mode_of(memory.base_dir) == 0o700
    assert mode_of(conv) == 0o600
    assert mode_of(facts) == 0o600
    assert memory.get_history() == [{"role": "user", "content": "private"}]
    assert memory.get_fact("k") == "v"


def test_corrupt_backup_is_private_too(home):
    """The .broken quarantine of conversations.json holds the same private
    transcript as the data file, so it must be 0600 as well."""
    memory = Memory()
    memory.conversations_file.write_text("{not json", "utf-8")
    memory.conversations_file.chmod(0o644)

    assert memory.get_history() == []  # triggers the .broken quarantine
    broken = memory.conversations_file.with_suffix(".json.broken")
    assert broken.exists()
    assert mode_of(broken) == 0o600

    memory.save_message("user", "سلام")  # replaces the corrupt file
    assert mode_of(memory.conversations_file) == 0o600
