"""Memory's corrupt-file contract (T5.5): a bad JSON is quarantined, not fatal."""
import json

from lazarus.core.memory import Memory


def test_corrupt_conversations_file_is_quarantined(tmp_path, monkeypatch):
    """A broken file used to raise on every read: the chat page 500'd forever."""
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    memory = Memory()
    memory.conversations_file.write_text("{not json", "utf-8")

    assert memory.get_history() == []
    backup = memory.conversations_file.with_suffix(".json.broken")
    assert backup.exists()
    assert backup.read_text("utf-8") == "{not json"


def test_memory_recovers_and_saves_after_corruption(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    memory = Memory()
    memory.conversations_file.write_text("]", "utf-8")

    memory.save_message("user", "سلام")
    assert memory.get_history() == [{"role": "user", "content": "سلام"}]


def test_malformed_entries_do_not_break_history(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    memory = Memory()
    memory.conversations_file.write_text(json.dumps(
        ["junk", {"role": "user", "content": "ok"}, {"role": "assistant"}]),
        "utf-8")

    assert memory.get_history() == [{"role": "user", "content": "ok"}]


def test_corrupt_facts_file_is_quarantined(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    memory = Memory()
    memory.facts_file.write_text("{", "utf-8")

    assert memory.get_all_facts() == {}
    assert memory.facts_file.with_suffix(".json.broken").exists()
