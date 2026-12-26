"""
The frontend safety net: a site ships real pages or it does not ship.

The owner's bundle arrived with a `frontend/` folder that was only the API
probe document -- the pages the model was asked for never came, and nothing
stood behind them. The rule-based template pack already renders a complete
site with zero model calls for quick builds; the standard build never fell
back to it.

Pinned here:

* `quickbuild.render_fallback_site` renders a home, one page per blueprint
  screen, and always login + admin -- offline, deterministic, no model
  calls, never a duplicate slug;
* `toolchain.ensure_frontend_pages` fills an empty or API-doc-only dist and
  stands down when a real bundle or real pages are already there;
* `toolchain.has_real_frontend` tells the three dist states apart: missing,
  single orphan document, real.
"""
import json

import pytest

from lazarus.modules import quickbuild, toolchain


class FakeProject:
    """Enough of `core.config`-backed project for quickbuild and diagnose."""

    def __init__(self, base):
        self.src = base / "src"
        self.name = "the shop"
        self.program_path = base / "engine" / "program.json"
        self.blueprint_path = base / "engine" / "blueprint.json"
        self.proposal_path = base / "engine" / "proposal.json"


BLUEPRINT = {
    "project": {"name": "the shop"},
    "design_context": {"project_name": "the shop",
                       "one_liner": "tiny shop",
                       "content_language": "en"},
    "ui": {"screens": [
        {"name": "Home", "route": "/", "purpose": "landing"},
        {"name": "Posts", "route": "/posts", "purpose": "blog archive"},
    ]},
    "api": {"endpoints": [
        {"method": "GET", "path": "/api/posts", "id": "posts.list"},
        {"method": "POST", "path": "/api/login", "id": "auth.login"},
    ]},
}


@pytest.fixture
def project(tmp_path):
    p = FakeProject(tmp_path)
    p.blueprint_path.parent.mkdir(parents=True)
    p.blueprint_path.write_text(json.dumps(BLUEPRINT), "utf-8")
    p.src.mkdir(parents=True)
    return p


# ═══════════════════════════════════════════════════════════════════════
#  the template pack as a fallback emitter
# ═══════════════════════════════════════════════════════════════════════


def test_the_fallback_renders_a_whole_site(project):
    pages = quickbuild.render_fallback_site(project)
    keys = set(pages)

    assert "frontend/dist/index.html" in keys
    assert "frontend/dist/posts.html" in keys
    assert "frontend/dist/login.html" in keys, \
        "login is part of the floor, not something the blueprint must ask for"
    assert "frontend/dist/admin.html" in keys, \
        "admin is part of the floor, not something the blueprint must ask for"

    for name, html in pages.items():
        assert html.startswith("<!DOCTYPE html>"), name
        assert "<header" in html and "<footer>" in html, name
        assert "built with Lazarus" not in html, name
        assert 'id="api"' not in html, name

    assert "<form" in pages["frontend/dist/login.html"]
    assert "data-dashboard" in pages["frontend/dist/admin.html"]


def test_the_fallback_never_duplicates_existing_slugs(project):
    blueprint = dict(BLUEPRINT)
    blueprint["ui"] = {"screens": [
        {"name": "Home", "route": "/", "purpose": "landing"},
        {"name": "Sign in", "route": "/login", "purpose": "sign in"},
    ]}
    project.blueprint_path.write_text(json.dumps(blueprint), "utf-8")

    pages = quickbuild.render_fallback_site(project)
    logins = [key for key in pages if key.endswith("login.html")]
    assert logins == ["frontend/dist/login.html"]


def test_the_fallback_works_without_a_blueprint(project):
    """A project with no blueprint at all still gets its floor pages."""
    project.blueprint_path.unlink()
    pages = quickbuild.render_fallback_site(project)
    assert "frontend/dist/index.html" in pages
    assert "frontend/dist/login.html" in pages
    assert "frontend/dist/admin.html" in pages


# ═══════════════════════════════════════════════════════════════════════
#  the build-step wrapper
# ═══════════════════════════════════════════════════════════════════════


def test_ensure_fills_an_empty_dist(project):
    step = toolchain.ensure_frontend_pages(project)

    assert step.ok
    assert (project.src / "frontend" / "dist" / "index.html").is_file()
    assert (project.src / "frontend" / "dist" / "login.html").is_file()
    assert (project.src / "frontend" / "dist" / "admin.html").is_file()


def test_ensure_stands_down_when_a_real_bundle_is_there(project):
    dist = project.src / "frontend" / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(
        "<!DOCTYPE html><html><body>spa</body></html>", "utf-8")
    (dist / "assets" / "app.js").write_text("console.log(1)", "utf-8")

    step = toolchain.ensure_frontend_pages(project)

    assert step.ok
    assert "already" in (step.detail or "")
    assert (dist / "index.html").read_text("utf-8") \
        == "<!DOCTYPE html><html><body>spa</body></html>", \
        "a built bundle must never be overwritten by the fallback"


def test_ensure_replaces_an_api_doc_only_dist(project):
    dist = project.src / "frontend" / "dist"
    dist.mkdir(parents=True)
    (dist / "index.html").write_text(
        "<!DOCTYPE html><html><body>api probe only</body></html>", "utf-8")

    step = toolchain.ensure_frontend_pages(project)

    assert step.ok
    home = (dist / "index.html").read_text("utf-8")
    assert "api probe only" not in home
    assert "<footer>" in home
    assert (dist / "login.html").is_file()
    assert (dist / "admin.html").is_file()


def test_has_real_frontend_distinguishes_the_states(project):
    dist = project.src / "frontend" / "dist"

    ok, _ = toolchain.has_real_frontend(project.src)
    assert ok is False, "no dist at all"

    dist.mkdir(parents=True)
    (dist / "index.html").write_text("<!DOCTYPE html>", "utf-8")
    ok, why = toolchain.has_real_frontend(project.src)
    assert ok is False, "one orphan document is not a frontend"
    assert "only page" in why or "single" in why

    (dist / "post.html").write_text("<!DOCTYPE html>", "utf-8")
    ok, _ = toolchain.has_real_frontend(project.src)
    assert ok is True, "index + a second page is a real site"

    (dist / "post.html").unlink()
    (dist / "assets").mkdir()
    (dist / "assets" / "app.js").write_text("x", "utf-8")
    ok, _ = toolchain.has_real_frontend(project.src)
    assert ok is True, "a built bundle is a real site"
