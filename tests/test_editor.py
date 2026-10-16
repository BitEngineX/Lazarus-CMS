"""
The editor's behavioral contract: confined, atomic, write-once, reversible.

The editor is the only code allowed to touch the generated project, and the
zone-3 review found that none of those four promises had ever been proven --
`rollback/undo/mark/revert_to/delete` had zero product callers and zero tests.
These tests hold the module to its own docstring: every refusal must change
nothing on disk, every mutation must land whole, and every mutation must be
undoable through the journal it paid for.
"""
import json
import os

import pytest

from lazarus.engine import editor as editor_mod
from lazarus.engine.editor import Editor, EditorError, JOURNAL_NAME


@pytest.fixture
def root(tmp_path):
    """An empty project directory for one Editor."""
    return str(tmp_path / "project")


@pytest.fixture
def ed(root):
    return Editor(root)


# ─────────────────────────── addressing: confined ───────────────────────────


def test_a_normal_write_round_trips(ed, root):
    ed.create("backend/models/post.py", "value = 42\n")
    assert ed.exists("backend/models/post.py")
    assert ed.read("backend/models/post.py") == "value = 42\n"
    assert ed.files() == ["backend/models/post.py"]


@pytest.mark.parametrize("path", [
    "/etc/passwd",              # absolute
    "../outside.txt",           # climbs out
    "a/../../out.txt",          # climbs out mid-path
    "backend/x:y.py",           # NTFS alternate data stream
    "con.py",                   # reserved device name
    "backend/name./keep.py",    # segment ends in a dot (Windows drops it)
    "backend/name /keep.py",    # segment ends in a space (Windows drops it)
])
def test_refused_paths_change_nothing(ed, root, path):
    with pytest.raises(EditorError):
        ed.create(path, "text\n")
    assert ed.files() == []


def test_an_absolute_path_is_refused_not_clamped(ed, root, tmp_path):
    """Confined means refused: nothing may land outside the root, ever."""
    outside = tmp_path / "outside.txt"
    with pytest.raises(EditorError):
        ed.create(str(outside), "text\n")
    assert not outside.exists()


def test_a_symlink_anywhere_in_the_path_is_refused(ed, root):
    """
    `Tools._resolve` died on exactly this: a link *inside* the project aimed
    at another directory *inside* the project passes every containment check
    and lets a React component overwrite a Flask module. The generated
    project has no legitimate reason to contain a link, so none is allowed.
    """
    os.makedirs(os.path.join(root, "backend"))
    target = os.path.join(root, "backend", "real.py")
    with open(target, "w") as fh:
        fh.write("keep = True\n")
    os.symlink(target, os.path.join(root, "backend", "link.py"))

    with pytest.raises(EditorError):
        ed.create("backend/link.py", "clobber = True\n")
    with open(target) as fh:
        assert fh.read() == "keep = True\n"


def test_the_editor_never_edits_its_own_state(ed):
    with pytest.raises(EditorError):
        ed.create(f".lazarus/{JOURNAL_NAME}", "{}")


# ─────────────────────────── writing: write-once, atomic ────────────────────


def test_create_refuses_an_existing_path(ed):
    """A `create` landing on something is proof the program changed, not a
    file to overwrite -- so it must be loud."""
    ed.create("a.txt", "one\n")
    with pytest.raises(EditorError):
        ed.create("a.txt", "two\n")
    assert ed.read("a.txt") == "one\n"


def test_overwrite_is_the_named_way_to_replace(ed):
    ed.create("a.txt", "one\n")
    ed.overwrite("a.txt", "two\n")
    assert ed.read("a.txt") == "two\n"


def test_extend_joins_without_duplicating_newlines(ed):
    ed.create("log.txt", "line1\n")
    ed.extend("log.txt", "line2\n")
    assert ed.read("log.txt") == "line1\nline2\n"

    ed.overwrite("tight.txt", "no-trailing-newline")
    ed.extend("tight.txt", "+appended")
    assert ed.read("tight.txt") == "no-trailing-newline\n+appended"


def test_extend_refuses_a_file_that_is_not_there(ed):
    with pytest.raises(EditorError):
        ed.extend("ghost.txt", "boo\n")


def test_a_failed_write_leaves_the_previous_bytes_whole(ed, monkeypatch):
    """
    Atomic means the old content survives a crash mid-write: the temp file is
    the scratch space, the rename onto the final name is the only commit
    point. The confined write path (EDT-PATH-002) commits through
    _write_confined; the non-POSIX fallback still goes through atomic_write,
    so the crash is injected at whichever point actually runs.
    """
    ed.create("a.txt", "original\n")

    def explode(*args, **kwargs):
        raise OSError("disk went away mid-write")

    monkeypatch.setattr(editor_mod.Editor, "_write_confined", explode)
    monkeypatch.setattr(editor_mod, "atomic_write", explode)
    with pytest.raises(OSError):
        ed.overwrite("a.txt", "half\nwritten")

    assert ed.read("a.txt") == "original\n"
    assert not [f for f in os.listdir(ed.root) if f.endswith(".tmp")]


def test_non_string_content_is_refused(ed):
    with pytest.raises(EditorError):
        ed.create("a.txt", None)  # type: ignore[arg-type]


def test_an_oversized_file_is_refused(ed):
    from lazarus.engine.editor import MAX_FILE_BYTES
    with pytest.raises(EditorError):
        ed.create("big.txt", "x" * (MAX_FILE_BYTES + 1))


def test_max_files_is_enforced(ed, monkeypatch):
    """The ceiling is a damage bound, and it has to actually bind."""
    monkeypatch.setattr(editor_mod, "MAX_FILES", 3)
    for i in range(3):
        ed.create(f"f{i}.txt", "x\n")
    with pytest.raises(EditorError):
        ed.create("f3.txt", "x\n")
    assert ed.files() == ["f0.txt", "f1.txt", "f2.txt"]


# ─────────────────────────── journal: reversible ────────────────────────────


def test_undo_of_a_create_removes_the_file(ed):
    ed.create("a.txt", "one\n")
    assert ed.undo(1) == ["a.txt"]
    assert not ed.exists("a.txt")


def test_undo_is_safe_to_run_twice(ed):
    ed.create("a.txt", "one\n")
    ed.undo(1)
    assert ed.undo(1) == []


def test_undo_of_an_overwrite_restores_the_previous_bytes(ed):
    """Two writes to one file leave two journal entries; newest-first replay
    must restore the state before the *second*, not before the first."""
    ed.create("a.txt", "one\n")
    ed.overwrite("a.txt", "two\n")
    ed.undo(1)
    assert ed.read("a.txt") == "one\n"


def test_undo_of_a_delete_restores_the_file(ed):
    ed.create("a.txt", "one\n")
    ed.delete("a.txt")
    assert not ed.exists("a.txt")
    assert ed.undo(1) == ["a.txt"]
    assert ed.read("a.txt") == "one\n"


def test_the_journal_survives_a_new_editor_instance(ed, root):
    """The journal is on disk on purpose: the crash that needs undoing is the
    one that killed the process holding the old Editor."""
    ed.create("a.txt", "one\n")
    ed.overwrite("a.txt", "two\n")

    reopened = Editor(root)
    assert len(reopened.journal) == 2
    reopened.undo(1)
    assert reopened.read("a.txt") == "one\n"


def test_a_corrupt_journal_starts_fresh_and_says_so(ed, root):
    """Corrupt must mean neither 'abort the build' nor 'trust half a record'."""
    os.makedirs(os.path.join(root, ".lazarus"))
    with open(os.path.join(root, ".lazarus", JOURNAL_NAME), "w") as fh:
        fh.write("{not json at all")

    reopened = Editor(root)
    assert reopened.journal[0]["op"] == "journal_reset"

    reopened.create("after.txt", "ok\n")   # the build continues
    assert reopened.read("after.txt") == "ok\n"


def test_rollback_undoes_everything_the_build_did(ed):
    ed.create("backend/a.py", "one\n")
    ed.create("b.txt", "two\n")
    ed.overwrite("b.txt", "two again\n")

    undone = ed.rollback()
    assert ed.files() == []
    assert ed.journal == []
    assert set(undone) == {"backend/a.py", "b.txt"}


def test_rollback_stops_at_a_pruned_backup_instead_of_erroring(ed, root,
                                                               monkeypatch):
    """
    A rollback beyond the backup window must not raise halfway and leave the
    project half-rolled-back; it undoes what it can and reports that.
    """
    monkeypatch.setattr(editor_mod, "BACKUP_KEEP", 2)
    ed.create("a.txt", "one\n")
    for round_ in range(6):
        ed.overwrite("a.txt", f"round {round_}\n")

    # It undoes everything still reachable and stops there: no exception
    # escapes, and the file lands on the newest restorable bytes.
    undone = ed.rollback()
    assert undone == ["a.txt", "a.txt"]
    assert ed.read("a.txt") == "round 3\n"


def test_mark_and_revert_to_make_the_instruction_the_unit_of_reversal(ed):
    """
    One instruction is not one file: a split EMIT writes then extends, and
    `undo(1)` after a failure would undo half an instruction. mark/revert_to
    brackets the whole instruction.
    """
    barrier = ed.mark()
    ed.create("part1.py", "one\n")
    ed.extend("part1.py", "two\n")
    ed.create("part2.py", "three\n")

    assert ed.revert_to(barrier) == ["part2.py", "part1.py", "part1.py"]
    assert ed.files() == []


def test_revert_to_rejects_impossible_savepoints(ed):
    ed.create("a.txt", "x\n")
    with pytest.raises(EditorError):
        ed.revert_to(99)   # belongs to an already-rolled-back build
    with pytest.raises(EditorError):
        ed.revert_to(-1)


def test_backups_beyond_the_window_are_pruned_and_say_so(ed, root,
                                                         monkeypatch):
    """The journal keeps every entry; the bytes are the expensive part."""
    monkeypatch.setattr(editor_mod, "BACKUP_KEEP", 2)
    ed.create("a.txt", "one\n")
    for round_ in range(4):
        ed.overwrite("a.txt", f"round {round_}\n")

    backups = os.listdir(os.path.join(root, ".lazarus", "backups"))
    assert len(backups) == 2

    assert ed.undo(1) == ["a.txt"]      # inside the window: works
    ed.undo(1)
    with pytest.raises(EditorError):
        ed.undo(1)                       # past the window: loud, not silent


def test_files_never_lists_the_state_directory(ed):
    ed.create("a.txt", "one\n")
    assert ".lazarus" not in " ".join(ed.files())
    assert all(not f.startswith(".lazarus") for f in ed.files())


def test_the_report_counts_what_the_build_did(ed):
    ed.create("a.txt", "one\n")
    ed.overwrite("a.txt", "two\n")
    ed.extend("a.txt", "three\n")

    report = ed.report()
    assert report["files"] == 1
    assert report["mutations"] == 3
    assert report["by_op"] == {"create": 1, "overwrite": 1, "extend": 1}


def test_read_or_none_is_the_quiet_reader(ed):
    ed.create("a.txt", "one\n")
    assert ed.read_or_none("a.txt") == "one\n"
    assert ed.read_or_none("ghost.txt") is None
    assert ed.read_or_none("../out.txt") is None   # refusal reads as absence
