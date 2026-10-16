"""
EDT-JRN-007 -- a valid-JSON journal with a wrong ROOT TYPE must recover,
not crash.

The audit's repro: a journal file holding perfectly valid JSON `[]` (a
list where the editor writes an object) made `Editor(root)` die with
`AttributeError: 'list' object has no attribute 'get'`. The old loader
only caught `OSError`/`ValueError` and then called `data.get(...)`
unconditionally -- so a truncated/tampered journal that was still valid
JSON blocked restart/recovery entirely, contradicting the editor's own
promise that a corrupt journal never stops a build.

The remediation (schema-validate the root AND every entry; quarantine and
reset for ANY unrecognized shape) landed with the EDT-JRN-003 loader
(`_journal_is_trustworthy`). These probes lock that contract for exactly
the shapes the audit named -- `[]`, `{}`, `{"entries": "x"}`, non-dict
entries -- and pin the part the audit actually complained about: the
editor must come back up, keep the bad file for inspection, say why in a
`journal_reset` marker, and then WORK (create/undo) afterwards.
"""
import json
import os

from lazarus.engine.editor import Editor

JOURNAL = "editor_journal.json"


def _plant(root, payload) -> None:
    state = root / ".lazarus"
    state.mkdir(parents=True, exist_ok=True)
    with open(state / JOURNAL, "w", encoding="utf-8") as handle:
        json.dump(payload, handle)


def _rejected(state) -> bool:
    return any(n.startswith(JOURNAL + ".rejected-")
               for n in os.listdir(state))


def _assert_recovered(editor, root) -> None:
    marker = editor._entries[-1]
    assert marker["op"] == "journal_reset", \
        "a wrong-type journal must end in a reset marker"
    assert marker.get("note"), "the reset marker must say why"
    assert _rejected(root / ".lazarus"), \
        "the wrong-type journal must be quarantined, not destroyed"


# ─────────────────────── the shapes the audit named ────────────────────────


def test_a_list_root_journal_recovers_instead_of_crashing(tmp_path):
    """The audit's exact repro: valid JSON `[]` must not raise."""
    root = tmp_path / "proj"
    root.mkdir()
    _plant(root, [])

    editor = Editor(str(root))  # used to raise AttributeError

    _assert_recovered(editor, root)


def test_an_empty_object_journal_recovers(tmp_path):
    """`{}` has no root at all -- not a ledger this editor may execute."""
    root = tmp_path / "proj"
    root.mkdir()
    _plant(root, {})

    editor = Editor(str(root))

    _assert_recovered(editor, root)


def test_a_string_entries_field_recovers(tmp_path):
    """`{"entries": "x"}` -- right idea, wrong type for the entries."""
    root = tmp_path / "proj"
    root.mkdir()
    _plant(root, {"root": str(root), "entries": "x"})

    editor = Editor(str(root))

    _assert_recovered(editor, root)


def test_non_dict_entries_with_a_matching_root_recovers(tmp_path):
    """Entries that are not dicts are not replayable, root match or not."""
    root = tmp_path / "proj"
    root.mkdir()
    _plant(root, {"root": str(root),
                  "entries": [1, "delete everything", None, []]})

    editor = Editor(str(root))

    _assert_recovered(editor, root)


# ──────────────── the part the audit actually complained about ─────────────


def test_recovery_does_not_block_the_editor(tmp_path):
    """After a wrong-type journal, create and undo must work normally."""
    root = tmp_path / "proj"
    root.mkdir()
    _plant(root, [])

    editor = Editor(str(root))
    editor.create("app.py", "v1")
    editor.overwrite("app.py", "v2")
    editor.undo()

    assert editor.read("app.py") == "v1", \
        "recovery must leave a working editor, not a bricked one"
