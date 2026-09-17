"""
The compiler claims to be a pure function of (blueprint, profile) -- so the
saved program must not carry a wall clock.

Two fields used to break that claim (`compiled_at` in source, `checked_at`
in validation), which is why the offline self-check had to null them before
comparing two runs: the check was proving identity only modulo the very
impurity it existed to catch. The clocks are gone now, and these tests
compare the raw bytes with nothing masked -- a diff between two program.json
files is a real design change, which is the whole point the docs lean on.
"""

import json

from lazarus.engine import compiler_engine as ce
from lazarus.engine import reference_rom


def _canonical(program: dict) -> str:
    """Comparable text with nothing masked: sorted keys, every field."""
    return json.dumps(program, ensure_ascii=False, sort_keys=True)


def test_two_compiles_are_byte_identical_with_nothing_masked():
    program = ce.compile_blueprint(reference_rom.blueprint())
    again = ce.compile_blueprint(reference_rom.blueprint())
    assert _canonical(program) == _canonical(again)


def test_the_compiled_program_carries_no_wall_clock():
    program = ce.compile_blueprint(reference_rom.blueprint())
    assert "compiled_at" not in program["source"]
    assert "checked_at" not in program["validation"]
    assert "compiled_at" not in json.dumps(program)
    assert "checked_at" not in json.dumps(program)


def test_save_and_reload_round_trips_the_exact_bytes():
    import tempfile
    from pathlib import Path

    program = ce.compile_blueprint(reference_rom.blueprint())
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "program.json"
        ce.save_program(program, str(path))
        reloaded = ce.load_program(str(path))
    assert _canonical(reloaded) == _canonical(program)


def test_the_blank_contract_hands_out_no_clock_keys():
    blank = ce.blank_program()
    assert "compiled_at" not in blank["source"]
    assert "checked_at" not in blank["validation"]
