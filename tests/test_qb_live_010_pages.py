"""
QB-LIVE-010: the quick build's pages must render the site's real data.

The first released template pack rendered placeholders: a "list" page showed
six cards numbered `#1`..`#6` whose text was the screen's own purpose line,
a "detail" page showed a status sentence, and the only live element was a
probe that dumped one endpoint's raw JSON into a <pre>. A quick build of
"یه وبلاگ شخصی میخوام" therefore shipped pages that looked like an API
console -- which is exactly what the owner complained about ("not several
APIs that do nothing").

The new contract: when the blueprint exposes a readable GET collection, the
pages bind to it client-side (no model calls -- the lever that makes quick
builds instant still holds) and render the actual items: real titles, real
text, cards that link to the detail page with the item's id, a detail page
that reads ?id= and renders that item, and a home preview. Pages without a
readable endpoint keep their static bodies -- nothing pretends.
"""
from __future__ import annotations

import json
import textwrap
from pathlib import Path

import pytest

from lazarus.modules import quickbuild


class FakeProject:
    """The same stand-in `tests/test_fastmode_fc.py` uses, plus engine."""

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
        {"id": "dish", "name": "Dish detail", "route": "/dish",
         "purpose": "one dish"},
        {"id": "form", "name": "Post form", "route": "/dish/new",
         "purpose": "posts and dishes creation", "template": "form",
         "entity": "Dish", "actions": ["create"]},
        {"id": "admin", "name": "Admin dashboard", "route": "/admin",
         "purpose": "manage dishes", "template": "dashboard",
         "entity": "Dish", "actions": ["list", "delete"]},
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


def _project(tmp_path: Path, *, blueprint=None) -> FakeProject:
    project = FakeProject(tmp_path)
    _write(project.src, "backend/__init__.py", "")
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
        "source": {"project_name": "رستوران نمونه", "depth": "quick"},
        "instructions": [], "todo": [],
    }))
    _write(project.blueprint_path, "", json.dumps(blueprint or BLUEPRINT))
    _write(project.proposal_path, "", json.dumps(PROPOSAL))
    return project


def _page_for(project, slug):
    ctx = quickbuild._context(project)
    plan = quickbuild.page_plan(project)
    entry = next(e for e in plan if e["slug"] == slug)
    return quickbuild._page(ctx, plan, entry)


def test_list_page_binds_to_its_collection_and_drops_placeholders(tmp_path):
    pages = quickbuild.render_site(_project(tmp_path))
    menu = pages["frontend/dist/menu.html"]
    assert 'data-live-endpoint="/api/menu"' in menu, (
        "the list page must bind to the blueprint's GET collection")
    assert 'data-live-detail="dish"' in menu, (
        "cards must link to the detail page")
    # The placeholder cards rendered <h3>#1</h3> .. <h3>#6</h3>; the live
    # page renders nothing server-side, so those texts must be gone.
    assert ">#1<" not in menu and ">#6<" not in menu, (
        "the placeholder #1..#6 cards are exactly what the owner refused")


def test_detail_page_reads_the_requested_item(tmp_path):
    pages = quickbuild.render_site(_project(tmp_path))
    dish = pages["frontend/dist/dish.html"]
    assert 'id="live-item"' in dish and 'data-endpoint="/api/menu"' in dish, (
        "the detail page must know which collection feeds it")
    assert "URLSearchParams" in dish, (
        "the detail page must read the item id from ?id=")
    assert "data-live-title" in dish and "data-live-body" in dish, (
        "the item's title and body must be rendered live, not a status line")


def test_home_page_previews_the_collection(tmp_path):
    pages = quickbuild.render_site(_project(tmp_path))
    index = pages["frontend/dist/index.html"]
    assert 'data-live-endpoint="/api/menu"' in index, (
        "the home page must preview the real collection")
    assert 'data-live-limit="3"' in index


def test_the_collection_endpoint_is_chosen_by_word_match(tmp_path):
    blueprint = json.loads(json.dumps(BLUEPRINT))
    blueprint["api"]["endpoints"].insert(0, {
        "id": "menu_other", "method": "GET", "path": "/api/other-things"})
    pages = quickbuild.render_site(_project(tmp_path, blueprint=blueprint))
    menu = pages["frontend/dist/menu.html"]
    assert 'data-live-endpoint="/api/menu"' in menu, (
        "the screen's own word (menu) must beat an earlier generic endpoint")
    # (The API reference table may still list the other endpoint -- that is
    # its job. Only the live binding must be the matching one.)


def test_pages_without_a_readable_endpoint_stay_static(tmp_path):
    blueprint = json.loads(json.dumps(BLUEPRINT))
    blueprint["api"]["endpoints"] = [
        {"id": "order_create", "method": "POST", "path": "/api/orders"}]
    pages = quickbuild.render_site(_project(tmp_path, blueprint=blueprint))
    menu = pages["frontend/dist/menu.html"]
    assert "<section data-live-endpoint" not in menu, (
        "no section may bind when the blueprint has no readable GET")
    assert ">#1<" not in menu, (
        "no fake numbered placeholder cards: an empty state instead")
    assert 'class="status"' in menu


def test_every_page_ships_one_live_script_and_stays_escaped(tmp_path):
    pages = quickbuild.render_site(_project(tmp_path))
    for relative, html in sorted(pages.items()):
        assert html.startswith("<!DOCTYPE html>"), relative
        assert html.count("<script>") == 1, relative
        assert "<script>alert" not in html, relative
        # the live script must build DOM with textContent, never innerHTML
        assert "innerHTML" not in html, relative


def test_no_debug_surfaces_on_user_pages(tmp_path):
    pages = quickbuild.render_site(_project(tmp_path))
    for relative, html in sorted(pages.items()):
        assert 'id="api"' not in html, relative
        assert "built with Lazarus" not in html, relative
        assert "nothing to show yet" not in html, relative
        assert 'onsubmit="return false"' not in html, relative


def test_the_form_template_posts_to_the_collection_endpoint(tmp_path):
    pages = quickbuild.render_site(_project(tmp_path))
    assert "frontend/dist/dish-2.html" in pages, sorted(pages)
    form = pages["frontend/dist/dish-2.html"]
    assert "<form" in form and 'data-collection="/api/orders"' in form
    assert '<button type="submit"' in form
    assert "data-item=\"/api/orders/{id}\"" in form
    assert "<h1>فرم پست</h1>" in form, "RTL title comes from the site language"


def test_the_dashboard_template_lists_and_deletes_items(tmp_path):
    pages = quickbuild.render_site(_project(tmp_path))
    admin = pages["frontend/dist/admin.html"]
    assert "data-dashboard" in admin
    assert 'data-collection="/api/menu"' in admin
    assert "data-item=\"/api/menu/{id}\"" in admin
    assert 'data-edit="dish-2.html"' in admin
    assert "built with Lazarus" not in admin
