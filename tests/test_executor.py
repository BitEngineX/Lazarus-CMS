"""
Executor tests: a compiled program becomes a project on disk.

These replace `test_pipeline.py`, which staged three static files and rolled
them back. The unit of work is no longer a page, it is a whole program -- many
instructions, the dozens of files the compiler planned -- so what has to be proved is
different: that a full run completes, that a resumed run costs only what is
left, and that a checkpoint stops a build standing on a hole.

Every test here drives the real reference program through the real assembler
with a stub model, so the whole build path runs at **zero API calls**.
"""
import copy
import json

import pytest

from conftest import StubModel, file_for
from lazarus.engine import compiler_engine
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


def run(project, blueprint, program, answers=None, **kw):
    model = StubModel(program, answers)
    ex = executor.Executor(project, ask=model, blueprint=blueprint,
                           program=program, **kw)
    return ex, model, ex.run()


# ===== the full run =====

def test_the_whole_program_builds(project, blueprint, program):
    ex, model, report = run(project, blueprint, program)

    assert report["complete"] is True
    assert report["halted"] == ""
    assert (report["done"], report["failed"], report["pending"]) == (84, 0, 0)
    # 61 planned writes + the 30 engine-authored ui-package files
    # (28 primitives + index.js + manifest.json) that CMP-UI-001 ships
    # before the first instruction runs.
    assert len(report["files"]) == 91
    # 84 instructions, 6 of them checkpoints, which cost nothing.
    assert model.calls == 78


def test_the_generated_project_gets_its_own_tests(project, blueprint, program):
    """
    A generated project ships with tests of its own.

    Lazarus has hundreds and used to hand over projects with none, which left
    whoever received one no way to tell a working site from a tree of files that
    happened to parse. One smoke test plus one module per route module is the
    floor, not the goal.
    """
    run(project, blueprint, program)
    tests = sorted(p.name for p in
                   (project.src / "backend" / "tests").glob("test_*.py"))

    assert "test_smoke.py" in tests
    assert len(tests) >= 2, "no per-module endpoint tests were written"
    smoke = (project.src / "backend" / "tests" / "test_smoke.py").read_text("utf-8")
    assert "create_app" in smoke
    assert "def test_" in smoke


def test_the_files_are_really_on_disk(project, blueprint, program):
    run(project, blueprint, program)
    src = project.src

    assert (src / "backend" / "app.py").is_file()
    assert (src / "frontend" / "src" / "main.jsx").is_file()
    assert (src / "backend" / "migrations" / "001_create_accounts.sql").is_file()
    # package.json has to survive as parseable JSON, not just as bytes.
    package = json.loads((src / "frontend" / "package.json").read_text("utf-8"))
    assert "react" in package


def test_assertions_are_satisfied_so_nothing_is_flawed(project, blueprint,
                                                       program):
    """
    The stub builds each file out of that file's own assertions, so a `flawed`
    count above zero means the executor checked something the compiler never
    asked for -- a drift between the two worth failing over.
    """
    _, _, report = run(project, blueprint, program)
    assert report["flawed"] == 0
    assert report["todo"] == []


def test_audits_are_recorded_not_written(project, blueprint, program):
    _, model, report = run(project, blueprint, program)
    assert model.audits == 8
    verifies = [i for i in program["instructions"] if i["op"] == "VERIFY"]
    assert all(i["status"] == executor.DONE for i in verifies)
    # A clean audit closes its todo entry rather than leaving it open.
    assert all(t["status"] == "clear"
               for t in program["todo"] if t.get("check"))


def test_status_is_saved_to_disk_as_it_goes(project, blueprint, program):
    run(project, blueprint, program)
    stored = projects.read_json(project.program_path)
    assert stored["instructions"][0]["status"] == executor.DONE
    assert all(i.get("status") == executor.DONE for i in stored["instructions"])


# ===== resume =====

def test_a_resumed_run_only_pays_for_what_is_left(project, blueprint, program):
    _, first, _ = run(project, blueprint, program)
    assert first.calls == 78

    _, second, report = run(project, blueprint, program)
    assert second.calls == 0, "a finished program was rebuilt from scratch"
    assert report["complete"] is True


def test_resume_reloads_artifacts_from_disk(project, blueprint, program):
    """
    A resumed executor is a new object with an empty artifact store, so the
    files an earlier run wrote have to be read back -- otherwise the assembler
    hands the model a derived declaration for a file that already exists, and
    the remaining instructions are built against a stub of their own project.
    """
    run(project, blueprint, program)

    ex = executor.Executor(project, ask=StubModel(program), blueprint=blueprint,
                           program=program)
    assert ex.artifacts == {}
    ex.run()
    assert ex.artifacts.get("fs:backend/app.py", "").startswith("# backend/app.py")


# ===== failure =====

def test_a_refusal_halts_at_its_checkpoint_but_keeps_the_good_files(
        project, blueprint, program):
    """
    `backend/models/post.py` is written in the `data` section, so the refusal
    is caught by that section's checkpoint rather than at the instruction --
    everything downstream imports `Post`, and the checkpoint is where the
    build refuses to keep going on a hole.

    The two failures are the instruction and the checkpoint that caught it.
    """
    _, _, report = run(project, blueprint, program,
                       answers={"backend/models/post.py": "I cannot help."})

    assert report["halted"]
    assert "data.model.Post" in report["halted"]
    assert report["failed"] == 2
    # The twenty files the build got right before the refusal are still there.
    assert (project.src / "backend" / "app.py").is_file()
    assert (project.src / "backend" / "models" / "account.py").is_file()
    assert not (project.src / "backend" / "models" / "post.py").exists()


def test_resuming_after_a_halt_only_pays_for_what_the_halt_left(
        project, blueprint, program):
    """
    The point of writing `status` to disk on every instruction: a build that
    stopped twenty instructions in does not start over. Saying yes again costs
    the remainder and nothing else.
    """
    run(project, blueprint, program,
        answers={"backend/models/post.py": "I cannot help."})

    owed = sum(1 for i in program["instructions"]
               if i["op"] != "CHECKPOINT" and i.get("status") != executor.DONE)
    assert 0 < owed < 75, "the halt left nothing to resume, or nothing done"

    _, second, report = run(project, blueprint, program)
    assert second.calls == owed
    assert report["complete"] is True


def test_a_failed_file_stops_the_build_at_its_checkpoint(project, blueprint,
                                                         program):
    """
    `backend/app.py` is the first instruction in the program and everything
    after imports it, so the bootstrap checkpoint stops the build eleven
    instructions in rather than paying for the other sixty-four.

    Twelve calls, not eleven: a fatal reply is retried once before it is
    written off, which is the one thing worth spending a second call on.
    """
    _, model, report = run(project, blueprint, program,
                           answers={"backend/app.py": "I cannot help."})

    assert report["halted"]
    assert "bootstrap" in report["halted"]
    assert "bootstrap.backend.app" in report["halted"]
    assert report["pending"] > 60, "the build kept going past the checkpoint"
    assert model.calls == 12, "instructions after the halt were still paid for"


def test_a_retried_file_is_kept_when_the_second_reply_is_better(
        project, blueprint, program):
    """A first reply missing an assertion, a second one clean: keep the second."""
    target = "backend/app.py"
    wanted = ["def create_app", "CORS", "register_blueprints"]
    replies = ["# " + target + "\n\ndef _stub():\n    return True\n",
               file_for(target, wanted)]

    _, model, report = run(project, blueprint, program,
                           answers={target: lambda n: replies[min(n, 2) - 1]})

    assert report["flawed"] == 0
    assert model.calls == 79, "the retry was not attempted"
    assert "def create_app" in (project.src / target).read_text("utf-8")


def test_a_worse_retry_does_not_overwrite_a_near_miss(project, blueprint,
                                                      program):
    """
    The retry came back empty. Keeping it would turn a file that was merely
    missing a substring into no file at all -- a downgrade the executor pays a
    call to avoid.
    """
    target = "backend/app.py"
    thin = f"# {target}\n\ndef _stub():\n    return True\n"

    _, _, report = run(project, blueprint, program,
                       answers={target: lambda n: thin if n == 1 else ""})

    assert report["failed"] == 0, "an empty retry replaced a usable file"
    assert (project.src / target).read_text("utf-8").startswith("# backend/app.py")
    assert report["flawed"] == 1
    assert any(t["check"] == "bootstrap.backend.app" for t in report["todo"])


def test_a_file_that_does_not_parse_is_never_written(project, blueprint,
                                                     program):
    """
    This reply contains every assertion `backend/app.py` asks for, so the
    substring check passes it. The parser is what catches it, and has to, or
    the syntax error surfaces at `pip install` sixty calls later.
    """
    broken = "def create_app(:\n    CORS\n    register_blueprints\n"
    _, _, report = run(project, blueprint, program,
                       answers={"backend/app.py": broken})

    assert not (project.src / "backend" / "app.py").exists()
    assert report["halted"], "a file that does not parse was written anyway"


class _DeafAuditor(StubModel):
    """A stub whose audit replies never parse as JSON."""

    def __call__(self, prompt, system="", max_tokens=0, **_):
        if "You produce no file" in system:
            self.audits += 1
            return "I could not produce the audit as JSON right now."
        return super().__call__(prompt, system=system,
                                max_tokens=max_tokens, **_)


def test_an_unreadable_audit_is_bounded_per_build_and_heals_across_builds(
        project, blueprint, program):
    """
    VERIFY was the one command whose failure path forgot `attempts`: the cap
    at the top of the run loop never engaged, so every resume re-asked the
    same audit and burned a fresh call on a reply that had already proven
    unreadable -- forever.

    RUN-REARM-009 changed what the cap MEANS. It bounds one build -- a build
    pays at most one attempt per stuck instruction -- but it is no longer a
    life sentence across builds: every new build re-arms the stuck
    instructions once, so a provider that recovered heals the project
    without a human editing program.json.
    """
    verifies = [i for i in program["instructions"] if i["op"] == "VERIFY"]
    assert verifies, "the reference program has no audit to test"

    ex = executor.Executor(project, ask=_DeafAuditor(program),
                           blueprint=blueprint, program=program)
    ex.run()
    assert all(v["status"] == executor.FLAWED for v in verifies)
    assert all(v["attempts"] == 1 for v in verifies)

    # The next resume pays one more call per audit and reaches the cap.
    ex2 = executor.Executor(project, ask=_DeafAuditor(program),
                            blueprint=blueprint, program=program)
    ex2.run()
    assert all(v["attempts"] == executor.MAX_ATTEMPTS for v in verifies)

    # A build past the cap used to skip them forever. Now the build is the
    # retry: it re-arms the audits and pays exactly one attempt each -- no
    # more, or a build that cannot produce would bleed quota forever.
    third = _DeafAuditor(program)
    ex3 = executor.Executor(project, ask=third, blueprint=blueprint,
                            program=program)
    report = ex3.run()
    assert third.audits == len(verifies), (
        "a build past the cap must re-arm each stuck audit exactly once")
    assert all(v["attempts"] == 1 for v in verifies)
    assert report["complete"] is True


# ===== the program itself =====

def test_a_program_with_no_instructions_is_refused(project, blueprint):
    with pytest.raises(executor.ExecutionError):
        executor.Executor(project, ask=StubModel({}), blueprint=blueprint,
                          program={"instructions": []}).run()


def test_a_missing_program_is_named_in_the_error(project, blueprint):
    with pytest.raises(executor.ExecutionError, match="program"):
        executor.Executor(project, ask=StubModel({}), blueprint=blueprint)


class _Recording(StubModel):
    """A stub that keeps the prompts it was asked, for prompt-shape tests."""

    def __init__(self, program, answers=None):
        super().__init__(program, answers)
        self.prompts: list[str] = []

    def __call__(self, prompt, system="", max_tokens=0, **_):
        self.prompts.append(prompt)
        return super().__call__(prompt, system=system, max_tokens=max_tokens,
                                **_)


def test_a_retry_prompt_carries_one_correction_block(project, blueprint,
                                                     program):
    """
    When an instruction already carried a gate note, the note's correction
    went into the prompt and the retry appended a second one -- the model
    read the same "read this before replying again" block twice.
    """
    target = "backend/app.py"
    broken = "def create_app(:\n"
    good = file_for(target, ["def create_app", "CORS", "register_blueprints"])

    instruction = next(i for i in program["instructions"]
                       if executor._target_of(i) == target)
    instruction["note"] = ("imports a module or name this project does not "
                           "have: admin_bp")

    model = _Recording(program, {target: lambda n: broken if n == 1 else good})
    ex = executor.Executor(project, ask=model, blueprint=blueprint,
                           program=program)
    ex.run()

    correction = "read this before replying again"
    counts = [p.count(correction) for p in model.prompts
              if correction in p]
    assert counts, "no correction block was ever sent"
    assert all(c == 1 for c in counts), (
        f"a prompt carried the correction block twice: {counts}")
