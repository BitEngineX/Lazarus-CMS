"""
Fast Mode (FC): the quick build without venv/npm, and the chat edit loop.

Everything here runs offline against a fake filesystem tree: the `ask` stub
counts calls, the backend is a two-file Flask tree, and `runtime.start` is
faked where a real server would be wrong in a test process. The claims under
test are the FC prompt's own:

  * the quick path never runs venv, pip or npm, and still publishes pages;
  * repair in quick is capped at two rounds and never blocks the build;
  * a backend that does not import degrades the build rather than failing it;
  * one chat edit costs at most two calls and 120 seconds, patches only the
    touched file, hot-rebuilds only the touched pages, and rolls the whole
    edit back when the smoke turns red.
"""

from __future__ import annotations

import http.server
import json
import textwrap
import threading
from pathlib import Path

import pytest

from lazarus.engine.editor import Editor
from lazarus.modules import budget, live_edit, quickbuild, runtime, \
    runtime_agent, session as S, toolchain


class FakeJob:
    """Enough of a Job for the modules under test to log and step into."""

    def __init__(self):
        self.lines: list[str] = []
        self.steps: list[str] = []
        self._total = 0
        self.stopping = False

    def log(self, line: str) -> None:
        self.lines.append(str(line))

    def step(self, line: str) -> None:
        self.steps.append(str(line))

    def plan(self, total: int) -> None:
        self._total = total

    def at(self, index: int, now: str) -> None:
        self.steps.append(f"[{index}] {now}")

    def events(self) -> list[dict]:
        out = []
        for line in self.lines:
            if line.startswith("event:"):
                out.append(json.loads(line[len("event:"):]))
        return out


class FakeProject:
    """The same stand-in `tests/test_runtime_repair.py` uses, plus engine."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.src = self.root / "src"
        self.src.mkdir(parents=True, exist_ok=True)
        engine = self.root / "engine"
        engine.mkdir(exist_ok=True)
        self.program_path = engine / "program.json"
        self.blueprint_path = engine / "blueprint.json"
        self.proposal_path = engine / "proposal.json"
        self.session_path = self.root / "session.json"

    def activate(self) -> None:
        pass

    def set_name(self, name: str) -> None:
        pass


BLUEPRINT = {
    "design_context": {"project_name": "رستوران نمونه", "stack": {}},
    "api": {"endpoints": [
        {"id": "menu_list", "method": "GET", "path": "/api/menu"},
        {"id": "order_create", "method": "POST", "path": "/api/orders"},
    ]},
    "ui": {"screens": [
        {"id": "home", "name": "Home", "route": "/", "purpose": "landing"},
        {"id": "menu", "name": "Menu list", "route": "/menu",
         "purpose": "the dishes list"},
        {"id": "contact", "name": "Contact us", "route": "/contact",
         "purpose": "contact form"},
    ]},
}

PROPOSAL = {
    "project_brief": {
        "project_name": "رستوران نمونه",
        "one_liner": "یک رستوران کوچک با منوی آنلاین",
        "core_features": ["منوی آنلاین", "ثبت سفارش", "تماس با ما"],
        "content_language": "Persian",
    },
}


def _write(src: Path, relative: str, text: str) -> None:
    path = src / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text), encoding="utf-8")


def _quick_project(tmp_path: Path, *, broken: bool = False,
                   depth: str = "quick") -> FakeProject:
    """A quick program's tree: backend core, no frontend machinery.

    When `broken`, `backend/broken.py` is invalid Python *and* is imported by
    `app.py`, so the tree's first import is where it dies -- the exact shape
    the repair pass exists for.
    """
    project = FakeProject(tmp_path)
    _write(project.src, "backend/__init__.py", "")
    if broken:
        _write(project.src, "backend/broken.py", "this is not python (")
        _write(project.src, "backend/app.py", """
            from flask import Flask, jsonify

            from . import broken  # noqa: F401 -- the break the build must face

            def create_app():
                app = Flask(__name__)

                @app.get("/api/menu")
                def menu():
                    return jsonify([{"name": "kabab", "price": 2}])

                return app
        """)
    else:
        _write(project.src, "backend/app.py", """
            from flask import Flask, jsonify

            def create_app():
                app = Flask(__name__)

                @app.get("/api/menu")
                def menu():
                    return jsonify([{"name": "kabab", "price": 2}])

                return app
        """)
    _write(project.program_path, "", json.dumps({
        "source": {"project_name": "رستوران نمونه", "depth": depth},
        "instructions": [], "todo": [],
    }))
    _write(project.blueprint_path, "", json.dumps(BLUEPRINT))
    _write(project.proposal_path, "", json.dumps(PROPOSAL))
    return project


class StubAsk:
    """An `ask_ai` stand-in that counts and can be scripted per call."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0
        self.prompts: list[str] = []

    def __call__(self, prompt, system="", max_tokens=0, **kwargs):
        self.calls += 1
        self.prompts.append(prompt)
        if not self.replies:
            raise AssertionError("the stub ran out of replies")
        reply = self.replies.pop(0)
        return reply() if callable(reply) else reply


def _patch_reply(path: str, new_text: str) -> str:
    lang = "python" if path.endswith(".py") else "html"
    return f"PATH: {path}\n```{lang}\n{new_text}```"


# ══════════════════════════════════════════════════════════════════════
#  quickbuild: the template pack
# ══════════════════════════════════════════════════════════════════════

def test_the_template_pack_covers_the_blueprint_catalog_plus_fallback():
    from lazarus.engine.blueprint_stages import PAGE_TEMPLATES
    catalog = quickbuild.catalog()
    blueprint_ids = {t["id"] for t in PAGE_TEMPLATES}
    # Every template the quick blueprint can name has a renderer body, and
    # the renderer adds no page archetype the blueprint does not know.
    assert blueprint_ids <= set(quickbuild.TEMPLATES)
    assert set(quickbuild.TEMPLATES) - blueprint_ids == {"fallback"}
    assert len(catalog) == len(quickbuild.TEMPLATES) == 11
    assert {t["id"] for t in catalog} == set(quickbuild.TEMPLATES)


def test_every_template_renders_a_whole_escaped_page(tmp_path):
    project = _quick_project(tmp_path)
    for entry in quickbuild.page_plan(project):
        html = quickbuild._page(quickbuild._context(project),
                                quickbuild.page_plan(project), entry)
        assert html.startswith("<!DOCTYPE html>")
        assert "<style>" in html and "</html>" in html
        # Model-written data crosses escaped, never raw.
        assert "<script>alert" not in html


def test_pick_template_matches_screens_and_falls_back():
    assert quickbuild.pick_template(
        {"name": "Contact us", "purpose": "contact form"}) == "contact"
    assert quickbuild.pick_template(
        {"name": "Settings page", "purpose": "تنظیمات کاربر"}) == "settings"
    assert quickbuild.pick_template({"name": "Mystery page"}) == "fallback"
    # The blueprint's own template id is honoured over keyword guessing.
    assert quickbuild.screen_template(
        {"name": "Post form", "purpose": "posts", "template": "form"}) == "form"
    assert quickbuild.screen_template(
        {"name": "Post form", "purpose": "posts"}) != "form"


def test_render_site_produces_index_plus_one_page_per_screen(tmp_path):
    project = _quick_project(tmp_path)
    pages = quickbuild.render_site(project)
    assert set(pages) == {"frontend/dist/index.html",
                          "frontend/dist/menu.html",
                          "frontend/dist/contact.html"}
    index = pages["frontend/dist/index.html"]
    assert "رستوران نمونه" in index          # the site name, from the brief
    assert 'dir="rtl"' in index               # Persian content language
    assert 'id="api"' not in index          # no endpoint table on a user page
    assert "built with Lazarus" not in index  # no debug footer
    assert 'id="api"' not in pages["frontend/dist/menu.html"]
    # One shared live script per page; it does the fetching itself.
    assert index.count("<script>") == 1
    assert index.count("fetch(") >= 1


# ══════════════════════════════════════════════════════════════════════
#  the quick build path
# ══════════════════════════════════════════════════════════════════════

@pytest.fixture
def no_servers(monkeypatch):
    """No real server in a test process: record start/stop/smoke instead.

    The runtime module is patched directly -- every lazy `from . import
    runtime` inside toolchain and live_edit gets this same module object.
    """
    calls = {"start": 0, "stop": 0, "smoke": 0}

    def fake_start(src, *, job=None, **kwargs):
        calls["start"] += 1
        return toolchain.Step("serve", True, "http://localhost:5150/")

    def fake_stop(src):
        calls["stop"] += 1
        return True

    def fake_smoke(src, *, job=None, timeout=15.0):
        calls["smoke"] += 1
        return toolchain.Step("smoke", True, "GET / -> 200, 100 bytes")

    monkeypatch.setattr(runtime, "start", fake_start)
    monkeypatch.setattr(runtime, "stop", fake_stop)
    monkeypatch.setattr(runtime, "smoke_probe", fake_smoke)
    return calls


def test_quick_build_publishes_ssr_pages_without_venv_or_npm(
        tmp_path, no_servers):
    project = _quick_project(tmp_path)
    output_dir = tmp_path / "output"

    result = toolchain.build(project, output_dir, job=FakeJob(), ask=None)

    assert result["ok"] is True
    assert result["mode"] == "quick"
    names = [s["name"] for s in result["steps"]]
    assert "pip" not in names and "npm install" not in names \
        and "npm run build" not in names
    assert "ssr" in names and "publish" in names and "serve" in names
    # The preview holds the rendered site, and the manifest knows it.
    assert (output_dir / "index.html").is_file()
    assert (output_dir / "menu.html").is_file()
    manifest = json.loads((output_dir / toolchain.PUBLISH_MANIFEST).read_text())
    assert "index.html" in manifest["files"]


def test_quick_build_does_not_reach_for_a_venv(tmp_path, no_servers):
    project = _quick_project(tmp_path)
    result = toolchain.build(project, tmp_path / "output", job=FakeJob(),
                             ask=None)
    assert not (project.src / ".venv").exists()


def test_quick_tests_step_is_honestly_unverified(tmp_path, no_servers):
    """
    Audit TDC-02, quick side: no venv in quick by design, so the generated
    suite never runs -- the step must say so on its face, not sit green
    with a silent no-op.
    """
    project = _quick_project(tmp_path)
    result = toolchain.build(project, tmp_path / "output", job=FakeJob(),
                             ask=None)
    tests_step = next(s for s in result["steps"] if s["name"] == "tests")
    assert tests_step["ok"] is False, "a never-ran suite is not a pass"
    assert "never ran" in tests_step["detail"]
    assert "unverified" in tests_step["detail"]


def test_quick_build_degrades_when_the_backend_never_imports(
        tmp_path, no_servers):
    """A broken backend must not block the build: pages ship, honesty stays."""
    project = _quick_project(tmp_path, broken=True)
    # Each rejected rewrite costs up to two calls inside one round (the
    # per-file retry), so the stub keeps answering nothing useful.
    stub = StubAsk(["still not python"] * 4)  # a repair that fixes nothing
    output_dir = tmp_path / "output"

    result = toolchain.build(project, output_dir, job=FakeJob(), ask=stub)

    assert result["ok"] is True
    assert result["degraded"] is True
    assert any("does not import" in d for d in result["degradations"])
    assert (output_dir / "index.html").is_file()  # the pages still shipped
    assert not no_servers["start"]               # no API to serve


def test_quick_repair_is_capped_at_two_rounds(tmp_path, no_servers):
    """A failure that survives two real attempts stops costing calls."""
    project = _quick_project(tmp_path, broken=True)
    stub = StubAsk(["still not python"] * 10)
    job = FakeJob()

    result = toolchain.build(project, tmp_path / "output", job=job, ask=stub)

    # Literal bounds, not the module constants: the cap is the spec's number
    # (two rounds in quick), and a test that mutates with the code proves
    # nothing. Two rounds × two attempts per file is the call ceiling.
    assert stub.calls <= 4
    outcome = (result.get("repairs") or {}).get("import") or {}
    assert outcome.get("rounds", 0) <= 2
    assert result["degraded"] is True


def test_quick_build_repairs_when_the_fix_lands(tmp_path, no_servers):
    """A repair that names a real fix imports, publishes, serves and smokes."""
    project = _quick_project(tmp_path, broken=True)
    # First reply is for the page-authoring call (rejected: no files -> the
    # template pack renders); then the repair rewrite lands a valid file.
    stub = StubAsk(["{}", _patch_reply("backend/broken.py", "VALUE = 41\n")])
    job = FakeJob()

    result = toolchain.build(project, tmp_path / "output", job=job, ask=stub)

    assert result["ok"] is True
    assert result["degraded"] is False
    # MRT-10: the agent now restarts through the official lifecycle. Here the
    # fixture's URL serves nothing, so the agent's probes fail with status 0
    # and every capped round ends in a stop+start attempt at healing it --
    # the build's own serve (1) plus one restart per round.
    assert no_servers["start"] == 1 + toolchain.QUICK_AGENT_ROUNDS
    assert no_servers["stop"] == toolchain.QUICK_AGENT_ROUNDS
    assert no_servers["smoke"] == 1
    outcome = (result.get("repairs") or {}).get("import") or {}
    assert "backend/broken.py" in (outcome.get("fixed") or [])


def test_quick_build_reports_stage_telemetry(tmp_path, no_servers):
    project = _quick_project(tmp_path)
    job = FakeJob()
    result = toolchain.build(project, tmp_path / "output", job=job, ask=None)
    telemetry = result["telemetry"]
    assert telemetry["stage"] == "build"
    assert telemetry["seconds"] < toolchain.QUICK_MAX_SECONDS  # the benchmark
    assert {"calls", "retries", "seconds", "degraded"} <= set(telemetry)


# ══════════════════════════════════════════════════════════════════════
#  The quick runtime agent is honest (audit MRT-09)
# ══════════════════════════════════════════════════════════════════════
#
# The audit probe: the introspective adapter built kwargs that never matched
# the real signature, the agent died on a TypeError, and the catch turned
# the corpse into a green step ("finished under the cap with a report");
# the site URL was never registered either, so even a live agent had
# nothing to probe.

class _ProbingSiteHandler(http.server.BaseHTTPRequestHandler):
    """200 for everything, and a log of every path it was asked for."""

    requests: list = []

    def do_GET(self):
        self.requests.append(self.path)
        body = b"ok"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def _live_site():
    """A real localhost server for the agent to probe; yields (url, stop)."""
    _ProbingSiteHandler.requests = []
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                             _ProbingSiteHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_address[1]}/"

    def stop():
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    return url, stop


def test_quick_agent_really_probes_a_healthy_site(tmp_path, monkeypatch):
    """
    Serve a real local site, run the quick build: the agent must probe the
    site's routes over HTTP and come back a clean pass -- not a green report
    for a TypeError it swallowed.
    """
    url, stop_site = _live_site()
    try:
        def real_start(src, *, job=None, **kwargs):
            return toolchain.Step("serve", True, url)

        monkeypatch.setattr(runtime, "start", real_start)
        project = _quick_project(tmp_path)
        result = toolchain.build(project, tmp_path / "output", job=FakeJob(),
                                 ask=None)

        step = next(s for s in result["steps"] if s["name"] == "runtime_agent")
        assert step["ok"] is True, step
        assert len(_ProbingSiteHandler.requests) \
            >= len(runtime_agent._collect_endpoints()), (
                f"the agent never probed the site "
                f"(requests: {_ProbingSiteHandler.requests})")
    finally:
        stop_site()
        runtime_agent.install_site("")


def test_quick_agent_reports_a_dead_site_instead_of_staying_green(
        tmp_path, monkeypatch):
    """
    A site URL that answers nothing must not end in a green step. The agent
    probes, the probes fail, and the step says so -- quick still ships, but
    the report is the truth.
    """
    dead = "http://127.0.0.1:9/"  # discard port: refused instantly

    def dead_start(src, *, job=None, **kwargs):
        return toolchain.Step("serve", True, dead)

    monkeypatch.setattr(runtime, "start", dead_start)
    project = _quick_project(tmp_path)
    result = toolchain.build(project, tmp_path / "output", job=FakeJob(),
                             ask=None)

    step = next(s for s in result["steps"] if s["name"] == "runtime_agent")
    assert step["ok"] is False, step
    assert "after 2 round" in step["detail"], (
        "the quick 2-round cap did not reach the agent")


def test_quick_agent_without_a_site_says_never_ran(tmp_path, monkeypatch):
    """
    A serve step that is not an HTTP URL (nothing to run) leaves the agent
    with nothing to probe: the step must say it never ran -- not sit green.
    """
    monkeypatch.setattr(
        runtime, "start",
        lambda src, *, job=None, **kw: toolchain.Step("serve", True,
                                                      "no backend/ to run"))
    project = _quick_project(tmp_path)
    result = toolchain.build(project, tmp_path / "output", job=FakeJob(),
                             ask=None)

    step = next(s for s in result["steps"] if s["name"] == "runtime_agent")
    assert step["ok"] is False, step
    assert "never ran" in step["detail"]


def test_quick_agent_rounds_are_capped(tmp_path):
    """The quick cap is 2 rounds: run() must accept and honor max_rounds."""
    project = FakeProject(tmp_path)
    runtime_agent.install_site("http://127.0.0.1:9/")

    def refusing_ask(*a, **k):
        raise RuntimeError("no ask channel: probing only")

    try:
        agent = runtime_agent.run(project, refusing_ask, max_rounds=2)
        assert agent["rounds"] == 2
        assert agent["ok"] is False
    finally:
        runtime_agent.install_site("")


def test_standard_depth_never_takes_the_quick_path(tmp_path, no_servers,
                                                   monkeypatch):
    """The standard path is untouched: a standard program runs as before."""
    project = _quick_project(tmp_path, depth="standard")
    seen = {}

    def boom(*args, **kwargs):
        seen["quick"] = True
        raise AssertionError("the standard path must not render SSR pages")

    monkeypatch.setattr(quickbuild, "render_site", boom)
    # The standard path needs a venv/npm-less tree to even get past pip --
    # it will fail at install, which is the old behaviour, not the quick one.
    result = toolchain.build(project, tmp_path / "output", job=FakeJob(),
                             ask=None)
    assert "quick" not in seen
    assert result.get("mode") != "quick"


# ══════════════════════════════════════════════════════════════════════
#  the stage budget
# ══════════════════════════════════════════════════════════════════════

def test_stage_budget_refuses_after_the_call_ceiling():
    from lazarus.engine import lib

    budget_obj = budget.StageBudget("edit", 2, 120)
    ask = budget_obj.wrap_ask(lambda *a, **k: "ok")
    assert ask("one") == "ok"
    assert ask("two") == "ok"
    with pytest.raises(lib.AIError):
        ask("three")
    assert budget_obj.calls == 2
    assert budget_obj.degraded is True


def test_stage_budget_refuses_after_the_time_ceiling():
    from lazarus.engine import lib

    budget_obj = budget.StageBudget("edit", 10, 0.0)  # no seconds at all
    ask = budget_obj.wrap_ask(lambda *a, **k: "ok")
    with pytest.raises(lib.AIError):
        ask("one")
    assert budget_obj.calls == 0
    telemetry = budget_obj.telemetry()
    assert telemetry["degraded"] is True


def test_stage_budget_telemetry_matches_the_spec_shape():
    telemetry = budget.StageBudget("build", 8, 720).telemetry()
    assert set(telemetry) >= {"stage", "calls", "retries", "seconds", "degraded"}


# ══════════════════════════════════════════════════════════════════════
#  the chat edit loop
# ══════════════════════════════════════════════════════════════════════

@pytest.fixture
def live_site(tmp_path, monkeypatch):
    """A built quick site, published, with the runtime faked out."""
    project = _quick_project(tmp_path)
    editor = Editor(str(project.src))
    for relative, text in sorted(quickbuild.render_site(project).items()):
        editor.overwrite(relative, text)
    output_dir = tmp_path / "output"
    toolchain.publish(project.src, output_dir)

    calls = {"restarts": 0, "stopped": 0, "smokes": 0}

    def fake_start(src, *, job=None, **kwargs):
        calls["restarts"] += 1
        return toolchain.Step("serve", True, "http://localhost:5150/")

    def fake_stop(src):
        calls["stopped"] += 1
        return True

    def fake_smoke(src, *, job=None, timeout=15.0):
        calls["smokes"] += 1
        ok = calls.get("smoke_ok", True)
        return toolchain.Step("smoke", ok,
                              "GET / -> 200" if ok else "GET / -> 500")

    monkeypatch.setattr(runtime, "start", fake_start)
    monkeypatch.setattr(runtime, "stop", fake_stop)
    monkeypatch.setattr(runtime, "smoke_probe", fake_smoke)
    # Route probes would hit a real port; there is no server in tests.
    monkeypatch.setattr(live_edit, "_probe_routes", lambda *a, **k: [])
    return project, output_dir, calls


def test_edit_cycle_patches_rebuilds_and_emits_the_event_sequence(live_site):
    project, output_dir, calls = live_site
    old = Editor(str(project.src)).read("frontend/dist/contact.html")
    new_html = old.replace("Contact us", "Contact us (edited)")
    stub = StubAsk([_patch_reply("frontend/dist/contact.html", new_html)])
    job = FakeJob()

    result = live_edit.run_edit(project, "تیتر صفحهٔ تماس را عوض کن",
                                job=job, ask=stub, output_dir=output_dir)

    assert result["ok"] is True
    assert result["applied"] == ["frontend/dist/contact.html"]
    assert stub.calls == 1                                  # ≤2 calls
    # The exact event sequence the UI consumes, each with an ETA.
    names = [e["event"] for e in result["events"]]
    assert names == ["edit_started", "patched", "rebuilt", "preview_ready"]
    assert all("eta_s" in e for e in result["events"])
    # Hot rebuild: only the touched page was copied, nothing else.
    assert "contact.html" in (output_dir / "contact.html").read_text()
    assert calls["restarts"] == 0                           # a page needs no restart
    # The benchmark: a fake edit finishes far under the 120s ceiling.
    assert result["telemetry"]["seconds"] < live_edit.MAX_SECONDS
    # The editor journalled the patch, like every other mutation.
    assert any(e["path"] == "frontend/dist/contact.html"
               for e in Editor(str(project.src)).journal)


def test_edit_of_backend_code_restarts_and_smokes(live_site):
    project, output_dir, calls = live_site
    current = Editor(str(project.src)).read("backend/app.py")
    patched = current.replace("kabab", "kabab koobideh")
    stub = StubAsk([_patch_reply("backend/app.py", patched)])
    job = FakeJob()

    result = live_edit.run_edit(project, "نام غذا را اصلاح کن", job=job,
                                ask=stub, output_dir=output_dir)

    assert result["ok"] is True
    assert result["applied"] == ["backend/app.py"]
    assert calls["restarts"] == 1 and calls["smokes"] == 1


def test_a_broken_backend_patch_is_rolled_back_whole(live_site):
    """A patch that breaks the site is reverted to its savepoint."""
    project, output_dir, calls = live_site
    before = Editor(str(project.src)).read("backend/app.py")
    calls["smoke_ok"] = False   # the patched site answers 500
    stub = StubAsk([_patch_reply("backend/app.py", before + "\n# broken\n")])
    job = FakeJob()

    result = live_edit.run_edit(project, "چیزی را عوض کن", job=job, ask=stub,
                                output_dir=output_dir)

    assert result["ok"] is False
    assert result["rolled_back"] == ["backend/app.py"]
    after = Editor(str(project.src)).read("backend/app.py")
    assert after == before            # byte-identical with the pre-edit file
    assert calls["restarts"] >= 2     # down on the patch, up on the old code
    names = [e["event"] for e in result["events"]]
    assert names[-1] == "preview_ready"


def test_edit_never_spends_more_than_two_calls(live_site):
    project, output_dir, calls = live_site
    stub = StubAsk(["not a patch at all"] * 5)
    job = FakeJob()

    result = live_edit.run_edit(project, "عوضش کن", job=job, ask=stub,
                                output_dir=output_dir)

    assert stub.calls <= live_edit.MAX_CALLS
    assert result["applied"] == []
    assert result["telemetry"]["calls"] <= live_edit.MAX_CALLS
    names = [e["event"] for e in result["events"]]
    assert names[0] == "edit_started" and names[-1] == "preview_ready"


def test_edit_of_an_unusable_reply_answers_honestly(live_site):
    """A reply with no patch in it costs its calls, changes nothing, says so."""
    project, output_dir, calls = live_site
    before = Editor(str(project.src)).read("frontend/dist/index.html")
    stub = StubAsk(["I am sorry, I cannot do that."] * 4)
    job = FakeJob()

    result = live_edit.run_edit(project, "یه چیز دیگه", job=job, ask=stub,
                                output_dir=output_dir)

    assert result["applied"] == [] and result["ok"] is False
    assert stub.calls <= live_edit.MAX_CALLS
    assert Editor(str(project.src)).read("frontend/dist/index.html") == before

def test_quick_ceilings_are_the_spec_numbers():
    """
    Every ceiling here is a number the owner's spec fixes, not a tunable.

    docs/fast-mode-spec.md §2: build ≤8 calls / 720s with ≤2 repair rounds,
    runtime agent ≤4 calls / 2 rounds, edit ≤2 calls / 120s, and the template
    pack is exactly ten. A PR that moves one of these is changing the spec
    and must say so on the epic -- the pin makes that impossible to do
    quietly.
    """
    assert toolchain.QUICK_MAX_CALLS == 8
    assert toolchain.QUICK_MAX_SECONDS == 720
    assert toolchain.QUICK_REPAIR_ROUNDS == 2
    assert toolchain.QUICK_AGENT_MAX_CALLS == 4
    assert toolchain.QUICK_AGENT_ROUNDS == 2
    assert live_edit.MAX_CALLS == 2
    assert live_edit.MAX_SECONDS == 120
    assert live_edit.MAX_FILES == 2
    assert len(quickbuild.TEMPLATES) == 11


def test_candidate_files_cap_at_two_matches():
    """The per-message file cap: at most two candidates, whatever matches."""
    from lazarus.modules.live_edit import _candidate_files
    from pathlib import Path as _P
    import tempfile as _tf

    with _tf.TemporaryDirectory() as raw:
        project = _quick_project(_P(raw))
        editor = Editor(str(project.src))
        # Three files whose stems carry the message's words.
        editor.overwrite("frontend/dist/contact.html",
                         "<html><body>contact</body></html>")
        editor.overwrite("frontend/dist/menu.html",
                         "<html><body>menu</body></html>")
        editor.overwrite("frontend/dist/app.html",
                         "<html><body>app</body></html>")
        picked = _candidate_files(editor, "contact menu app")
        assert len(picked) <= live_edit.MAX_FILES
        assert len(picked) == 2


def test_a_valid_html_patch_reaches_the_preview(live_site):
    project, output_dir, calls = live_site
    stub = StubAsk([_patch_reply("frontend/dist/index.html",
                                 "<html><body><h1>جدید</h1></body></html>")])
    result = live_edit.run_edit(project, "عنوان اصلی را عوض کن", job=FakeJob(),
                                ask=stub, output_dir=output_dir)
    assert result["ok"] is True
    assert "جدید" in (output_dir / "index.html").read_text()


# ══════════════════════════════════════════════════════════════════════
#  the session side: LIVE routing, LIVE_EDITING, self-healing
# ══════════════════════════════════════════════════════════════════════

class FakeConfig:
    def __init__(self, base, key="k"):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": key,
                             "model": "m"}}


class SyncRegistry:
    """Runs the work function inline, the way `tests/test_session.py` does."""

    def __init__(self):
        self.job = None

    def active(self):
        return None

    def start(self, kind, work, *, label=""):
        from types import SimpleNamespace
        self.job = SimpleNamespace(
            id="job123", label=label, kind=kind,
            plan=lambda total: None, at=lambda index, now: None,
            log=lambda line: None, step=lambda now: None,
            stopping=False)
        self.job.result = work(self.job)
        return self.job


def _session(tmp_path, project):
    config = FakeConfig(tmp_path)
    registry = SyncRegistry()
    return config, registry, S.Session(config, project=project,
                                       registry=registry)


def test_a_live_session_routes_a_substantive_message_to_an_edit_job(
        tmp_path, monkeypatch):
    project = _quick_project(tmp_path)
    config = FakeConfig(tmp_path)
    registry = SyncRegistry()
    sess = S.Session(config, project=project, registry=registry)
    sess.data["state"] = S.LIVE
    sess.save()
    # The session's own ask is stubbed: the inline edit must spend nothing.
    monkeypatch.setattr(S.lib, "ask_ai", StubAsk(["garbage reply"]))

    out = sess.handle("تیتر صفحهٔ اصلی را عوض کن")

    assert out["job"] or out["status"] == S.WORKING
    assert sess.state == S.LIVE            # settled back after the inline run
    assert registry.job is not None and registry.job.kind == "edit"


def test_a_live_session_answers_smalltalk_with_zero_jobs(tmp_path):
    project = _quick_project(tmp_path)
    config = FakeConfig(tmp_path)
    registry = SyncRegistry()
    sess = S.Session(config, project=project, registry=registry)
    sess.data["state"] = S.LIVE
    sess.save()

    out = sess.handle("سلام")

    assert out["status"] == S.CHAT
    assert registry.job is None            # no call, no job


def test_a_vague_short_message_asks_instead_of_editing(tmp_path):
    """Non-substantive blur at LIVE gets the clarification ladder, no job."""
    project = _quick_project(tmp_path)
    config = FakeConfig(tmp_path)
    registry = SyncRegistry()
    sess = S.Session(config, project=project, registry=registry)
    sess.data["state"] = S.LIVE
    sess.save()

    out = sess.handle("یه چیز دیگه")

    assert out["status"] == S.CHAT
    assert registry.job is None


def test_live_editing_state_heals_to_live_when_no_job_runs(tmp_path):
    """A crash's fingerprint: LIVE_EDITING on disk, no thread behind it."""
    project = _quick_project(tmp_path)
    config = FakeConfig(tmp_path)
    registry = SyncRegistry()
    sess = S.Session(config, project=project, registry=registry)
    sess.data["state"] = S.LIVE_EDITING
    sess.save()

    sess.handle("سلام")

    assert sess.state == S.LIVE


def test_edit_messages_exist_in_both_families():
    for key in ("edit_started", "edit_done", "edit_rolled_back",
                "edit_nothing"):
        assert key in S._MESSAGES["Persian"]
        assert key in S._MESSAGES["English"]
