"""
Model-authored pages for quick builds: one bounded call writes the site.

A quick site built only from fixed templates looks the same for every prompt.
This module lets the quick build ask the model for a real, self-contained
page set -- a per-prompt theme plus HTML/CSS/JS that talks to the site's own
API -- in ONE call, on the build stage's budget. The template pack stays the
fallback: any parse failure, validation failure, timeout or budget refusal
returns `({}, meta)` and the caller renders the rule-based pages unchanged.

Contract:
    generate_site(project, ask) -> (files, meta)
    files: {"frontend/dist/index.html": "<!DOCTYPE html>...", ...}

The output is validated before it is trusted: a home page must exist, every
HTML file must be a whole document, only .html/.css/.js paths under
`frontend/dist/`, no path traversal, bounded size. A validated result is
still audited by `modules.diagnose` after the build.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from . import projects
from .quickbuild import DIST_DIR, _context, page_plan

MAX_FILES = 8
MAX_FILE_BYTES = 160_000
MAX_TOTAL_BYTES = 640_000
_ALLOWED = (".html", ".css", ".js")

_SYSTEM = (
    "You are a senior product designer and frontend engineer. You write a "
    "complete, good-looking, self-contained website for the brief you are "
    "given. Reply with JSON only."
)

_PROMPT = """Design and write the complete website for this project.

## Project brief
{brief}

## Pages to build (one HTML file per page)
{pages}

## Backend API already built for this site (same origin, JSON)
{api}

## Data fields
{fields}

## Rules
- Reply ONLY with a JSON object of this shape:
  {{"theme": {{"background": "#..", "surface": "#..", "ink": "#..", "accent": "#..", "font": "system-ui"}},
    "files": {{"index.html": "<!DOCTYPE html>...", "assets/site.css": "...", "assets/app.js": "..."}}}}
- "files" MUST contain index.html and one HTML file per page listed above
  (use the file names given: index.html, posts.html, posts-2.html, ...).
- Each file is complete (HTML files start with <!DOCTYPE html> and end with </html>).
- No external URLs: no CDN scripts/CSS, no web fonts, no external images.
  Use system fonts, inline SVG, CSS gradients and shapes for visuals.
- One shared stylesheet assets/site.css and one shared script assets/app.js are
  allowed and recommended; reference them with relative paths.
- JavaScript must be plain vanilla JS in a separate file (no inline handlers).
- Use the API endpoints above for real data: list pages fetch the GET
  collection endpoint and render cards; detail pages read ?id= from the query
  string and fetch the collection; create/edit forms POST/PUT JSON to the API;
  admin/dashboard pages list items and offer edit and delete.
- Every page gets the same header navigation linking all pages.
- Follow the brief's language and direction: if the brief is Persian, write
  all visible text in Persian and set dir="rtl" lang="fa" on <html>.
- Write real content from the brief. Never write debug text, endpoint tables,
  "API", "loading ..." placeholders, or "built with ..." footers.
- Make the design match the brief's mood and niche (colors, spacing,
  typography, layout) -- not a generic dark template.
- Reply with the JSON object and nothing else.
"""


def _describe(project) -> dict:
    proposal = projects.read_json(getattr(project, "proposal_path", ""),
                                  default={}) or {}
    blueprint = projects.read_json(getattr(project, "blueprint_path", ""),
                                   default={}) or {}
    brief = proposal.get("project_brief") or {}
    ctx = _context(project)
    return {"brief": brief, "blueprint": blueprint, "ctx": ctx}


def _pages_block(project) -> tuple[str, list[str]]:
    plan = page_plan(project)
    lines, names = [], []
    for entry in plan:
        file_name = f"{entry['slug']}.html"
        screen = entry.get("screen") or {}
        names.append(file_name)
        route = str(screen.get("route") or "/")
        lines.append(f"- {file_name}: route {route}; template {entry['template']}; "
                     f"purpose: {screen.get('purpose') or entry['title']}")
    return "\n".join(lines), names


def _api_block(ctx: dict) -> str:
    endpoints = ctx.get("endpoints") or []
    if not endpoints:
        return "(no HTTP endpoints; the pages are static)"
    return "\n".join(f"- {e['method']} {e['path']}" for e in endpoints[:16])


def _fields_block(ctx: dict) -> str:
    lines = []
    for table in (ctx.get("tables") or [])[:6]:
        cols = [str(c.get("name")) for c in (table.get("columns") or [])
                if isinstance(c, dict) and c.get("name")]
        if cols:
            lines.append(f"- {table.get('maps_to_class') or table.get('name')}: "
                         + ", ".join(cols))
    return "\n".join(lines) or "(none)"


def _safe_path(raw: str) -> str | None:
    text = str(raw or "").strip().replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    if not text or text.startswith("/") or ".." in text.split("/"):
        return None
    if not text.lower().endswith(_ALLOWED):
        return None
    if not re.fullmatch(r"[A-Za-z0-9_./-]+", text):
        return None
    return f"{DIST_DIR}/{text}"


def validate(reply) -> tuple[dict[str, str], dict]:
    """Turn a parsed reply into the page map, or ({}, reason)."""
    if isinstance(reply, str):
        from ..engine.lib import extract_json
        reply = extract_json(reply, want="object")
    if not isinstance(reply, dict):
        return {}, {"reason": "reply was not a JSON object"}
    files = reply.get("files")
    if not isinstance(files, dict) or not files:
        return {}, {"reason": "no files in reply"}
    out: dict[str, str] = {}
    total = 0
    for raw_name, content in files.items():
        if not isinstance(content, str) or not content.strip():
            return {}, {"reason": f"empty or non-string file {raw_name!r}"}
        safe = _safe_path(raw_name)
        if safe is None:
            return {}, {"reason": f"refused path {raw_name!r}"}
        if len(content.encode("utf-8")) > MAX_FILE_BYTES:
            return {}, {"reason": f"{raw_name} is too large"}
        if safe.endswith(".html"):
            low = content.lower()
            if "<html" not in low or "</html>" not in low:
                return {}, {"reason": f"{raw_name} is not a complete HTML document"}
            if "<script>" in low and "src=" not in low:
                return {}, {"reason": f"{raw_name} carries inline script"}
        total += len(content.encode("utf-8"))
        if total > MAX_TOTAL_BYTES:
            return {}, {"reason": "reply is too large"}
        out[safe] = content
    if f"{DIST_DIR}/index.html" not in out:
        return {}, {"reason": "reply has no index.html"}
    if len(out) > MAX_FILES + 2:
        return {}, {"reason": "too many files in reply"}
    theme = reply.get("theme") if isinstance(reply.get("theme"), dict) else {}
    return out, {"theme": theme}


def generate_site(project, ask, *, max_tokens: int = 12000) -> tuple[dict[str, str], dict]:
    """
    Ask the model for the whole site. `ask` is the budget-wrapped callable.

    Never raises: every failure comes back as ({}, {"reason": ...}) so the
    caller falls back to the template pack without losing the build.
    """
    try:
        info = _describe(project)
        ctx = info["ctx"]
        brief = info["brief"] or {}
        brief_view = {}
        for key in ("project_name", "one_liner", "summary", "description",
                    "core_features", "content_language", "audience"):
            value = brief.get(key)
            if value:
                brief_view[key] = value
        if not brief_view:
            brief_view = {"one_liner": ctx.get("tagline") or ctx.get("site_name")}
        pages_text, names = _pages_block(project)
        prompt = _PROMPT.format(
            brief=json.dumps(brief_view, ensure_ascii=False, indent=2),
            pages=pages_text,
            api=_api_block(ctx),
            fields=_fields_block(ctx),
        )
        reply = ask(prompt, system=_SYSTEM, max_tokens=max_tokens)
        files, meta = validate(reply)
        if files:
            missing = [n for n in names if f"{DIST_DIR}/{n}" not in files]
            meta["missing_pages"] = missing
        return files, meta
    except Exception as exc:  # noqa: BLE001 -- authoring degrades, never fails the build
        return {}, {"reason": str(exc) or type(exc).__name__}
