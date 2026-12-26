"""
Tests for the agent-upgrade changes: model-authored pages, content
diagnosis, and the one-shot quick flow.
"""
from __future__ import annotations

import json
from pathlib import Path

from lazarus.modules import author, diagnose, quickbuild, session as S


class FakeProject:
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
        self.name = "Demo"


class FakeConfig:
    def __init__(self, base, key=""):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": key, "model": "m"}}


# ── author: validation and safe fallback ────────────────────────────────

GOOD = {
    "theme": {"accent": "#5b9dff"},
    "files": {
        "index.html": "<!DOCTYPE html><html><body><h1>Hi</h1></body></html>",
        "assets/site.css": "body{margin:0}",
        "assets/app.js": "console.log(1)",
    },
}


def test_validate_accepts_a_complete_bundle():
    files, meta = author.validate(GOOD)
    assert "frontend/dist/index.html" in files
    assert "frontend/dist/assets/site.css" in files
    assert meta["theme"]["accent"] == "#5b9dff"


def test_validate_rejects_missing_index_and_bad_paths():
    assert author.validate({"files": {"posts.html": "<html></html>"}})[0] == {}
    bad = {"files": {"../evil.html": "<html></html>",
                     "index.html": "<html></html>"}}
    assert author.validate(bad)[0] == {}


def test_validate_rejects_incomplete_html_and_inline_script():
    half = {"files": {"index.html": "<div>hi</div>"}}
    assert author.validate(half)[0] == {}
    inline = {"files": {"index.html":
                        "<!DOCTYPE html><html><body><script>alert(1)</script></body></html>"}}
    assert author.validate(inline)[0] == {}


def test_generate_site_never_raises(tmp_path):
    project = FakeProject(tmp_path)
    project.blueprint_path.write_text(json.dumps({"ui": {"screens": []}}), "utf-8")
    project.proposal_path.write_text(json.dumps({"project_brief": {}}), "utf-8")
    project.program_path.write_text("{}", "utf-8")

    def boom(*a, **k):
        raise RuntimeError("provider down")

    files, meta = author.generate_site(project, boom)
    assert files == {}
    assert "provider down" in meta["reason"]


# ── diagnose: content checks ────────────────────────────────────────────

def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_diagnose_flags_debug_markers_and_missing_links(tmp_path):
    project = FakeProject(tmp_path)
    project.blueprint_path.write_text("{}", "utf-8")
    project.proposal_path.write_text("{}", "utf-8")
    project.program_path.write_text("{}", "utf-8")
    dist = project.src / "frontend" / "dist"
    _write(dist / "index.html",
           '<!DOCTYPE html><html><body><section id="api"></section>'
           '<a href="missing.html">x</a></body></html>')
    _write(project.src / "backend" / "__init__.py", "")

    report = diagnose.diagnose(project, backend=False)

    assert report["ok"] is False
    assert report["content"]["ok"] is False
    checks = {f.get("check") for f in
              json.loads(project.program_path.read_text("utf-8"))["todo"]}
    assert "frontend-content" in checks


def test_diagnose_passes_a_clean_template_site(tmp_path):
    project = FakeProject(tmp_path)
    blueprint = {
        "data_model": {"tables": []},
        "api": {"endpoints": [
            {"id": "list", "method": "GET", "path": "/api/posts"},
            {"id": "create", "method": "POST", "path": "/api/posts"},
            {"id": "item", "method": "PUT", "path": "/api/posts/{id}"},
        ]},
        "ui": {"screens": [
            {"id": "home", "name": "Home", "route": "/", "purpose": "landing",
             "template": "home"},
            {"id": "list", "name": "Posts", "route": "/posts",
             "purpose": "posts", "template": "list", "entity": "Post"},
            {"id": "form", "name": "Post form", "route": "/posts/new",
             "purpose": "new post", "template": "form", "entity": "Post"},
        ]},
    }
    project.blueprint_path.write_text(json.dumps(blueprint), "utf-8")
    project.proposal_path.write_text(json.dumps(
        {"project_brief": {"project_name": "Demo", "content_language": "Persian"}}),
        "utf-8")
    project.program_path.write_text("{}", "utf-8")
    dist = project.src / "frontend" / "dist"
    for relative, html in quickbuild.render_site(project).items():
        _write(project.src / relative, html)

    report = diagnose.diagnose(project, backend=False)

    assert report["ok"] is True, report
    assert report["content"]["ok"] is True


# ── session: the one-shot quick flow gate ───────────────────────────────

def test_one_shot_flag_routes_a_fresh_brief_straight_to_the_builder(tmp_path, monkeypatch):
    config = FakeConfig(tmp_path, key="k")
    config.data.update({"build_depth": "quick", "quick_one_shot": True})
    session = S.Session(config)
    called = {}

    def fake_one_shot(self, opening):
        called["opening"] = opening
        return {"response": "one-shot", "status": "working", "state": "idle",
                "files": [], "job": "j1"}

    monkeypatch.setattr(S.Session, "_run_one_shot", fake_one_shot)
    out = session.handle("یه وب سایت وبلاگ ساده و سریع میخوام")

    assert called, "the one-shot builder must run for a quick fresh brief"
    assert out["job"] == "j1"


def test_without_the_flag_the_review_gate_stays(tmp_path, monkeypatch):
    config = FakeConfig(tmp_path, key="k")
    config.data.update({"build_depth": "quick"})
    session = S.Session(config)
    monkeypatch.setattr(S.Session, "_run_one_shot",
                        lambda self, opening: pytest_fail())
    monkeypatch.setattr(S.proposal_engine, "quick",
                        lambda *a, **k: {"project_brief": {"project_name": "Demo"},
                                         "quick_stopped": False})

    out = session.handle("یه وب سایت وبلاگ ساده و سریع میخوام")
    # The proposal job was launched through the normal gate path; the gate
    # state is written by the job, so the reply is a working payload.
    assert out["status"] == "working"


def pytest_fail():
    raise AssertionError("one-shot must not run without the explicit flag")
