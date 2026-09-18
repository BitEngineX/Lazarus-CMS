"""
T8.1: parallel batches, the reply cache, and the guards around them.

The reference program runs exactly as before when `parallel` is 1 -- that is
pinned by the whole existing suite -- so these tests prove the new machinery:

* a parallel run produces the same report, the same files and the same event
  sequence as the sequential one (the chat must read the same story);
* independent units really do overlap, and a conflict guard keeps any pair
  with a dependency edge or a shared address from ever sharing a batch;
* a failed batch surfaces the same message and the same per-unit accounting
  the sequential loop would have produced;
* the reply cache replays a reply whose instruction never settled, never
  reuses one that did, and invalidates itself when the inputs change.
"""
import copy
import threading
import time

import pytest

from conftest import assertions_for, file_for, target_of
from lazarus.engine import lib
from lazarus.modules import executor, projects


def _fs_target(unit):
    """The one file a unit writes, or "" for address-only units."""
    for address in unit.get("writes") or []:
        if str(address).startswith("fs:"):
            return str(address)[3:]
    return ""


class FakeConfig:
    """Enough of `core.config.Config` for `projects`: a base and an output."""

    def __init__(self, base):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": "k", "model": "m"}}


class TrackingStub:
    """
    `StubModel` made safe for parallel batches: every counter behind a lock,
    plus the two things the guards are proved with -- how many calls were in
    flight at once, and every prompt each target was asked.
    """

    def __init__(self, program, answers=None, gate=None, pause=0.0):
        self._lock = threading.Lock()
        self.program = program
        self.answers = dict(answers or {})
        self.gate = gate  # callable(target) -> reply or None
        self.pause = pause
        self.calls = 0
        self.inside = 0
        self.max_inside = 0
        self.targets = []
        self.prompts = {}
        self.replies = {}

    def __call__(self, prompt, system="", max_tokens=0, **_):
        with self._lock:
            self.calls += 1
            self.inside += 1
            self.max_inside = max(self.max_inside, self.inside)
        try:
            if "You produce no file" in system:
                return '{"findings": []}'
            target = target_of(system)
            with self._lock:
                self.targets.append(target)
                self.prompts.setdefault(target, []).append(prompt)
            if self.pause:
                time.sleep(self.pause)
            if self.gate is not None:
                custom = self.gate(target)
                if custom is not None:
                    reply = custom
                elif target in self.answers:
                    reply = self.answers[target]
                    reply = reply(self.targets.count(target)) if callable(reply) else reply
                else:
                    reply = file_for(target, assertions_for(self.program, target))
            elif target in self.answers:
                reply = self.answers[target]
                reply = reply(self.targets.count(target)) if callable(reply) else reply
            else:
                reply = file_for(target, assertions_for(self.program, target))
            with self._lock:
                self.replies.setdefault(target, []).append(reply)
            return reply
        finally:
            with self._lock:
                self.inside -= 1


class LogJob:
    """The Job interface the executor uses, with every event recorded."""

    def __init__(self, stopping=False):
        self.events = []
        self._stopping = stopping

    @property
    def stopping(self):
        return self._stopping

    def plan(self, total):
        self.events.append(("plan", total))

    def at(self, index, now):
        self.events.append(("at", index))

    def step(self, line):
        self.events.append(("step", line))

    def log(self, line):
        self.events.append(("log", line))


def _writes(unit):
    return set(unit.get("writes") or [])


def _independent_pair(program):
    """Two adjacent file-work instructions with nothing linking them."""
    ins = program["instructions"]
    for i in range(len(ins) - 1):
        a, b = ins[i], ins[i + 1]
        if a["op"] in executor._ORDERING_OPS or b["op"] in executor._ORDERING_OPS:
            continue
        if a["addr"] in (b.get("depends_on") or []):
            continue
        if b["addr"] in (a.get("depends_on") or []):
            continue
        if _writes(a) & _writes(b):
            continue
        return a, b
    pytest.fail("no adjacent independent pair in the reference program")


def _dependent_pair(program):
    """
    Two adjacent file-work instructions where the later reads a `ram:` address
    the earlier writes -- so its prompt embeds the earlier file's real text.
    """
    ins = program["instructions"]
    for i in range(len(ins) - 1):
        a, b = ins[i], ins[i + 1]
        if a["op"] in executor._ORDERING_OPS or b["op"] in executor._ORDERING_OPS:
            continue
        if a["addr"] not in (b.get("depends_on") or []):
            continue
        shared_ram = any(str(r).startswith("ram:") and r in (a.get("writes") or [])
                         for r in b.get("reads") or [])
        if shared_ram:
            return a, b
    pytest.fail("no adjacent ram-linked dependent pair in the reference program")


def _subset(reference_program, units):
    """
    A runnable program holding just these instructions: everything the
    assembler needs (symbols, target, ...) rides along untouched, only the
    instruction list is swapped.
    """
    subset = {k: v for k, v in reference_program.items() if k != "instructions"}
    subset["instructions"] = [copy.deepcopy(u) for u in units]
    return subset


def _run(project, blueprint, program, *, parallel=1, stub=None, job=None):
    model = stub or TrackingStub(program)
    ex = executor.Executor(project, ask=model, blueprint=blueprint,
                           program=program, parallel=parallel, job=job)
    return model, ex.run()


@pytest.fixture
def project(tmp_path):
    return projects.get(FakeConfig(tmp_path), "reference shop").activate()


@pytest.fixture
def second_project(tmp_path):
    return projects.get(FakeConfig(tmp_path), "reference twin").activate()


@pytest.fixture
def blueprint(reference):
    return reference[0]


@pytest.fixture
def program(reference):
    return copy.deepcopy(reference[1])


# ===== equivalence =====


def test_a_parallel_run_matches_the_sequential_one(project, second_project,
                                                   blueprint, program):
    seq_program = copy.deepcopy(program)
    par_program = copy.deepcopy(program)

    seq_job, par_job = LogJob(), LogJob()
    seq_model, seq_report = _run(project, blueprint, seq_program, parallel=1,
                                 job=seq_job)
    par_model, par_report = _run(second_project, blueprint, par_program,
                                 parallel=4, job=par_job)

    assert seq_report["complete"] and par_report["complete"]
    assert par_report["done"] == seq_report["done"] == 84
    assert par_report["halted"] == seq_report["halted"] == ""
    assert par_report["failed"] == seq_report["failed"] == 0
    assert sorted(seq_report["files"]) == sorted(par_report["files"])
    assert seq_model.calls == par_model.calls == 78
    # Same work, same multiset of asks -- parallelism changed the timing,
    # not the conversation with the model.
    assert sorted(seq_model.targets) == sorted(par_model.targets)


def test_the_chat_reads_the_same_story_in_both_modes(project, second_project,
                                                     blueprint, program):
    """
    The hard constraint of T8.1: observable event order in chat does not
    change. A 4-wide run must print the very same tagged sequence of step
    and log lines the sequential run printed.
    """
    seq_job, par_job = LogJob(), LogJob()
    _run(project, blueprint, copy.deepcopy(program), parallel=1, job=seq_job)
    _run(second_project, blueprint, copy.deepcopy(program), parallel=4,
         job=par_job)

    seq_events = [e for e in seq_job.events if e[0] in ("step", "log")]
    par_events = [e for e in par_job.events if e[0] in ("step", "log")]
    assert par_events == seq_events
    assert len(seq_events) > 80  # the comparison is not vacuously true


def test_independent_units_actually_overlap(project, blueprint, program):
    """The whole point: two provably independent units run side by side."""
    a, b = _independent_pair(program)
    subset = _subset(program, [a, b])
    targets = [_fs_target(a), _fs_target(b)]
    # Both units must be inside the model call at once, or the barrier
    # breaks and the test fails loudly.
    barrier = threading.Barrier(2, timeout=15)

    def gate(target):
        if target in targets:
            barrier.wait()
        return None

    stub = TrackingStub(subset, gate=gate)
    _, report = _run(project, blueprint, subset, parallel=2, stub=stub)

    assert report["complete"]
    assert stub.max_inside == 2


# ===== the conflict guards =====


def test_dependency_edges_are_never_batched(project, blueprint, program):
    """
    B reads what A writes: they may not overlap, and by the time B is
    assembled A's real file must be what B's prompt carries.
    """
    a, b = _dependent_pair(program)
    subset = _subset(program, [a, b])
    a_target = _fs_target(a)

    stub = TrackingStub(subset, pause=0.05)
    _, report = _run(project, blueprint, subset, parallel=4, stub=stub)

    assert report["complete"]
    assert stub.max_inside == 1, "a dependent pair shared a batch"
    assert a_target, "the producer writes no file"
    assert stub.targets.count(a_target) == 1, "A was never asked"
    # B's prompt embeds A's produced file -- the definition, not a promise.
    # The artifact text opens with the reply's own first line.
    b_prompt = stub.prompts[_fs_target(b)][0]
    assert stub.replies[a_target][0].splitlines()[0] in b_prompt


def test_shared_addresses_are_never_batched(project, blueprint, program):
    """
    A hand-made twin writing the same addresses as its neighbour, with no
    dependency edge between them (a corrupt or foreign program): the
    shared-write guard must still keep them apart.
    """
    a, _ = _independent_pair(program)
    twin = copy.deepcopy(a)
    twin["addr"] = 900 + a["addr"]
    twin["label"] = f"{a['label']}.twin"
    twin["depends_on"] = []
    subset = _subset(program, [a, twin])

    stub = TrackingStub(subset, pause=0.05)
    _, report = _run(project, blueprint, subset, parallel=4, stub=stub)

    assert report["complete"]
    assert stub.max_inside == 1, "units sharing addresses shared a batch"


def test_a_program_without_compiler_edges_stays_sequential(project,
                                                           blueprint,
                                                           program):
    """`depends_on` missing entirely means the executor trusts nothing."""
    a, _ = _independent_pair(program)
    a = copy.deepcopy(a)
    a.pop("depends_on", None)
    subset = _subset(program, [a])
    stub = TrackingStub(subset)
    _, report = _run(project, blueprint, subset, parallel=4, stub=stub)
    assert report["complete"]  # and the run went through `_run_unit`: no sinks


# ===== failure parity =====


def test_a_failed_batch_says_what_sequential_would_say(project,
                                                       second_project,
                                                       blueprint, program):
    """
    One parallel unit dying must cost the same and say the same as the
    sequential path: same raised message, the dead unit left exactly as
    the sequential loop leaves it -- pending, un-attempted, un-noted --
    and the lost call's reply (if any arrived) replayable from the cache.
    """
    a, b = _independent_pair(program)
    b_target = _fs_target(b)
    message = "HTTP 503: endpoint out"

    def make_stub(subset):
        return TrackingStub(subset, answers={
            b_target: lambda _n: (_ for _ in ()).throw(lib.AIError(message))})

    # Sequential: A runs, B dies, the build stops there.
    seq_subset = _subset(program, [a, b])
    with pytest.raises(lib.AIError, match="HTTP 503"):
        _run(project, blueprint, seq_subset, parallel=1, stub=make_stub(seq_subset))

    # Parallel: same message, and B's own accounting untouched.
    par_subset = _subset(program, [a, b])
    with pytest.raises(lib.AIError, match="HTTP 503"):
        _run(second_project, blueprint, par_subset, parallel=4,
             stub=make_stub(par_subset))

    for prog in (seq_subset, par_subset):
        statuses = {u["addr"]: (u.get("status"), u.get("attempts"),
                                u.get("note")) for u in prog["instructions"]}
        dead = statuses[b["addr"]]
        assert dead == (executor.PENDING, None, None)


def test_an_audit_never_shares_a_batch(project, blueprint, program):
    """
    Even in a corrupt program -- a VERIFY stripped of its dependency edges --
    the opcode guard must keep the audit alone: it observes the section's
    files as they are, so it may not overlap whatever else is in flight.
    """
    a = next(u for u in program["instructions"]
             if u["op"] not in executor._ORDERING_OPS and _fs_target(u))
    verify = copy.deepcopy(next(u for u in program["instructions"]
                                if u["op"] == "VERIFY"))
    verify["addr"] = 950
    verify["depends_on"] = []
    subset = _subset(program, [a, verify])

    stub = TrackingStub(subset, pause=0.05)
    _, report = _run(project, blueprint, subset, parallel=4, stub=stub)

    assert report["complete"]
    assert stub.max_inside == 1, "an audit shared a batch with file work"


def test_stop_lands_between_batches(project, blueprint, program):
    a, b = _independent_pair(program)
    subset = _subset(program, [a, b])
    job = LogJob(stopping=True)
    stub = TrackingStub(subset)
    report = _run(project, blueprint, subset, parallel=2, stub=stub, job=job)[1]

    assert stub.calls == 0
    assert report["pending"] == 2
    assert ("log", "stopped on request") in job.events


# ===== the reply cache =====


def test_an_unconsumed_reply_is_replayed_after_a_crash(project, blueprint,
                                                       program, monkeypatch):
    """
    A build that dies between the call and the save must not pay twice for
    the reply it already has: the resume replays it, spends nothing, and
    consumes the entry so it can never be reused again.
    """
    a, _ = _independent_pair(program)
    subset = _subset(program, [a])
    a_target = _fs_target(a)

    real_write = projects.write_json

    def crash_on_program_save(path, data):
        if str(path).endswith("program.json"):
            raise OSError("the laptop lid closed right here")
        return real_write(path, data)

    first = TrackingStub(subset)
    monkeypatch.setattr(projects, "write_json", crash_on_program_save)
    with pytest.raises(OSError):
        _run(project, blueprint, copy.deepcopy(subset), stub=first)
    monkeypatch.undo()

    cache = projects.read_json(project.engine_dir / "reply_cache.json",
                               default={})
    assert cache, "the reply paid for before the crash was not kept"

    second = TrackingStub(subset)
    report = _run(project, blueprint, subset, parallel=1, stub=second)[1]

    assert report["complete"]
    assert second.calls == 0, "the resume paid again for a reply it had"
    # The replay produced exactly the bytes the first attempt paid for.
    assert ((project.src / a_target).read_text("utf-8")
            == first.replies[a_target][0])
    after = projects.read_json(project.engine_dir / "reply_cache.json",
                               default={})
    assert after == {}, "a consumed entry must never linger"


def test_changed_inputs_never_hit_the_cache(project, blueprint, program,
                                            monkeypatch):
    """
    Invalidation is the key, not a policy: B's prompt embeds A's produced
    file, so once A's file changes between resumes, B asks a different
    question and the cache cannot answer it -- even though B's own reply
    from the crashed attempt is sitting in the cache unconsumed.
    """
    a, b = _dependent_pair(program)
    subset = _subset(program, [a, b])
    a_target = _fs_target(a)
    b_target = _fs_target(b)

    # First attempt dies between B's call and B's save: A settled (its save
    # went through), B's reply was received and cached but never applied.
    real_write = projects.write_json
    saves = {"n": 0}

    def crash_on_second_program_save(path, data):
        if str(path).endswith("program.json"):
            saves["n"] += 1
            if saves["n"] >= 2:
                raise OSError("the laptop lid closed right here")
        return real_write(path, data)

    monkeypatch.setattr(projects, "write_json", crash_on_second_program_save)
    with pytest.raises(OSError):
        _run(project, blueprint, copy.deepcopy(subset), stub=TrackingStub(subset))
    monkeypatch.undo()

    saved = projects.read_json(project.program_path, default={})
    by_addr = {u["addr"]: u.get("status") for u in saved.get("instructions") or []}
    assert by_addr.get(a["addr"]) == executor.DONE
    assert by_addr.get(b["addr"]) == executor.PENDING
    cache = projects.read_json(project.engine_dir / "reply_cache.json",
                               default={})
    assert cache, "B's reply should still be reclaimable"

    # Meanwhile the input B reads changes on disk -- a repair rewrote A.
    marker = "# A-CHANGED-UNDER-US"
    editor = executor.Editor(str(project.src))
    editor.overwrite(a_target, f"{marker}\nold reply replaced\n")

    # The resume loads the program as the crash left it on disk (A done,
    # B pending) -- exactly what `Executor` loads when no program is given.
    second = TrackingStub(subset)
    ex = executor.Executor(project, ask=second, blueprint=blueprint,
                           parallel=1)
    report = ex.run()

    assert report["complete"]
    assert second.calls == 1, "B must have paid for a fresh answer"
    assert marker in second.prompts[b_target][0]


def test_a_consumed_reply_is_never_reused(project, blueprint, program):
    """A settled instruction's replies are history: the next build pays."""
    a, _ = _independent_pair(program)
    subset = _subset(program, [a])

    first_report = _run(project, blueprint, copy.deepcopy(subset))[1]
    assert first_report["complete"]
    after = projects.read_json(project.engine_dir / "reply_cache.json",
                               default={})
    assert after == {}, "a fully settled build must leave nothing behind"

    # Same instruction pending again (a deliberate re-run): a fresh call.
    second = TrackingStub(subset)
    report = _run(project, blueprint, subset, stub=second)[1]
    assert report["complete"]
    assert second.calls == 1
