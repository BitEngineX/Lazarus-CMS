"""
Rollback: a dying attempt leaves nothing half-written behind.

The bundle the owner received was built by a Lazarus that, on a dead
provider, saved program.json and re-raised -- leaving every file the build
had already written exactly where it was, including files whose
dependencies were never produced: an unbootable backend, empty controllers,
a frontend folder with nothing in it. The editor always had savepoints
(`mark` / `revert_to`); the build loop just never used them.

Pinned here, with the same stub model the other executor tests drive:

* a fatal error that lands *after* the write (the file is on disk, the
  bookkeeping after it dies) reverts the attempt's writes and only those:
  earlier files survive, program.json on disk stays resumable, and a
  healthy re-run finishes the whole build;
* an `EditorError` under the same conditions rolls the attempt back, marks
  the instruction failed with the reason, and the build goes on to the next
  instruction instead of limping forward on a file nobody finished.
"""
import copy

import pytest

from conftest import StubModel
from lazarus.engine import lib
from lazarus.engine.editor import EditorError
from lazarus.modules import executor, projects


class FakeConfig:
    """Enough of `core.config.Config` for `projects`: a base and an output."""

    def __init__(self, base):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": "k", "model": "m"}}


@pytest.fixture
def project(tmp_path):
    return projects.get(FakeConfig(tmp_path), "reference shop").activate()


@pytest.fixture
def program(reference):
    """A private copy: the executor writes `status` into the one it is given."""
    return copy.deepcopy(reference[1])


@pytest.fixture
def blueprint(reference):
    return reference[0]


def _written(program) -> list[str]:
    """Every file the program writes, in instruction order."""
    out = []
    for instruction in program["instructions"]:
        for address in instruction.get("writes") or []:
            if address.startswith("fs:"):
                out.append(address[3:])
    return out


def _row_of(program, path: str) -> dict:
    return next(i for i in program["instructions"]
                if path in [w[3:] for w in i.get("writes") or []])


def _adjacent_emit_pair(program) -> tuple[str, str]:
    """Two neighbouring write instructions, no barrier between them."""
    instructions = program["instructions"]
    for index in range(1, len(instructions)):
        before, after = instructions[index - 1], instructions[index]
        if before.get("op") in ("CHECKPOINT", "VERIFY"):
            continue
        if after.get("op") in ("CHECKPOINT", "VERIFY"):
            continue
        before_files = [w[3:] for w in before.get("writes") or []]
        after_files = [w[3:] for w in after.get("writes") or []]
        if before_files and after_files:
            return before_files[0], after_files[0]
    raise AssertionError("the reference program has no adjacent emit pair")


def test_a_fatal_error_after_the_write_rolls_the_file_back(
        project, blueprint, program, monkeypatch):
    victim, earlier = _adjacent_emit_pair(program)[1], _written(program)[0]

    model = StubModel(program)
    ex = executor.Executor(project, ask=model, blueprint=blueprint,
                           program=program)
    original = ex._remember

    def boom(instruction, code):
        if executor._target_of(instruction) == victim:
            raise lib.AIError("the endpoint died mid-file")
        return original(instruction, code)

    monkeypatch.setattr(ex, "_remember", boom)
    with pytest.raises(lib.AIError):
        ex.run()

    # the dying attempt's write is gone; nothing else was touched
    assert not (project.src / victim).exists()
    assert (project.src / earlier).is_file()

    # program.json on disk tells the truth: the victim is not done
    stored = projects.read_json(project.program_path)
    assert _row_of(stored, victim).get("status") != executor.DONE

    # a healthy re-run resumes and finishes
    report = executor.Executor(project, ask=StubModel(program),
                               blueprint=blueprint, program=program).run()
    assert report["complete"] is True
    assert (project.src / victim).is_file()


def test_an_editor_error_rolls_back_and_the_build_continues(
        project, blueprint, program, monkeypatch):
    earlier, victim = _adjacent_emit_pair(program)

    model = StubModel(program)
    ex = executor.Executor(project, ask=model, blueprint=blueprint,
                           program=program)
    original = ex._remember

    def boom(instruction, code):
        if executor._target_of(instruction) == victim:
            raise EditorError("the journal exploded")
        return original(instruction, code)

    monkeypatch.setattr(ex, "_remember", boom)
    report = ex.run()

    # the dying attempt's write is gone and the instruction says why
    assert not (project.src / victim).exists()
    stored = projects.read_json(project.program_path)
    row = _row_of(stored, victim)
    assert row["status"] == executor.FAILED
    assert "journal exploded" in row["note"]

    # the very next instruction still ran -- a failed file does not end
    # the build, the section's checkpoint does
    assert (project.src / earlier).is_file()
    assert report["failed"] >= 1
    assert report["complete"] is False


def test_reverting_a_flawed_file_is_not_a_rollback_case(
        project, blueprint, program):
    """A flawed file was written on purpose and stays: repair reads it."""
    ex = executor.Executor(project, ask=StubModel(program),
                           blueprint=blueprint, program=program)
    report = ex.run()
    assert report["complete"] is True
    for instruction in program["instructions"]:
        for address in instruction.get("writes") or []:
            if address.startswith("fs:"):
                assert (project.src / address[3:]).is_file(), address
