"""
ISA-VAL-008 -- the validator must stay total on bad cost fields and bad
address element types.

The audit's repro: `validate_instruction` accepted an instruction whose
`est_tokens` was `-7` or `True` (no type/range check at all), and CRASHED
with `TypeError: '<' not supported between instances of 'int' and 'str'`
on `reads = ['rom:context', 7]` -- `set()`/`sorted()` ran on the element
list before any per-element type check, so one non-string (or unhashable)
element turned the "return all problems" validator into a traceback.
A malformed external program could take down `--verify` or any caller.

The remediation: `est_tokens` must be a non-bool, non-negative integer,
and the elements of `reads`/`writes` must be strings before they are
deduplicated, sorted, or parsed -- a non-string element is reported as a
problem instead of raising.
"""
import copy

from lazarus.engine.isa import validate_instruction


def _valid_instruction() -> dict:
    return {
        "addr": 7, "op": "EMIT_MODEL", "label": "backend.emit.Post",
        "section": "data", "operands": {},
        "reads": ["ram:checkpoint.data"],
        "writes": ["fs:backend/models/post.py"],
        "depends_on": [], "prompt_plan": None, "test": None,
        "est_tokens": 120, "status": "pending",
    }


def _mutated(**changes) -> dict:
    inst = copy.deepcopy(_valid_instruction())
    inst.update(changes)
    return inst


def _no_crash_problems(inst: dict) -> list[str]:
    """The validator's own contract: problems, never exceptions."""
    problems = validate_instruction(inst)
    assert isinstance(problems, list)
    return problems


# ──────────────────────────── est_tokens ───────────────────────────────────


def test_a_negative_est_tokens_is_reported():
    problems = _no_crash_problems(_mutated(est_tokens=-7))
    assert any("est_tokens" in p for p in problems), \
        "a negative estimate was accepted as legal"


def test_a_boolean_est_tokens_is_reported():
    # bool is an int subclass; True must not pass as cost 1.
    for flag in (True, False):
        problems = _no_crash_problems(_mutated(est_tokens=flag))
        assert any("est_tokens" in p for p in problems), \
            f"est_tokens={flag!r} was accepted as legal"


def test_a_non_integer_est_tokens_is_reported():
    for junk in (None, "120", 1.5):
        problems = _no_crash_problems(_mutated(est_tokens=junk))
        assert any("est_tokens" in p for p in problems), \
            f"est_tokens={junk!r} was accepted as legal"


def test_zero_and_positive_est_tokens_stay_legal():
    for cost in (0, 120):
        problems = _no_crash_problems(_mutated(est_tokens=cost))
        assert not any("est_tokens" in p for p in problems), \
            f"a legal cost {cost} was flagged"


# ─────────────────── address elements that are not strings ─────────────────


def test_a_mixed_type_reads_list_is_reported_not_fatal():
    """The audit's crash: sorted() on mixed str/int raised TypeError."""
    problems = _no_crash_problems(
        _mutated(reads=["ram:checkpoint.data", 7]))
    assert any("reads" in p for p in problems), \
        "a non-string address element went unreported"


def test_an_unhashable_reads_element_is_reported_not_fatal():
    """set() on a list element raised TypeError before any check ran."""
    problems = _no_crash_problems(
        _mutated(reads=["fs:a", ["fs:b"]]))
    assert any("reads" in p for p in problems), \
        "an unhashable address element went unreported"


def test_a_non_string_writes_element_is_reported_not_fatal():
    problems = _no_crash_problems(
        _mutated(writes=["fs:backend/models/post.py", 7]))
    assert any("writes" in p for p in problems), \
        "a non-string write address went unreported"


def test_the_legal_instruction_still_validates_clean():
    problems = _no_crash_problems(_valid_instruction())
    assert not any("reads" in p or "writes" in p or "est_tokens" in p
                   for p in problems), \
        "the baseline instruction must stay clean of the new probes"
