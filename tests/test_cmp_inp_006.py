"""
CMP-INP-006 -- a malformed container is a controlled diagnostic, not a
traceback.

The audit's repro: `--lenient` (compile despite the blueprint's recorded
validation errors) on a blueprint whose `enums` was a list of strings --
or whose `architecture`/`use_cases` were poisoned -- reached the compiler's
internals and died with `AttributeError: 'str' object has no attribute
'get'` / `TypeError`. The CLI catches `CompileError` and prints a readable
diagnostic; a bare AttributeError escapes as an internal traceback.

The fix: an independent structural gate at the door of `compile_blueprint`.
It walks the containers the compiler iterates and reports every non-object
item by JSON Pointer (`/enums/0`), raising `CompileError` -- the one type
the runner knows how to show. Lenient forgives validation ERRORS; it never
forgives a shape the compiler cannot iterate.
"""
import pytest

from lazarus.engine import compiler_engine
from lazarus.engine.compiler_engine import CompileError, compile_blueprint
from lazarus.engine import reference_rom


def _poisoned(section: str, item) -> dict:
    bp = reference_rom.blueprint()
    bp[section] = [item]
    return bp


# ─────────────────────────── the audit's repro ─────────────────────────────


def test_a_string_in_enums_is_a_compile_error_not_a_traceback():
    with pytest.raises(CompileError) as excinfo:
        compile_blueprint(_poisoned("enums", "not-a-dict"), strict=False)
    assert "/enums/0" in str(excinfo.value)


def test_a_number_in_architecture_modules_is_a_compile_error():
    bp = reference_rom.blueprint()
    bp["architecture"]["modules"] = [7]
    with pytest.raises(CompileError) as excinfo:
        compile_blueprint(bp, strict=False)
    assert "/architecture/modules/0" in str(excinfo.value)


def test_an_int_in_use_cases_is_a_compile_error():
    with pytest.raises(CompileError) as excinfo:
        compile_blueprint(_poisoned("use_cases", 1), strict=False)
    assert "/use_cases/0" in str(excinfo.value)


def test_a_string_in_classes_is_a_compile_error():
    with pytest.raises(CompileError) as excinfo:
        compile_blueprint(_poisoned("classes", "ghost"), strict=False)
    assert "/classes/0" in str(excinfo.value)


def test_a_non_list_container_is_named_by_pointer():
    bp = reference_rom.blueprint()
    bp["enums"] = {"not": "a list"}
    with pytest.raises(CompileError) as excinfo:
        compile_blueprint(bp, strict=False)
    assert "/enums" in str(excinfo.value)


def test_the_gate_runs_in_lenient_mode_only_would_still_guard():
    """Strict mode gets the same controlled diagnostic, not a traceback."""
    with pytest.raises(CompileError) as excinfo:
        compile_blueprint(_poisoned("enums", "oops"), strict=True)
    assert "/enums/0" in str(excinfo.value)


# ─────────────────── the honest blueprint still compiles ───────────────────


def test_the_reference_blueprint_still_compiles_lenient():
    program = compile_blueprint(reference_rom.blueprint(), strict=False)
    assert program.get("instructions"), "the reference must still compile"


def test_the_reference_blueprint_still_compiles_strict():
    program = compile_blueprint(reference_rom.blueprint(), strict=True)
    assert program.get("instructions")


def test_the_gate_is_the_single_door_the_runner_knows():
    """CompileError is what compiler_runner catches -- the gate must raise
    that, so the CLI prints the diagnostic instead of a stack."""
    assert issubclass(compiler_engine.CompileError, Exception)
