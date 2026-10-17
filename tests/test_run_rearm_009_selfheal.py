"""
RUN-REARM-009: a permanently failed instruction must heal on the next build.

The old contract capped an instruction's attempts across ALL builds
(`MAX_ATTEMPTS = 2`, forever). A provider that flapped mid-build -- a 503 in
the middle of an EMIT, say -- left `failed` on the instruction for life: every
later build skipped it, the site shipped with the hole, and the only way out
was hand-editing program.json. The owner's directive is the opposite: what
fails must come back and fix itself.

The new contract: MAX_ATTEMPTS bounds what ONE build spends on a file that
will not produce; every NEW build re-arms the stuck instructions once, so a
recovered provider heals the project without a human. A single build still
pays at most one attempt per stuck instruction.
"""
import copy

import pytest

from conftest import StubModel, assertions_for, file_for
from lazarus.modules import executor, projects
from lazarus.modules.executor import _target_of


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


def _victim(program):
    """The first EMIT instruction that writes a Python file."""
    return next(
        i for i in program["instructions"]
        if i["op"].startswith("EMIT")
        and any(w.startswith("fs:") and w.endswith(".py")
                for w in (i.get("writes") or [])))


def _stick(instruction):
    """Mark an instruction as twice-failed, the way two bad resumes would."""
    instruction["status"] = executor.FAILED
    instruction["attempts"] = executor.MAX_ATTEMPTS
    instruction["note"] = ("imports a module or name this project does not "
                           "have: m_ghost")


def test_a_permanently_failed_instruction_is_retried_by_the_next_build(
        project, blueprint, program):
    victim = _victim(program)
    _stick(victim)

    model = StubModel(program)
    ex = executor.Executor(project, ask=model, blueprint=blueprint,
                           program=program)
    report = ex.run()

    assert victim["status"] == executor.DONE, (
        "a stuck instruction was skipped by the next build instead of "
        "being re-armed and healed")
    assert _target_of(victim) in model.targets, (
        "the re-armed instruction never reached the model")
    assert report["complete"] is True


def test_a_rearmed_instruction_gets_one_fresh_attempt_every_build(
        project, blueprint, program):
    victim = _victim(program)
    target = _target_of(victim)
    _stick(victim)
    # A reply that is a real file but misses its last assertion: the soft
    # (suspect) failure a flapping provider actually produces.
    bad_reply = file_for(target, assertions_for(program, target)[:-1])

    def one_build():
        model = StubModel(program, answers={target: bad_reply})
        ex = executor.Executor(project, ask=model, blueprint=blueprint,
                               program=program)
        ex.run()
        return victim["attempts"], victim["status"]

    # Build 1: re-armed (0) -> attempted -> soft gate fails -> attempts = 1.
    assert one_build() == (1, executor.FLAWED)
    # Build 2: attempts=1 is inside the cap -> attempted again -> capped.
    assert one_build() == (executor.MAX_ATTEMPTS, executor.FLAWED)
    # Build 3: the old contract skipped forever; the new one re-arms.
    assert one_build() == (1, executor.FLAWED)


def test_rearm_leaves_healthy_and_pending_instructions_alone(
        project, blueprint, program):
    # A full healthy build first, so "healthy" is a real state to protect.
    executor.Executor(project, ask=StubModel(program), blueprint=blueprint,
                      program=program).run()

    victim = _victim(program)
    victim_addr = victim["addr"]
    _stick(victim)
    snapshot = {i["addr"]: (i["status"], i.get("attempts"))
                for i in program["instructions"] if i["addr"] != victim_addr}

    executor.Executor(project, ask=StubModel(program), blueprint=blueprint,
                      program=program).run()

    after = {i["addr"]: (i["status"], i.get("attempts"))
             for i in program["instructions"] if i["addr"] != victim_addr}
    assert after == snapshot, (
        "re-arm must not touch instructions that are done or still pending")
    assert victim["status"] == executor.DONE
