"""
SELF-HEAL: rollback -- a build killed by the provider leaves no wreckage.

The owner's bundle proved the failure shape: a 503 storm mid-build left
`src/` with files the aborted run had written (a suspect EXTEND append, a
flawed EMIT) while `program.json` still claimed earlier sections were done.
The next resume built on top of that half-state, which is exactly how the
delivered backend ended up unbootable. The owner's directive: what fails
must go back and fix itself.

The new contract: when `run()` dies of an AIError (every endpoint exhausted),
every file a not-DONE instruction touched this run is restored to its
pre-build state -- deleted if it did not exist, rewritten if it did -- and
those instructions lose their status so the next build re-executes them from
a consistent tree. DONE work is real work: files backed by a DONE
instruction stay, which is what makes a resume cheap after a recovery.
"""
import copy

import pytest

from conftest import StubModel, assertions_for, file_for
from lazarus.engine import lib
from lazarus.engine.editor import Editor
from lazarus.modules import executor, projects
from lazarus.modules.executor import _target_of


class FakeConfig:
    def __init__(self, base):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": "k", "model": "m"}}


@pytest.fixture
def project(tmp_path):
    return projects.get(FakeConfig(tmp_path), "reference shop").activate()


@pytest.fixture
def blueprint(reference):
    return reference[0]


@pytest.fixture
def program(reference):
    return copy.deepcopy(reference[1])


def _py_emits(program):
    return [i for i in program["instructions"]
            if i["op"].startswith("EMIT")
            and any(w.startswith("fs:") and w.endswith(".py")
                    for w in (i.get("writes") or []))]


def test_an_aborted_build_rolls_back_what_the_dead_run_wrote(
        project, blueprint, program):
    emits = _py_emits(program)
    assert len(emits) >= 3, "reference program shape changed"
    first, second, third = emits[0], emits[1], emits[2]
    t2, t3 = _target_of(second), _target_of(third)

    # second: produces a real file but misses its last assertion -> written
    # to disk as FLAWED (the suspect-file case the bundle shipped with).
    # third: the provider dies the moment the build reaches it.
    answers = {
        t2: file_for(t2, assertions_for(program, t2)[:-1]),
        t3: lambda _n: (_ for _ in ()).throw(
            lib.AIError("failed after 5 attempts: HTTP 503: "
                        "all_providers_failed")),
    }

    ex = executor.Executor(project, ask=StubModel(program, answers),
                           blueprint=blueprint, program=program)
    with pytest.raises(lib.AIError):
        ex.run()

    ed = Editor(str(project.src))
    assert ed.read_or_none(t2) is None, (
        "a flawed file from the aborted run must not linger in the tree: "
        "the next resume would build on a suspect file")
    assert second.get("status") != executor.FLAWED, (
        "the rolled-back instruction must be pending again, not flawed")
    assert ed.read_or_none(_target_of(first)) is not None, (
        "work that finished DONE before the abort is real work and stays")
    assert first.get("status") == executor.DONE


def test_an_aborted_resume_restores_a_file_that_existed_before(
        project, blueprint, program):
    from conftest import assertions_for as _af, file_for as _ff, target_of

    extend = next(i for i in program["instructions"] if i["op"] == "EXTEND"
                  and _target_of(i).endswith(".py"))
    t_ext = _target_of(extend)

    # Build 1 finishes everything honestly; the EXTEND target exists on disk.
    executor.Executor(project, ask=StubModel(program), blueprint=blueprint,
                      program=program).run()
    good = Editor(str(project.src)).read(t_ext)
    assert good
    extend["status"] = None
    extend.pop("note", None)

    # Build 2: the EXTEND re-runs, writes a suspect variant over the file
    # (the instruction carries no assertions of its own, so one is injected
    # to force the soft gate), and the very next instruction hits the dead
    # provider.
    probe = "LAZARUS_PROBE_MARK"
    extend["assertions"] = [probe]
    suspect = _ff(t_ext, [])  # parses, but the probe assertion is missing
    # and the instruction right after the EXTEND is pending too, so the
    # aborted run actually reaches the dead provider.
    after = program["instructions"][program["instructions"].index(extend) + 1]
    after["status"] = None
    after.pop("note", None)

    def dying_ask(prompt, system="", max_tokens=0, **_):
        if target_of(system) == t_ext:
            return suspect
        raise lib.AIError("failed after 5 attempts: HTTP 503: "
                          "upstream unavailable")

    ex = executor.Executor(project, ask=dying_ask, blueprint=blueprint,
                           program=program)
    with pytest.raises(lib.AIError):
        ex.run()

    ed = Editor(str(project.src))
    assert ed.read(t_ext) == good, (
        "a file that existed before the run must come back byte-identical "
        "after a provider-death rollback")
    assert extend.get("status") != executor.FLAWED, (
        "the rolled-back instruction must be pending again, not flawed")


def test_a_healthy_build_rolls_nothing_back(project, blueprint, program):
    """Rollback is an abort path only: normal flawed output stays flawed."""
    emits = _py_emits(program)
    second = emits[1]
    t2 = _target_of(second)
    answers = {t2: file_for(t2, assertions_for(program, t2)[:-1])}

    ex = executor.Executor(project, ask=StubModel(program, answers),
                           blueprint=blueprint, program=program)
    ex.run()

    ed = Editor(str(project.src))
    assert ed.read_or_none(t2) is not None, (
        "without an abort, a flawed file must stay on disk exactly as before")
    assert second.get("status") == executor.FLAWED
