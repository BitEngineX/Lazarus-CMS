"""
MRT-08 -- the stop contract: a stopping job stops, and the files say so.

The audit's repro: a job already flagged `stopping` still had its live edit
rewrite a file and come back `ok:true` -- while the lifecycle displayed
STOPPED. `stopping` is polled everywhere else in the codebase (executor,
runtime agent, toolchain) with one rule behind it (jobs.py): stopping must
leave the project consistent and resumable. Live edit and the repair loop
were the two places that never polled it at all.

The contract here: a stop is honoured BEFORE the next mutation; patches
already written are rolled back so the tree matches the status; and the
result says stopped rather than ok.
"""
import pytest

from pathlib import Path

from lazarus.engine.editor import Editor
from lazarus.modules import projects
from lazarus.modules.repair import Repair


APP_JS = "export default function App() { return <h1>before</h1>; }\n"


class _StopJob:
    """A job whose stop flag flips after `after` asks."""

    def __init__(self, after=0):
        self.after = after
        self.asks = 0

    def plan(self, n):
        pass

    def at(self, n, label):
        pass

    def log(self, line):
        pass

    step = log

    def _ask(self):
        self.asks += 1
        return self.asks > self.after

    @property
    def stopping(self):
        return self._asked_once and self.asks > self.after

    @property
    def _asked_once(self):
        return True


class _FlipAfterAsk:
    """The audit's shape: the stop arrives while the work is in flight."""

    def __init__(self, job):
        self.job = job

    def __call__(self, prompt, system="", max_tokens=0, **kw):
        self.job.stopped = True
        return self.reply


def _project(tmp_path):
    project = projects.Project(tmp_path / "projects" / "demo",
                               name="demo").create()
    editor = Editor(str(project.src))
    editor.create("backend/__init__.py", "")
    editor.create("frontend/src/App.jsx", APP_JS)
    editor.create("frontend/dist/index.html", "<h1>before</h1>")
    return project


class _FakeJob:
    def __init__(self):
        self.stopped = False

    def plan(self, n):
        pass

    def at(self, n, label):
        pass

    def log(self, line):
        pass

    step = log

    @property
    def stopping(self):
        return self.stopped


# ───────────────────────────── live edit ───────────────────────────────────


def test_a_stopped_job_never_starts_patching(tmp_path):
    """stopping=True before the loop: no ask, no write, honest result."""
    from lazarus.modules import live_edit

    project = _project(tmp_path)
    job = _FakeJob()
    job.stopped = True
    calls = {"n": 0}

    def ask(*a, **k):
        calls["n"] += 1
        raise AssertionError("a stopped job must not spend an edit call")

    result = live_edit.run_edit(
        project, "change the heading", job=job, ask=ask,
        output_dir=tmp_path / "output")

    assert result["ok"] is False
    assert calls["n"] == 0, "the edit call went out after the stop"
    assert Editor(str(project.src)).read("frontend/src/App.jsx") == APP_JS


def test_a_stop_mid_edit_never_writes_the_inflight_patch(tmp_path):
    """The stop lands while the reply is in flight: the write is refused,
    the tree is untouched, and the result says stopped -- not ok."""
    from lazarus.modules import live_edit

    project = _project(tmp_path)
    job = _FakeJob()

    def ask(prompt, system="", max_tokens=0, **kw):
        job.stopped = True  # the stop arrives while the edit is in flight
        return ("PATH: frontend/src/App.jsx\n```jsx\n"
                "export default function App() { return <h1>after</h1>; }\n```\n")

    result = live_edit.run_edit(
        project, "change the heading", job=job, ask=ask,
        output_dir=tmp_path / "output")

    assert result["ok"] is False, \
        f"a stopped edit reported success: {result}"
    assert result["applied"] == [], result
    assert Editor(str(project.src)).read("frontend/src/App.jsx") == APP_JS, \
        "the in-flight patch was written after the stop"


def test_a_stop_after_a_written_patch_rolls_it_back(tmp_path):
    """The first patch was written, THEN the stop arrives: the tree goes
    back to the mark and the result says rolled back -- side effect and
    status agree, and the deploy phase never runs on half an edit."""
    from lazarus.modules import live_edit

    project = _project(tmp_path)
    job = _FakeJob()
    state = {"asks": 0}

    def ask(prompt, system="", max_tokens=0, **kw):
        state["asks"] += 1
        if state["asks"] == 1:
            return ("PATH: frontend/src/App.jsx\n```jsx\n"
                    "export default function App() { return <h1>after</h1>; }\n```\n")
        job.stopped = True  # the stop arrives before the second patch lands
        return ""

    result = live_edit.run_edit(
        project, "update the app and the index page", job=job, ask=ask,
        output_dir=tmp_path / "output")

    assert result["ok"] is False
    assert "frontend/src/App.jsx" in result["rolled_back"], result
    assert Editor(str(project.src)).read("frontend/src/App.jsx") == APP_JS, \
        "the written patch survived the stop"


# ───────────────────────────── repair loop ─────────────────────────────────


def _repair_fixture(tmp_path):
    project = projects.Project(tmp_path / "projects" / "svc",
                               name="svc").create()
    editor = Editor(str(project.src))
    editor.create("backend/broken.py", "VALUE = 1\n")
    return project, editor


def _failing_check(editor):
    """A failure in the exact shape repair reads: a traceback frame."""
    from lazarus.modules import toolchain
    frame = (Path(editor.root) / "backend" / "broken.py").as_posix()
    detail = (f'Traceback (most recent call last):\n'
              f'  File "{frame}", line 1, in <module>\n'
              f'NameError: x is not defined')
    return lambda: toolchain.Step("import", False, detail)


def test_a_stopped_job_makes_no_repair_rewrite(tmp_path):
    """The stop lands between rounds: the file is left exactly as it was."""
    project, editor = _repair_fixture(tmp_path)
    job = _FakeJob()

    def ask(prompt, system="", max_tokens=0, **kw):
        job.stopped = True  # the stop arrives before the rewrite
        return "PATH: backend/broken.py\n```python\nVALUE = 42\n```\n"

    fixer = Repair(project, ask=ask, editor=editor, job=job)
    outcome = fixer.run(_failing_check(editor))

    assert outcome["ok"] is False
    assert outcome["fixed"] == [], f"a stopped repair rewrote: {outcome}"
    assert editor.read("backend/broken.py") == "VALUE = 1\n"


def test_a_stop_before_the_first_repair_round_is_honoured(tmp_path):
    project, editor = _repair_fixture(tmp_path)
    job = _FakeJob()
    job.stopped = True

    def ask(*a, **k):
        raise AssertionError("a stopped repair must not spend a call")

    fixer = Repair(project, ask=ask, editor=editor, job=job)
    outcome = fixer.run(_failing_check(editor))

    assert outcome["ok"] is False
    assert outcome["fixed"] == []
    assert editor.read("backend/broken.py") == "VALUE = 1\n"
