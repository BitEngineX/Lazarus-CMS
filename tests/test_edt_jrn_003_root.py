"""
EDT-JRN-003 -- a journal from another root must never replay here.

The audit's repro: a valid journal written for project A (root A) ended up
in project B's state directory; the editor loaded its entries without
checking the recorded root against its own, and `undo()` replayed the
foreign entries against B's tree -- deleting a legitimate `victim.txt`
that belonged to B.

The remediation: the root is canonical (realpath on both sides), the
journal's shape is validated strictly (dict with a root and a list of
well-formed entries), and a mismatch is QUARANTINED (the foreign file is
moved aside, not executed and not silently destroyed) before the editor
starts a fresh journal.
"""
import json
import os

import pytest

from lazarus.engine.editor import Editor, EditorError


def _write_journal(state_dir: str, root: str, entries: list) -> None:
    os.makedirs(state_dir, exist_ok=True)
    with open(os.path.join(state_dir, "editor_journal.json"), "w",
              encoding="utf-8") as handle:
        json.dump({"root": root, "entries": entries}, handle)


def _delete_entry(path: str, backup: str | None = "0042_victim.txt") -> dict:
    return {"op": "delete", "path": path, "backup": backup,
            "at": "2026-01-01 00:00:00"}


# ─────────────────────────── the audit's repro ─────────────────────────────


def test_a_foreign_root_journal_is_quarantined_not_replayed(tmp_path):
    """undo() on project B must not execute project A's delete."""
    root_a = tmp_path / "project-a"
    root_b = tmp_path / "project-b"
    root_a.mkdir()
    root_b.mkdir()
    state_b = root_b / ".lazarus"
    _write_journal(str(state_b), str(root_a), [_delete_entry("victim.txt")])
    (root_b / "victim.txt").write_text("belongs to B", encoding="utf-8")

    editor = Editor(str(root_b))
    editor.undo()

    assert (root_b / "victim.txt").exists(), \
        "a foreign journal's delete was replayed against this tree"
    assert editor.read("victim.txt") == "belongs to B"


def test_a_foreign_root_journal_starts_fresh_with_a_marker(tmp_path):
    root_a = tmp_path / "a"
    root_b = tmp_path / "b"
    root_a.mkdir()
    root_b.mkdir()
    _write_journal(str(root_b / ".lazarus"), str(root_a),
                   [_delete_entry("x.txt")])

    editor = Editor(str(root_b))
    assert editor._entries, "a reset leaves a marker entry"
    assert editor._entries[-1]["op"] == "journal_reset"
    assert "root" in editor._entries[-1]["note"], \
        "the reset note must say why"


def test_the_quarantined_journal_is_kept_for_inspection(tmp_path):
    root_a = tmp_path / "a"
    root_b = tmp_path / "b"
    root_a.mkdir()
    root_b.mkdir()
    _write_journal(str(root_b / ".lazarus"), str(root_a),
                   [_delete_entry("x.txt")])

    Editor(str(root_b))

    rejects = [n for n in os.listdir(root_b / ".lazarus")
               if n.startswith("editor_journal.json")]
    assert any("rejected" in n for n in rejects), \
        "the foreign journal should be quarantined, not destroyed"


# ─────────────────────────── strict journal shape ──────────────────────────


def test_a_journal_that_is_not_an_object_is_reset(tmp_path):
    root = tmp_path / "proj"
    root.mkdir()
    os.makedirs(root / ".lazarus")
    with open(root / ".lazarus" / "editor_journal.json", "w",
              encoding="utf-8") as handle:
        json.dump([], handle)  # valid JSON, wrong shape

    editor = Editor(str(root))
    assert editor._entries[-1]["op"] == "journal_reset"


def test_a_journal_with_malformed_entries_is_reset(tmp_path):
    root = tmp_path / "proj"
    root.mkdir()
    _write_journal(str(root / ".lazarus"), str(root),
                   ["not an entry", {"op": 42}])

    editor = Editor(str(root))
    assert editor._entries[-1]["op"] == "journal_reset"


# ─────────────────────── the honest journal still works ────────────────────


def test_a_matching_root_journal_still_replays(tmp_path):
    root = tmp_path / "proj"
    root.mkdir()
    (root / "kept.txt").write_text("current", encoding="utf-8")

    editor = Editor(str(root))
    editor.overwrite("kept.txt", "edited")
    assert editor.read("kept.txt") == "edited"

    editor2 = Editor(str(root))
    editor2.undo()
    assert editor2.read("kept.txt") == "current"


def test_the_recorded_root_is_canonical(tmp_path):
    root = tmp_path / "proj"
    root.mkdir()
    editor = Editor(str(root))
    editor.create("a.txt", "x")
    data = json.loads(open(editor._journal_path, encoding="utf-8").read())
    assert os.path.realpath(data["root"]) == os.path.realpath(str(root))
