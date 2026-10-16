"""
ISA-PATH-004 -- one file, one spelling.

The audit's repro: the ISA read `fs:backend//app.py` and `fs:backend/app.py`
as two DIFFERENT addresses (both matched the address regex), while the
Editor canonicalized both onto the same file. `validate_program()` came
back empty and the collision surfaced at build time as a late
"already exists" failure -- sixty calls after the program was judged sound.

The fix: the fs segment accepts only canonical paths -- single slashes, no
`.` segments, no trailing slash. `parse_address` is where every read and
write is already checked, so a non-canonical spelling now fails the program
at compile time, and protection (double-write, frozen zones) sees one
spelling per file.
"""
import pytest

from lazarus.engine import isa
from lazarus.engine.isa import ISAError, parse_address, validate_program


# ─────────────────────── the non-canonical spellings ───────────────────────


def test_a_double_slash_fs_address_is_refused():
    with pytest.raises(ISAError, match="canonical"):
        parse_address("fs:backend//app.py")


def test_a_dot_segment_fs_address_is_refused():
    with pytest.raises(ISAError, match="canonical"):
        parse_address("fs:backend/./app.py")


def test_a_leading_dot_segment_fs_address_is_refused():
    # the address regex already refuses a path not starting with [A-Za-z0-9_]
    with pytest.raises(ISAError):
        parse_address("fs:./backend/app.py")


def test_a_trailing_slash_fs_address_is_refused():
    with pytest.raises(ISAError, match="canonical"):
        parse_address("fs:backend/")


# ───────────────── the canonical form is exactly one spelling ──────────────


def test_the_canonical_form_still_parses():
    address = parse_address("fs:backend/app.py")
    assert address.segment == "fs"
    assert address.path == "backend/app.py"


def test_canonical_paths_with_dots_inside_segments_still_parse():
    """A dot INSIDE a segment is a filename character, not a traversal."""
    address = parse_address("fs:frontend/src/ui/Button.jsx")
    assert address.path == "frontend/src/ui/Button.jsx"


def test_non_fs_segments_are_not_path_canonicalized():
    """const:profile and friends have their own grammar; untouched."""
    assert parse_address("const:ui_primitives").path == "ui_primitives"
    assert parse_address("ram:file.app_py").path == "file.app_py"


# ────────────── the audit's repro, at program level, early ─────────────────


def _instructions_with_writes(*targets: str) -> list[dict]:
    def inst(addr: int, target: str, op: str, **extra) -> dict:
        base = {
            "addr": addr, "op": op, "section": "frontend",
            "label": f"frontend.page.{addr}", "file": target[3:],
            "status": "pending", "writes": [target],
            "reads": ["const:tokens", "const:ui_contract",
                      "const:ui_primitives"] if op != "EXTEND" else [],
            "operands": {"continues": 1} if op == "EXTEND" else {},
            "depends_on": [], "prompt_plan": {"goal": "x",
                                              "sections": ["frontend"]},
            "test": {"kind": "static"}, "est_tokens": 100,
        }
        base.update(extra)
        return base

    return [inst(1, targets[0], "EMIT_PAGE"),
            inst(2, targets[-1], "EXTEND")]


def test_a_program_with_two_spellings_fails_validation_early():
    problems = validate_program(
        _instructions_with_writes("fs:backend//app.py", "fs:backend/app.py"))
    assert any("canonical" in p for p in problems), problems


def test_a_canonical_program_is_not_flagged_for_spelling():
    problems = validate_program(_instructions_with_writes(
        "fs:frontend/src/pages/A.jsx", "fs:frontend/src/pages/A.jsx"))
    assert not any("canonical" in p for p in problems), problems
