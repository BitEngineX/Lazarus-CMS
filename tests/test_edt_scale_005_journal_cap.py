"""
EDT-SCALE-005 -- the journal itself is a bounded resource.

The audit's numbers: 251 entries, a 31KB journal, and every `_record`
rewriting the whole file -- unbounded growth on both counts, quadratic
accumulated I/O over a long build. Backups were already capped
(BACKUP_KEEP); the entries list behind them never was.

The fix: the journal keeps at most `JOURNAL_MAX_ENTRIES` (2 x BACKUP_KEEP,
so every backup the undo window can reach still has its entry). Oldest
entries are dropped, a monotone offset keeps `mark()`/`revert_to()`
absolute across trims, and the per-record rewrite cost is bounded by the
cap instead of growing with the build.
"""
from lazarus.engine.editor import Editor
from lazarus.engine import editor as editor_module


def test_the_journal_entry_count_is_capped(tmp_path):
    editor = Editor(str(tmp_path / "proj"))
    for index in range(editor_module.JOURNAL_MAX_ENTRIES + 50):
        editor.create(f"f{index:04}.txt", "x")
    assert len(editor._entries) <= editor_module.JOURNAL_MAX_ENTRIES, \
        f"the journal grew to {len(editor._entries)} entries"


def test_the_cap_leaves_room_for_the_undo_window(tmp_path):
    """The undo window (BACKUP_KEEP) survives the trimming."""
    assert editor_module.JOURNAL_MAX_ENTRIES >= 2 * editor_module.BACKUP_KEEP


def test_marks_stay_absolute_across_a_trim(tmp_path):
    """A savepoint taken before the trim still means the same mutation."""
    editor = Editor(str(tmp_path / "proj"))
    for index in range(editor_module.JOURNAL_MAX_ENTRIES - 5):
        editor.create(f"old{index:04}.txt", "x")
    mark = editor.mark()
    for index in range(30):
        editor.create(f"new{index:04}.txt", "x")
    undone = editor.revert_to(mark)
    assert len(undone) == 30, f"revert_to undid {len(undone)}: {undone[:5]}"
    assert not (tmp_path / "proj" / "new0000.txt").exists()
    assert (tmp_path / "proj" / "old0000.txt").exists()


def test_undo_still_restores_after_pressure(tmp_path):
    editor = Editor(str(tmp_path / "proj"))
    for index in range(editor_module.JOURNAL_MAX_ENTRIES + 10):
        editor.create(f"f{index:04}.txt", "x")
    editor.overwrite("f0000.txt", "changed")
    assert editor.read("f0000.txt") == "changed"
    editor.undo()
    assert editor.read("f0000.txt") == "x", \
        "the undo window broke under journal pressure"


def test_the_journal_file_is_bounded_in_bytes(tmp_path):
    """The per-record rewrite writes a bounded file, whatever the build length."""
    import os
    root = tmp_path / "proj"
    editor = Editor(str(root))
    for index in range(editor_module.JOURNAL_MAX_ENTRIES + 100):
        editor.create(f"f{index:04}.txt", "x")
    size = os.path.getsize(editor._journal_path)
    # 400 entries x ~150 bytes, plus generous headroom
    assert size < 120_000, f"the journal file grew to {size} bytes"
