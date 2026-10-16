"""
MRT-07 -- a live edit of frontend source must reach the deployed site, or
say honestly that it did not.

The audit's repro: a patch to `App.jsx` was written to the source tree,
reported `applied: 1, ok: true` -- and `output_exists: false`. The hot
rebuild knew two file classes: backend .py (restart + probe) and
dist/*.html (copy). Everything else -- the JSX, CSS and JS the site is
actually made of -- was silently dropped on the floor between the source
tree and the deployed output.

The fix is the remediation's build→validate→publish→rollback arm: a patched
frontend source triggers a real npm build; a failed build rolls the patch
back and reports the failure; a successful build publishes EVERY dist file
the rebuild produced, not just the pages a previous heuristic named.
"""
import pytest

from lazarus.engine.editor import Editor
from lazarus.modules import projects, toolchain


APP_JS = "export default function App() { return <h1>before</h1>; }\n"
APP_JS_AFTER = "export default function App() { return <h1>after</h1>; }\n"


def _project(tmp_path):
    project = projects.Project(tmp_path / "projects" / "demo",
                               name="demo").create()
    editor = Editor(str(project.src))
    editor.create("backend/__init__.py", "")
    editor.create("backend/app.py",
                  "from flask import Flask\n"
                  "def create_app():\n"
                  "    app = Flask(__name__)\n"
                  "    return app\n")
    editor.create("frontend/src/App.jsx", APP_JS)
    editor.create("frontend/dist/index.html", "<h1>before</h1>")
    editor.create("frontend/dist/about.html", "<p>before</p>")
    editor.create("frontend/dist/style.css", "h1 { color: red; }\n")
    output = tmp_path / "output"
    output.mkdir()
    (output / "index.html").write_text("<h1>OLD DEPLOYED</h1>", encoding="utf-8")
    return project, output


class _StubAsk:
    def __init__(self, reply):
        self.reply = reply
        self.calls = 0

    def __call__(self, prompt, system="", max_tokens=0, **kw):
        self.calls += 1
        return self.reply


def _app_jsx_patch():
    return (f"PATH: frontend/src/App.jsx\n"
            f"```jsx\n{APP_JS_AFTER}```\n")


class _FakeJob:
    def plan(self, n):
        pass

    def at(self, n, label):
        pass

    def log(self, line):
        pass

    step = log

    @property
    def stopping(self):
        return False


# ─────────────────── the false success, now impossible ─────────────────────


def test_a_frontend_source_edit_reaches_the_deployed_output(tmp_path,
                                                            monkeypatch):
    """Source patch → npm build → ALL dist files published, not just pages."""
    project, output = _project(tmp_path)
    built = {"calls": 0}

    def fake_build_frontend(src, *, job=None):
        built["calls"] += 1
        # a real rebuild produces hashed bundles the old heuristic never knew
        (project.src / "frontend" / "dist" / "bundle.js").write_text(
            "/* rebuilt */", encoding="utf-8")
        (project.src / "frontend" / "dist" / "index.html").write_text(
            "<h1>after</h1>", encoding="utf-8")
        return toolchain.Step("npm run build", True, "vite build ok")

    monkeypatch.setattr(toolchain, "build_frontend", fake_build_frontend)

    from lazarus.modules import live_edit
    result = live_edit.run_edit(
        project, "the app heading must say after",
        job=_FakeJob(), ask=_StubAsk(_app_jsx_patch()), output_dir=output)

    assert built["calls"] == 1, \
        "a frontend source patch must trigger the npm build"
    assert result["ok"] is True
    assert result["applied"] == ["frontend/src/App.jsx"]
    # the rebuild's artifacts are on the deployed output -- including the
    # bundle the old pages-only heuristic would never have copied
    assert (output / "bundle.js").is_file(), \
        "the rebuilt bundle never reached the deployed output"
    assert (output / "index.html").read_text(encoding="utf-8") == "<h1>after</h1>"
    assert (output / "style.css").is_file()


def test_a_broken_frontend_build_rolls_back_and_reports(tmp_path, monkeypatch):
    """npm fails → the patch is undone, the failure is honest, no publish."""
    project, output = _project(tmp_path)
    monkeypatch.setattr(
        toolchain, "build_frontend",
        lambda src, *, job=None: toolchain.Step(
            "npm run build", False, "SyntaxError in App.jsx"))

    from lazarus.modules import live_edit
    result = live_edit.run_edit(
        project, "change the app heading",
        job=_FakeJob(), ask=_StubAsk(_app_jsx_patch()), output_dir=output)

    assert result["ok"] is False, \
        "a failed build must not be reported as an applied edit"
    assert "frontend/src/App.jsx" in result["rolled_back"]
    editor = Editor(str(project.src))
    assert editor.read("frontend/src/App.jsx") == APP_JS, \
        "the source patch survived a failed build"
    assert not (output / "bundle.js").exists()
    assert (output / "index.html").read_text(
        encoding="utf-8") == "<h1>OLD DEPLOYED</h1>"


# ─────────────── the paths that already worked, kept honest ────────────────


def test_a_dist_page_edit_still_publishes_without_a_rebuild(tmp_path,
                                                            monkeypatch):
    """Patching dist/*.html directly stays a cheap copy -- no npm involved."""
    project, output = _project(tmp_path)
    built = {"calls": 0}

    def fake_build_frontend(src, *, job=None):
        built["calls"] += 1
        return toolchain.Step("npm run build", True, "")

    monkeypatch.setattr(toolchain, "build_frontend", fake_build_frontend)

    from lazarus.modules import live_edit
    result = live_edit.run_edit(
        project, "update the deployed about page",
        job=_FakeJob(),
        ask=_StubAsk("PATH: frontend/dist/about.html\n```html\n"
                     "<html><body><div><p>about</p></div></body></html>\n```\n"),
        output_dir=output)

    assert built["calls"] == 0, \
        "a dist-only edit must not trigger the npm build"
    assert result["ok"] is True
    assert (output / "about.html").is_file()


def test_a_backend_edit_still_restarts_and_probes(tmp_path, monkeypatch):
    """The backend path is untouched by the frontend branch."""
    project, output = _project(tmp_path)
    restarted = {"stop": 0, "start": 0}

    from lazarus.modules import runtime
    monkeypatch.setattr(runtime, "stop", lambda src: restarted.__setitem__(
        "stop", restarted["stop"] + 1) or True)
    monkeypatch.setattr(runtime, "start",
                        lambda src, **kw: restarted.__setitem__(
                            "start", restarted["start"] + 1)
                        or toolchain.Step("serve", True, "http://x/"))
    monkeypatch.setattr(runtime, "status",
                        lambda src: {"running": True, "pid": 1, "port": 5,
                                     "url": "http://x/"})
    monkeypatch.setattr(runtime, "smoke_probe",
                        lambda src, job=None, **kw: toolchain.Step(
                            "smoke", True, "GET / -> 200"))
    built = {"calls": 0}
    monkeypatch.setattr(toolchain, "build_frontend",
                        lambda src, *, job=None: built.__setitem__(
                            "calls", built["calls"] + 1)
                        or toolchain.Step("npm run build", True, ""))

    from lazarus.modules import live_edit
    result = live_edit.run_edit(
        project, "add a header comment to the backend",
        job=_FakeJob(),
        ask=_StubAsk("PATH: backend/app.py\n```python\n"
                     "from flask import Flask\n"
                     "# patched\n"
                     "def create_app():\n"
                     "    app = Flask(__name__)\n"
                     "    return app\n```\n"),
        output_dir=output)

    assert result["ok"] is True
    assert restarted["stop"] == 1 and restarted["start"] == 1
    assert built["calls"] == 0, \
        "a backend-only edit must not trigger the npm build"
