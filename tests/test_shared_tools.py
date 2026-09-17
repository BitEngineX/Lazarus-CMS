"""
The engine's shared tools live in one place, named for sharing.

Three habits this file locks shut:

  * sibling modules importing each other's privates (`_atomic_write`,
    `_contains`, `_PLACEHOLDERS` crossed module lines by their underscore
    names) -- the tools are public in `lib` now and nothing binds the
    private names any more;
  * the protected-file literals retyped per module (repair, runtime and
    the profile each carried their own copy of "serve.py" / tokens /
    contract) -- one `PROTECTED_FILES` in the profile, re-exported;
  * the runner re-declaring the ISA's section order by hand.
"""

import inspect

from lazarus.engine import blueprint_engine as be
from lazarus.engine import compiler_engine as ce
from lazarus.engine import compiler_runner
from lazarus.engine import editor as editor_module
from lazarus.engine import isa
from lazarus.engine import lib
from lazarus.engine import profiles
from lazarus.engine import proposal_engine as pe


def test_atomic_write_lands_the_file_and_leaves_no_tmp(tmp_path):
    target = tmp_path / "deep" / "nested" / "file.json"
    lib.atomic_write(str(target), '{"ok": true}')

    import json
    assert json.loads(target.read_text(encoding="utf-8")) == {"ok": True}
    assert [p.name for p in target.parent.iterdir()] == ["file.json"]


def test_contains_finds_the_needle_case_insensitively():
    assert lib.contains("No E-Commerce here", ["e-commerce"]) == "e-commerce"
    assert lib.contains("clean answer", lib.PLACEHOLDERS) is None


def test_the_gate_vocabulary_lives_in_one_place():
    """proposal_engine and blueprint_engine must share one PLACEHOLDERS."""
    assert pe.PLACEHOLDERS is lib.PLACEHOLDERS
    assert be.PLACEHOLDERS is lib.PLACEHOLDERS
    assert any("\u0644\u0637\u0641\u0627" in p for p in lib.PLACEHOLDERS)


def test_no_module_binds_another_modules_privates():
    for module in (be, ce, pe, editor_module):
        assert not hasattr(module, "_atomic_write"), module.__name__
        assert not hasattr(module, "_PLACEHOLDERS"), module.__name__
    for module in (be, pe):
        assert not hasattr(module, "_contains"), module.__name__


def test_the_protected_set_is_declared_once():
    from lazarus.modules import repair, runtime

    assert repair.PROTECTED_FILES is profiles.PROTECTED_FILES
    assert runtime.SERVE_FILE == profiles.LAUNCHER_FILE == "serve.py"

    repair_source = inspect.getsource(repair)
    assert "frontend/src/styles/tokens.css" not in repair_source


def test_the_runner_section_order_follows_the_isa():
    assert isa.SECTIONS == ("bootstrap", "data", "backend", "frontend",
                            "admin", "release")
    assert 'order = ["bootstrap"' not in inspect.getsource(compiler_runner)


def test_utf8_console_is_safe_to_call_twice():
    lib.utf8_console()
    lib.utf8_console()
