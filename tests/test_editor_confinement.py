"""EDT-PATH-002 regression: a parent swapped to a symlink between preflight
and write cannot steer model bytes outside the project.

Audit probe (docs/audit/subreports/03-compiler-isa-assembler.md): after
`_full('backend/escaped.txt')` had returned, the auditor swapped
`root/backend` for a symlink to an outside directory and called `create()` --
the text-path write followed the swap and produced

    OUTSIDE_WRITTEN outside
    ROOT_PATH_IS_LINK True

The confined write path now pins the parent directory fd at write time
(O_NOFOLLOW walk + rename inside the fd), so every mutation below replays the
same swap in the same window and must be refused with nothing written outside.
"""
import os

import pytest

from lazarus.engine.editor import Editor, EditorError

pytestmark = pytest.mark.skipif(
    not (getattr(os, "O_NOFOLLOW", 0) and getattr(os, "O_DIRECTORY", 0)),
    reason="needs POSIX O_NOFOLLOW/O_DIRECTORY (descriptor confinement)")


@pytest.fixture
def layout(tmp_path):
    root = tmp_path / "project"
    outside = tmp_path / "outside"
    (root / "backend").mkdir(parents=True)
    outside.mkdir()
    return root, outside


def _swap_parent_to_symlink(root, outside):
    """The auditor's move: the real directory steps aside, a symlink aimed at
    `outside` takes its name -- in the window between preflight and write."""
    real = root / "backend"
    stash = root / "backend.stash"
    real.rename(stash)
    real.symlink_to(outside)


def _swap_back(root):
    stash = root / "backend.stash"
    (root / "backend").unlink()
    stash.rename(root / "backend")


def _editor_that_swaps_after_preflight(root, outside):
    """An editor whose _full() preflight passes, then loses the race exactly
    like the audit's deterministic simulation did."""
    ed = Editor(str(root), journal=False)
    original_full = ed._full

    def full_then_swap(path):
        out = original_full(path)
        _swap_parent_to_symlink(root, outside)
        return out

    ed._full = full_then_swap
    return ed


def test_create_refused_when_parent_swapped_after_preflight(layout):
    root, outside = layout
    ed = _editor_that_swaps_after_preflight(root, outside)

    with pytest.raises(EditorError):
        ed.create("backend/escaped.txt", "outside\n")

    assert not (outside / "escaped.txt").exists()          # the audit's claim
    _swap_back(root)
    assert not (root / "backend" / "escaped.txt").exists()


def test_overwrite_refused_and_outside_file_untouched(layout):
    root, outside = layout
    setup = Editor(str(root), journal=False)
    setup.create("backend/app.py", "v1\n")
    (outside / "app.py").write_text("do-not-touch\n", "utf-8")

    ed = _editor_that_swaps_after_preflight(root, outside)
    with pytest.raises(EditorError):
        ed.overwrite("backend/app.py", "hijacked\n")

    assert (outside / "app.py").read_text("utf-8") == "do-not-touch\n"
    _swap_back(root)
    assert (root / "backend" / "app.py").read_text("utf-8") == "v1\n"


def test_extend_refused_and_outside_file_untouched(layout):
    root, outside = layout
    setup = Editor(str(root), journal=False)
    setup.create("backend/notes.txt", "line-1\n")
    (outside / "notes.txt").write_text("outside-only\n", "utf-8")

    ed = _editor_that_swaps_after_preflight(root, outside)
    with pytest.raises(EditorError):
        ed.extend("backend/notes.txt", "line-2\n")

    assert (outside / "notes.txt").read_text("utf-8") == "outside-only\n"
    _swap_back(root)
    assert (root / "backend" / "notes.txt").read_text("utf-8") == "line-1\n"


def test_delete_with_parent_swapped_before_open_is_refused(layout):
    """delete() never went through _full on the confined path, so its race is
    at the fd walk: a swap that lands before _open_parent is refused there."""
    root, outside = layout
    setup = Editor(str(root), journal=False)
    setup.create("backend/data.txt", "keep-me\n")
    (outside / "data.txt").write_text("not-me\n", "utf-8")

    ed = Editor(str(root), journal=False)
    _swap_parent_to_symlink(root, outside)

    with pytest.raises(EditorError):
        ed.delete("backend/data.txt")

    assert (outside / "data.txt").read_text("utf-8") == "not-me\n"
    _swap_back(root)
    assert (root / "backend" / "data.txt").read_text("utf-8") == "keep-me\n"


def test_delete_with_parent_swapped_after_fd_open_stays_confined(layout):
    """The fd pins the vetted directory: even a swap after the walk cannot
    move the unlink -- it lands in the real project directory, never in the
    symlink target. This is the structural guarantee, not a refusal."""
    root, outside = layout
    ed = Editor(str(root), journal=False)
    ed.create("backend/data.txt", "keep-me\n")
    (outside / "data.txt").write_text("not-me\n", "utf-8")

    original_open = ed._open_parent

    def open_then_swap(path):
        out = original_open(path)
        _swap_parent_to_symlink(root, outside)
        return out

    ed._open_parent = open_then_swap

    assert ed.delete("backend/data.txt") == "backend/data.txt"
    assert (outside / "data.txt").read_text("utf-8") == "not-me\n"
    _swap_back(root)
    assert not (root / "backend" / "data.txt").exists()


def test_symlink_final_component_refused_at_write(layout):
    """The parent is honest; the final component is the link. create() hits
    the exists pre-check, overwrite() must hit the fd-time link refusal --
    and the link target must stay byte-identical."""
    root, outside = layout
    (outside / "target.txt").write_text("original-target\n", "utf-8")
    (root / "backend" / "link.txt").symlink_to(outside / "target.txt")
    ed = Editor(str(root), journal=False)

    with pytest.raises(EditorError):
        ed.create("backend/link.txt", "through-the-link\n")
    with pytest.raises(EditorError):
        ed.overwrite("backend/link.txt", "through-the-link\n")

    assert (outside / "target.txt").read_text("utf-8") == "original-target\n"


def test_preflight_itself_still_refuses_swapped_parent(layout):
    """The first line of defence is unchanged: a swap that happens before
    preflight is refused there, not only at the fd."""
    root, outside = layout
    ed = Editor(str(root), journal=False)
    _swap_parent_to_symlink(root, outside)

    with pytest.raises(EditorError):
        ed._full("backend/escaped.txt")
    with pytest.raises(EditorError):
        ed.create("backend/escaped.txt", "outside\n")
    assert not (outside / "escaped.txt").exists()


def test_confined_undo_restores_previous_bytes(tmp_path):
    """The reversal path shares the confinement: overwrite + undo round-trips
    through the same fd-safe writer, journaling on."""
    root = tmp_path / "project"
    ed = Editor(str(root), journal=True)
    ed.create("backend/app.py", "original\n")
    ed.overwrite("backend/app.py", "replaced\n")
    assert (root / "backend" / "app.py").read_text("utf-8") == "replaced\n"

    assert ed.undo(1) == ["backend/app.py"]
    assert (root / "backend" / "app.py").read_text("utf-8") == "original\n"
