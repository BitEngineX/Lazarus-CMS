"""
The ISA contract the compiler claims must be the contract it enforces.

Three gaps this file locks shut:

  * `est_tokens` was emitted on every instruction but sat outside
    REQUIRED_FIELDS, so the validator would happily accept a program whose
    cost arithmetic pointed at nothing.
  * the validation block capped `issues` at 200 without saying so; a reader
    of a truncated list could mistake 200 lines for the whole story. Now the
    total count and a `truncated` flag ride beside the list, and the failed
    program rides on the CompileError itself.
  * EMIT_UTIL fell through to a one-line opcode summary while its sibling
    EMIT_SERVICE rendered the class's method signatures -- the util prompt
    never saw what the blueprint says it should contain.
"""

import copy

import pytest

from lazarus.engine import assembler
from lazarus.engine import compiler_engine as ce
from lazarus.engine import isa
from lazarus.engine import profiles
from lazarus.engine import reference_rom


@pytest.fixture
def program():
    return ce.compile_blueprint(reference_rom.blueprint())


# ══════════════════════════════════════════════════════════════════════
#  est_tokens is part of the contract, not a bonus field
# ══════════════════════════════════════════════════════════════════════

def test_the_estimate_is_a_required_field():
    assert "est_tokens" in isa.REQUIRED_FIELDS


def test_an_instruction_without_its_estimate_is_illegal(program):
    broken = copy.deepcopy(program["instructions"][0])
    broken.pop("est_tokens")
    problems = isa.validate_instruction(broken)
    assert "missing field 'est_tokens'" in problems


def test_the_validation_block_tells_the_whole_truth(program):
    validation = program["validation"]
    assert validation["issue_count"] == len(validation["issues"])
    assert validation["truncated"] is (len(validation["issues"]) < validation["issue_count"])


# ══════════════════════════════════════════════════════════════════════
#  The 200-issue cap admits itself
# ══════════════════════════════════════════════════════════════════════

def test_a_flood_of_problems_is_reported_truncated_not_hidden(program,
                                                              monkeypatch):
    monkeypatch.setattr(ce.isa, "validate_program",
                        lambda insts: [f"problem {i}" for i in range(250)])
    with pytest.raises(ce.CompileError) as raised:
        ce.compile_blueprint(reference_rom.blueprint())

    failed = raised.value.program
    assert failed["validation"]["issue_count"] == 250
    assert failed["validation"]["truncated"] is True
    assert len(failed["validation"]["issues"]) == ce._ISSUE_CAP


# ══════════════════════════════════════════════════════════════════════
#  EMIT_UTIL declares what the blueprint declares
# ══════════════════════════════════════════════════════════════════════

def test_a_util_class_renders_its_method_signatures(program):
    """Same treatment as EMIT_SERVICE: signatures, not a summary line."""
    util = next(i for i in program["instructions"] if i["op"] == "EMIT_UTIL")
    text = assembler._declaration(util, reference_rom.blueprint(),
                                  program["symbols"], profiles.get())
    assert "class SlugMaker:" in text
    assert "slugify" in text
    assert isa.describe("EMIT_UTIL") not in text


def test_a_util_the_blueprint_does_not_declare_does_not_fabricate_a_class():
    """The enums util writes constants, not a declared class; inventing a
    `class enums:` header would invite exactly that mistake."""
    instruction = {"op": "EMIT_UTIL", "label": "backend.util.enums",
                   "section": "backend", "addr": 0,
                   "operands": {}, "reads": [], "writes": [],
                   "depends_on": [], "prompt_plan": {}, "test": {},
                   "est_tokens": 0, "status": "pending"}
    text = assembler._declaration(instruction, {}, {}, profiles.get())
    assert "class enums" not in text
    assert isa.describe("EMIT_UTIL") in text
