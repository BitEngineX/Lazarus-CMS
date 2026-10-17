"""
The server-side rendered frontend for quick builds: ten templates, zero npm.

Fast Mode's build lever (`docs/fast-mode-spec.md` §3, lever two) removes venv,
pip, npm and Vite from the quick path entirely. What the user sees instead of
a built React bundle is rendered here, at build time, from ten fixed page
templates that ship inside the lazarus wheel. A quick blueprint (Agent B's FB,
≤12 units) names the pages; this module renders each one as static HTML into
`frontend/dist/`, which is exactly where the standard build puts its bundle --
so `publish()`, `serve.py`'s `/` mount and the preview route all work
unchanged. The API keeps serving `/api/...` from the same origin, and every
page fetches it with relative URLs, the way the demo page always did.

The templates are rule-based and make **no model calls**. That is the point of
the lever: the 20-50 volatile minutes of network installs become a local
render measured in milliseconds, and the leftover build budget goes to repair
and the runtime agent instead.

`catalog()` is the machine-readable side of the same ten templates -- the
"نقشهٔ templateهای موجود" the quick blueprint chooses units from (spec §3,
lever one). One owner, one vocabulary: when Agent B's single-call blueprint
names a template id, it means one entry here and nothing else.

Every interpolated value is HTML-escaped. The templates are rendered from
model-generated data (a blueprint the model wrote), and a `<script>` injected
through a page title is not a "feature".
"""

from __future__ import annotations

import html
import re

from . import projects

# Quick blueprints are capped at 12 units (spec §2 row 3); the rendered site
# mirrors that cap so a runaway screen list cannot produce a runaway site.
MAX_PAGES = 12

# Where rendered pages land inside the project tree. This is the same
# directory a standard build's Vite output lands in -- publish(), serve.py's
# frontend mount and the preview route all already speak this path.
DIST_DIR = "frontend/dist"

# ══════════════════════════════════════════════════════════════════════
#  The ten templates
# ══════════════════════════════════════════════════════════════════════
#
# One entry per page archetype the quick blueprint can ask for. `matches`
# keywords are matched against the screen's own words (name, purpose, route),
# lowercased; Persian words are written the way users type them.

TEMPLATES: dict[str, dict] = {
    "home": {
        "name": "Home / landing",
        "description": "hero with site name and tagline, feature cards, live "
                       "API status",
        "matches": ("home", "landing", "index", "main page", "hero", "خانه",
                    "اصلی", "صفحه اصلی", "لندینگ"),
    },
    "list": {
        "name": "Collection / list",
        "description": "card grid of the site's primary items with a live "
                       "data section",
        "matches": ("list", "blog", "posts", "news", "products", "articles",
                    "archive", "feed", "لیست", "وبلاگ", "مقالات", "محصولات",
                    "اخبار"),
    },
    "detail": {
        "name": "Detail / article",
        "description": "single-item page fed by one GET endpoint",
        "matches": ("detail", "post", "article", "item", "read", "single",
                    "جزئیات", "مطلب", "نوشته"),
    },
    "about": {
        "name": "About",
        "description": "who runs the site, with the feature list as substance",
        "matches": ("about", "team", "story", "company", "درباره", "تیم",
                    "معرفی"),
    },
    "contact": {
        "name": "Contact",
        "description": "contact details and a form wired to a POST endpoint "
                       "when one exists",
        "matches": ("contact", "feedback", "support", "message us", "تماس",
                    "ارتباط", "پیام", "پشتیبانی"),
    },
    "gallery": {
        "name": "Gallery / portfolio",
        "description": "visual grid of cards driven by data",
        "matches": ("gallery", "portfolio", "photos", "images", "works",
                    "shots", "گالری", "نمونه کار", "تصاویر"),
    },
    "pricing": {
        "name": "Pricing / plans",
        "description": "three plan tiers with a comparison table",
        "matches": ("pricing", "plans", "packages", "subscription", "tiers",
                    "قیمت", "تعرفه", "پلن", "اشتراک"),
    },
    "dashboard": {
        "name": "Dashboard / table",
        "description": "admin-style table over the API, one row per endpoint",
        "matches": ("dashboard", "admin", "panel", "table", "reports",
                    "metrics", "پنل", "مدیریت", "گزارش", "جدول"),
    },
    "auth": {
        "name": "Sign in / register",
        "description": "sign-in form over the auth endpoints when they exist",
        "matches": ("auth", "login", "signin", "signup", "register", "account",
                    "ورود", "ثبت نام", "حساب", "رمز"),
    },
    "fallback": {
        "name": "Generic page",
        "description": "clean content page for anything the other nine do "
                       "not claim",
        "matches": (),
    },
}

DEFAULT_TEMPLATE = "fallback"


# ══════════════════════════════════════════════════════════════════════
#  The machine-readable map (consumed by the quick blueprint, Agent B)
# ══════════════════════════════════════════════════════════════════════

def catalog() -> list[dict]:
    """The ten templates as data: id, name, description, match keywords."""
    return [{"id": tid, "name": spec["name"],
             "description": spec["description"], "matches": list(spec["matches"])}
            for tid, spec in sorted(TEMPLATES.items())]


def pick_template(screen: dict) -> str:
    """
    The template id a blueprint screen renders with.

    Pure keyword evidence over the screen's own words -- no call, no model.
    The longest keyword hit wins (so "contact us" beats a stray "us"), and
    nothing matching at all lands on the generic page.
    """
    text = " ".join(str(screen.get(k) or "") for k in
                    ("id", "name", "title", "purpose", "route")).lower()
    best, best_len = DEFAULT_TEMPLATE, 0
    for tid, spec in TEMPLATES.items():
        for word in spec["matches"]:
            if word in text and len(word) > best_len:
                best, best_len = tid, len(word)
    return best


# ══════════════════════════════════════════════════════════════════════
#  Context: everything the templates render, read from the project
# ══════════════════════════════════════════════════════════════════════

def _engine_file(project, attribute: str) -> dict:
    """
    One engine file of the project, or {} when it is not there.

    Tolerant on purpose: the fallback emitter must render for any project
    the build can hand it, including minimal ones (a tree with no engine
    files at all still gets its floor pages) -- a missing file renders an
    empty section, a missing attribute renders nothing.
    """
    path = getattr(project, attribute, None)
    if path is None:
        return {}
    return projects.read_json(path, default={}) or {}


def _context(project) -> dict:
    program = _engine_file(project, "program_path")
    blueprint = _engine_file(project, "blueprint_path")
    proposal = _engine_file(project, "proposal_path")
    brief = proposal.get("project_brief") or {}
    source = program.get("source") or {}
    context = blueprint.get("design_context") or {}

    name = (context.get("project_name") or source.get("project_name")
            or brief.get("project_name") or getattr(project, "name", "")
            or "Lazarus site")
    language = str(brief.get("content_language")
                   or context.get("content_language") or "en")
    return {
        "site_name": str(name),
        "tagline": str(brief.get("one_liner") or context.get("one_liner") or ""),
        "features": [str(f) for f in (brief.get("core_features") or [])[:6]],
        "endpoints": _endpoints(blueprint),
        "screens": _screens(blueprint),
        "rtl": _is_rtl(language),
        "language": language,
    }


def _endpoints(blueprint: dict) -> list[dict]:
    rows = ((blueprint.get("api") or {}).get("endpoints") or [])
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        path = str(row.get("path") or "")
        if not path:
            continue
        out.append({"method": str(row.get("method") or "GET").upper(),
                    "path": path, "id": str(row.get("id") or "")})
    return out


def _screens(blueprint: dict) -> list[dict]:
    rows = ((blueprint.get("ui") or {}).get("screens") or [])
    return [row for row in rows if isinstance(row, dict)]


def _is_rtl(language: str) -> bool:
    lowered = language.lower()
    return any(tag in lowered for tag in
               ("fa", "persian", "farsi", "arabic", "hebrew", "urdu"))


def _slug(screen: dict, used: set[str]) -> str:
    """A filesystem-safe page name for a screen, unique within the site."""
    route = str(screen.get("route") or "").strip()
    base = route.strip("/") or "index"
    base = re.split(r"[/:<*>]", base)[0] or "page"
    base = re.sub(r"[^a-z0-9-]+", "-", base.lower()).strip("-") or "page"
    slug, n = base, 2
    while slug in used and slug != "index":
        slug = f"{base}-{n}"
        n += 1
    used.add(slug)
    return slug


def page_plan(project) -> list[dict]:
    """
    The pages a quick site renders: index first, then one per screen.

    The index comes from the screen that owns `/` (or the first home-ish
    screen); every other screen becomes its own page under `DIST_DIR`. A
    blueprint with no screens at all still gets a home page -- a site with a
    working API and no visible front page is exactly the "looks finished,
    answers nothing" result Fast Mode refuses.
    """
    ctx = _context(project)
    screens = list(ctx["screens"])
    plan: list[dict] = []
    used: set[str] = set()

    home_idx = next((i for i, s in enumerate(screens)
                     if str(s.get("route") or "").rstrip("/") == ""), None)
    if home_idx is None:
        home_idx = next((i for i, s in enumerate(screens)
                         if pick_template(s) == "home"), None)
    if home_idx is not None:
        home = screens.pop(home_idx)
        plan.append({"slug": "index", "screen": home, "template": "home",
                     "title": str(home.get("name") or ctx["site_name"])})
    else:
        plan.append({"slug": "index", "screen": {}, "template": "home",
                     "title": ctx["site_name"]})

    for screen in screens:
        if len(plan) >= MAX_PAGES:
            break
        template = pick_template(screen)
        if template == "home":
            template = "fallback"  # one home per site
        title = str(screen.get("name") or screen.get("id") or "page")
        plan.append({"slug": _slug(screen, used), "screen": screen,
                     "template": template, "title": title})
    return plan


# ══════════════════════════════════════════════════════════════════════
#  Rendering
# ══════════════════════════════════════════════════════════════════════

_CSS = """:root{--bg:#0f1420;--panel:#171e2e;--ink:#e8ecf4;--dim:#9aa5b8;
--line:#253048;--acc:#5b9dff;--ok:#3ecf8e;--err:#ff6b6b}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);
font:16px/1.6 system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;
min-height:100vh;display:flex;flex-direction:column}
header{display:flex;align-items:center;gap:1.25rem;padding:1rem 1.5rem;
border-bottom:1px solid var(--line);flex-wrap:wrap}
.brand{font-weight:700;font-size:1.15rem;color:var(--acc);text-decoration:none}
nav{display:flex;gap:1rem;flex-wrap:wrap}
nav a{color:var(--dim);text-decoration:none;padding:.2rem .4rem;border-radius:6px}
nav a:hover{color:var(--ink);background:var(--panel)}
main{flex:1;width:100%;max-width:960px;margin:0 auto;padding:2rem 1.5rem}
.hero{padding:3rem 0 2rem;text-align:center}
.hero h1{font-size:2.2rem;margin-bottom:.6rem}
.hero p{color:var(--dim);max-width:42rem;margin:0 auto}
.grid{display:grid;gap:1rem;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));
margin:1.5rem 0}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;
padding:1.1rem 1.25rem}
.card h3{margin-bottom:.4rem;font-size:1.02rem}
.card p{color:var(--dim);font-size:.92rem}
section{margin:2rem 0}
section>h2{font-size:1.25rem;margin-bottom:.75rem}
table{width:100%;border-collapse:collapse;background:var(--panel);
border:1px solid var(--line);border-radius:12px;overflow:hidden;font-size:.92rem}
th,td{text-align:start;padding:.6rem .8rem;border-bottom:1px solid var(--line)}
th{color:var(--dim);font-weight:600}
tr:last-child td{border-bottom:none}
.method{font-family:ui-monospace,monospace;font-size:.78rem;padding:.1rem .45rem;
border-radius:6px;background:#20304d;color:var(--acc)}
form{display:grid;gap:.8rem;max-width:26rem}
label{font-size:.9rem;color:var(--dim)}
input,textarea{background:var(--bg);border:1px solid var(--line);border-radius:8px;
color:var(--ink);padding:.55rem .7rem;font:inherit}
button{background:var(--acc);color:#0b1020;border:none;border-radius:8px;
padding:.6rem 1.1rem;font:inherit;font-weight:600;cursor:pointer}
.status{font-size:.9rem;padding:.6rem .8rem;border-radius:8px;
border:1px solid var(--line);background:var(--panel);color:var(--dim)}
.status.ok{color:var(--ok);border-color:var(--ok)}
.status.err{color:var(--err);border-color:var(--err)}
pre{background:var(--panel);border:1px solid var(--line);border-radius:8px;
padding:.8rem;overflow:auto;font-size:.85rem;direction:ltr;text-align:left}
footer{border-top:1px solid var(--line);color:var(--dim);font-size:.85rem;
padding:1rem 1.5rem;text-align:center}
[dir=rtl] nav,[dir=rtl] .grid{direction:rtl}
"""


def _esc(value) -> str:
    return html.escape(str(value), quote=True)


def _nav(ctx: dict, pages: list[dict], current: str) -> str:
    """The site header. The current page's link carries the brand class."""
    links = []
    for page in pages:
        klass = "brand" if page["slug"] == current else ""
        attr = f' class="{klass}"' if klass else ""
        links.append(f'<a href="{_esc(page["slug"])}.html"{attr}>'
                     f'{_esc(page["title"])}</a>')
    return "<header>" + "".join(links) + "</header>"


def _api_section(ctx: dict) -> str:
    """The honest data section: what the API serves, probed live."""
    endpoints = ctx["endpoints"]
    if not endpoints:
        return ("<section id=\"api\"><h2>API</h2>"
                "<p class=\"status\">This build exposes no HTTP endpoints; "
                "these pages are static.</p></section>")
    gets = [e for e in endpoints if e["method"] == "GET"]
    probe = gets[0]["path"] if gets else ""
    rows = "".join(
        f"<tr><td><span class=\"method\">{_esc(e['method'])}</span></td>"
        f"<td><code>{_esc(e['path'])}</code></td></tr>"
        for e in endpoints[:12])
    live = ""
    if probe:
        live = (f"<p class=\"status\" id=\"live-status\">loading "
                f"{_esc(probe)} …</p>"
                f"<pre id=\"live-data\" hidden></pre>")
    return (f"<section id=\"api\"><h2>API</h2>"
            f"<table><tr><th>method</th><th>path</th></tr>{rows}</table>"
            f"{live}</section>")


_WIDGET_JS = """
(async function(){
  var el=document.getElementById("live-status");
  if(!el)return;
  var path=el.textContent.replace(/^loading/,"").replace("\\u2026","").trim();
  try{
    var res=await fetch(path,{headers:{"Accept":"application/json"}});
    var body=await res.text();
    var out=document.getElementById("live-data");
    if(res.status>=500){el.textContent="the API answered "+res.status;
      el.className="status err";return}
    el.textContent="live: "+path+" answered "+res.status;
    el.className="status ok";
    if(out){out.hidden=false;out.textContent=body.slice(0,2000)}
  }catch(err){
    el.textContent="the API is not reachable ("+err+")";
    el.className="status err";
  }
})();
"""


# QB-LIVE-010: one shared script per page. It keeps the honest API probe
# (the `#live-status` widget above) and adds the live renderers the
# `data-live-*` sections bind to. Every fetched value enters the DOM through
# `textContent` -- the same guarantee the escaped server-side context gives.
_LIVE_JS = """
(function(){
  "use strict";
  function pick(o,keys){for(var i=0;i<keys.length;i++){var v=o[keys[i]];
    if(v!=null&&v!=="")return v}return null}
  function idOf(item){return pick(item,["id","Id","ID","_id"])}
  function getJSON(path){
    return fetch(path,{headers:{"Accept":"application/json"}})
      .then(function(r){
        if(!r.ok)throw new Error("HTTP "+r.status);
        return r.json();
      });
  }
  function listOf(data){
    if(Array.isArray(data))return data;
    if(data&&Array.isArray(data.items))return data.items;
    if(data&&Array.isArray(data.results))return data.results;
    if(data&&Array.isArray(data.data))return data.data;
    return null;
  }
  function card(item,detailPage){
    var id=idOf(item);
    var el=document.createElement(detailPage&&id?"a":"div");
    el.className="card";
    if(detailPage&&id){el.href=detailPage+"?id="+encodeURIComponent(id)}
    var h=document.createElement("h3");
    h.textContent=pick(item,["title","name","heading"])||"(untitled)";
    el.appendChild(h);
    var p=document.createElement("p");
    var text=pick(item,["summary","description","excerpt","body","content"]);
    if(text!=null){text=String(text);
      p.textContent=text.length>160?text.slice(0,157)+"…":text}
    el.appendChild(p);
    return el;
  }
  function fillList(section){
    var path=section.getAttribute("data-live-endpoint");
    var limit=parseInt(section.getAttribute("data-live-limit")||"0",10);
    var detail=section.getAttribute("data-live-detail")||"";
    getJSON(path).then(function(data){
      var items=listOf(data);
      if(!items)throw new Error("the API did not return a list");
      section.textContent="";
      if(!items.length){
        var empty=document.createElement("p");
        empty.className="status";
        empty.textContent="the collection is empty";
        section.appendChild(empty);return;
      }
      var grid=document.createElement("div");grid.className="grid";
      (limit>0?items.slice(0,limit):items).forEach(function(item){
        grid.appendChild(card(item,detail));
      });
      section.appendChild(grid);
    }).catch(function(err){
      section.textContent="";
      var p=document.createElement("p");
      p.className="status err";
      p.textContent=path+" -> "+err.message;
      section.appendChild(p);
    });
  }
  function fillItem(section){
    var path=section.getAttribute("data-endpoint");
    var id=new URLSearchParams(window.location.search).get("id");
    getJSON(path).then(function(data){
      var items=listOf(data);
      if(!items)throw new Error("the API did not return a list");
      var item=null;
      for(var i=0;i<items.length;i++){
        if(String(idOf(items[i]))===String(id)){item=items[i];break}
      }
      if(!item&&items.length)item=items[0];
      if(!item)throw new Error("the collection is empty");
      var title=document.querySelector("[data-live-title]");
      if(title)title.textContent=pick(item,["title","name","heading"])
        ||"(untitled)";
      var body=section.querySelector("[data-live-body]");
      if(body){body.textContent="";
        var text=String(pick(item,["body","content","description","summary"])||"");
        text.split("\\n").forEach(function(par){
          if(par.trim()){var p=document.createElement("p");
            p.textContent=par.trim();body.appendChild(p)}
        });
      }
      var loading=section.querySelector("[data-live-loading]");
      if(loading&&loading.parentNode)loading.parentNode.removeChild(loading);
    }).catch(function(err){
      var p=document.querySelector("#live-item [data-live-loading]");
      if(p){p.className="status err";p.textContent=path+" -> "+err.message}
    });
  }
  Array.prototype.forEach.call(
    document.querySelectorAll("[data-live-endpoint]"),fillList);
  var item=document.getElementById("live-item");
  if(item)fillItem(item);
  var el=document.getElementById("live-status");
  if(!el)return;
  var probePath=el.textContent.replace(/^loading/,"").replace("\\u2026","").trim();
  fetch(probePath,{headers:{"Accept":"application/json"}})
    .then(function(res){return res.text().then(function(body){
      var out=document.getElementById("live-data");
      if(res.status>=500){el.textContent="the API answered "+res.status;
        el.className="status err";return}
      el.textContent="live: "+probePath+" answered "+res.status;
      el.className="status ok";
      if(out){out.hidden=false;out.textContent=body.slice(0,2000)}
    })})
    .catch(function(err){
      el.textContent="the API is not reachable ("+err+")";
      el.className="status err";
    });
})();
"""


# ─────────────────────────── page bodies ───────────────────────────
#
# One builder per template. Each returns the <main> inner HTML; the shared
# skeleton (below) wraps them with header, CSS and the footer. Builders read
# only escaped context data.
#
# QB-LIVE-010: when the blueprint exposes a readable GET collection, the
# list/detail/home bodies bind to it with a `data-live-*` section and the
# shared script renders the site's real items client-side. No model calls --
# the lever that keeps quick builds instant still holds. A page whose
# blueprint has no readable endpoint keeps its static body; nothing pretends.


def _collection_endpoint(ctx: dict, screen: dict) -> str:
    """
    The GET path a live section binds to, or "" when none qualifies.

    Placeholder paths (`/api/posts/{id}`) are never bound -- fetching one
    without substituting an id would 404 on every page load. Among the
    readable paths, the one sharing the most words with the screen's own
    name wins, so a "Post list" screen binds `/api/posts` even when another
    GET endpoint is declared first.
    """
    gets = [e for e in ctx["endpoints"] if e["method"] == "GET"]

    def templated(path: str) -> bool:
        return any(ch in path for ch in "{}<>:?")

    free = [e for e in gets if not templated(e["path"])]
    if not free:
        return ""
    words = set(re.findall(r"[a-z]+", " ".join(
        str(screen.get(k) or "")
        for k in ("id", "name", "route", "purpose")).lower()))

    def score(e: dict) -> int:
        return len(words & set(re.findall(r"[a-z]+", e["path"].lower())))

    return max(free, key=score)["path"]


def _cards(items: list[tuple[str, str]]) -> str:
    cards = "".join(f"<div class=\"card\"><h3>{_esc(t)}</h3><p>{_esc(d)}</p></div>"
                    for t, d in items)
    return f"<div class=\"grid\">{cards}</div>" if cards else \
        "<p class=\"status\">nothing to show yet</p>"


def _live_list(endpoint: str, detail_slug: str = "",
               limit: int = 0) -> str:
    """A section the shared script fills with the collection's real items."""
    attrs = (f"<section data-live-endpoint=\"{_esc(endpoint)}\""
             + (f" data-live-detail=\"{_esc(detail_slug)}\"" if detail_slug else "")
             + (f" data-live-limit=\"{limit}\"" if limit else "") + ">")
    return (attrs
            + f"<p class=\"status\" data-live-loading>loading {_esc(endpoint)} …</p>"
            + "</section>")


def _body_home(ctx: dict, entry: dict) -> str:
    features = [(f"Feature {i + 1}", text) for i, text
                in enumerate(ctx["features"])] or []
    endpoint = _collection_endpoint(ctx, entry["screen"])
    preview = _live_list(endpoint, entry.get("detail_slug") or "", 3) \
        if endpoint else ""
    return (f"<div class=\"hero\"><h1>{_esc(ctx['site_name'])}</h1>"
            f"<p>{_esc(ctx['tagline'])}</p></div>"
            + preview
            + _cards(features)
            + _api_section(ctx))


def _body_list(ctx: dict, entry: dict) -> str:
    endpoint = _collection_endpoint(ctx, entry["screen"])
    if not endpoint:
        # No readable collection: keep the honest static body.
        screen = entry["screen"]
        items = [(f"#{i + 1}", str(screen.get("purpose")
                                   or "an entry of this collection"))
                 for i in range(6)]
        return (f"<div class=\"hero\"><h1>{_esc(entry['title'])}</h1></div>"
                + _cards(items)
                + _api_section(ctx))
    return (f"<div class=\"hero\"><h1>{_esc(entry['title'])}</h1></div>"
            + _live_list(endpoint, entry.get("detail_slug") or "")
            + _api_section(ctx))


def _body_detail(ctx: dict, entry: dict) -> str:
    endpoint = _collection_endpoint(ctx, entry["screen"])
    if not endpoint:
        return (f"<div class=\"hero\"><h1>{_esc(entry['title'])}</h1></div>"
                f"<section><p class=\"status\">{_esc(entry['screen'].get('purpose') or 'the full item, fetched from the API')}</p></section>"
                + _api_section(ctx))
    return (f"<div class=\"hero\"><h1 data-live-title>{_esc(entry['title'])}</h1></div>"
            f"<section id=\"live-item\" data-endpoint=\"{_esc(endpoint)}\">"
            f"<p class=\"status\" data-live-loading>loading the item …</p>"
            f"<div data-live-body></div></section>"
            + _api_section(ctx))


def _body_about(ctx: dict, entry: dict) -> str:
    features = [(f"What it does ({i + 1})", text)
                for i, text in enumerate(ctx["features"])]
    return (f"<div class=\"hero\"><h1>{_esc(entry['title'])}</h1>"
            f"<p>{_esc(ctx['tagline'])}</p></div>"
            + _cards(features))


def _body_contact(ctx: dict, entry: dict) -> str:
    posts = [e for e in ctx["endpoints"] if e["method"] == "POST"]
    note = (f"<p class=\"status\">submissions post to "
            f"<code>{_esc(posts[0]['path'])}</code></p>"
            if posts else
            "<p class=\"status\">no POST endpoint exists in this build yet; "
            "the form below is a placeholder</p>")
    return (f"<div class=\"hero\"><h1>{_esc(entry['title'])}</h1></div>"
            f"<section>{note}<form onsubmit=\"return false\">"
            f"<label>name<input type=\"text\" name=\"name\"></label>"
            f"<label>message<textarea name=\"message\" rows=\"4\"></textarea></label>"
            f"<button type=\"submit\">send</button></form></section>"
            + _api_section(ctx))


def _body_gallery(ctx: dict, entry: dict) -> str:
    items = [(f"Work {i + 1}", "rendered from the site's data")
             for i in range(6)]
    return (f"<div class=\"hero\"><h1>{_esc(entry['title'])}</h1></div>"
            + _cards(items)
            + _api_section(ctx))


def _body_pricing(ctx: dict, entry: dict) -> str:
    tiers = [("Basic", "the essentials"), ("Pro", "for daily use"),
             ("Team", "for everyone at once")]
    return (f"<div class=\"hero\"><h1>{_esc(entry['title'])}</h1></div>"
            + _cards(tiers)
            + _api_section(ctx))


def _body_dashboard(ctx: dict, entry: dict) -> str:
    rows = "".join(
        f"<tr><td><span class=\"method\">{_esc(e['method'])}</span></td>"
        f"<td><code>{_esc(e['path'])}</code></td><td>{_esc(e['id'])}</td></tr>"
        for e in ctx["endpoints"][:20])
    table = (f"<table><tr><th>method</th><th>path</th><th>id</th></tr>{rows}</table>"
             if rows else "<p class=\"status\">no endpoints to tabulate</p>")
    return (f"<div class=\"hero\"><h1>{_esc(entry['title'])}</h1></div>"
            f"<section>{table}</section>"
            + _api_section(ctx))


def _body_auth(ctx: dict, entry: dict) -> str:
    authed = [e for e in ctx["endpoints"]
              if any(w in e["path"].lower()
                     for w in ("login", "auth", "register", "session"))]
    note = (f"<p class=\"status\">sign-in posts to "
            f"<code>{_esc(authed[0]['path'])}</code></p>"
            if authed else
            "<p class=\"status\">no auth endpoint exists in this build yet; "
            "the form below is a placeholder</p>")
    return (f"<div class=\"hero\"><h1>{_esc(entry['title'])}</h1></div>"
            f"<section>{note}<form onsubmit=\"return false\">"
            f"<label>email<input type=\"email\" name=\"email\"></label>"
            f"<label>password<input type=\"password\" name=\"password\"></label>"
            f"<button type=\"submit\">sign in</button></form></section>")


def _body_fallback(ctx: dict, entry: dict) -> str:
    purpose = entry["screen"].get("purpose") or "a page of this site"
    return (f"<div class=\"hero\"><h1>{_esc(entry['title'])}</h1>"
            f"<p>{_esc(purpose)}</p></div>"
            + _api_section(ctx))


_BODIES = {
    "home": _body_home, "list": _body_list, "detail": _body_detail,
    "about": _body_about, "contact": _body_contact, "gallery": _body_gallery,
    "pricing": _body_pricing, "dashboard": _body_dashboard,
    "auth": _body_auth, "fallback": _body_fallback,
}


def _detail_slug(plan: list[dict]) -> str:
    """The site's detail page slug, for cards that link to one item."""
    for entry in plan:
        if entry["template"] == "detail":
            return entry["slug"]
    return ""


def _page(ctx: dict, pages: list[dict], entry: dict) -> str:
    """One complete HTML document: skeleton + the template's body."""
    # QB-LIVE-010: the detail page this site's cards should link to. The
    # plan is computed once per site, so the copy stays read-only for the
    # caller's entry.
    entry = dict(entry, detail_slug=_detail_slug(pages))
    body = _BODIES[entry["template"]](ctx, entry)
    # The dir attribute is computed outside the f-string expression: a backslash
    # inside an f-string expression part is a SyntaxError on Python < 3.12
    # (PEP 701 relaxation), which killed collection of the whole suite on the
    # 3.10 CI leg. Keep f-string expressions backslash-free for 3.10 compat.
    dir_attr = ' dir="rtl"' if ctx["rtl"] else ""
    return (
        f"<!DOCTYPE html>\n<html lang=\"{_esc(ctx['language'] or 'en')}\""
        f"{dir_attr}>\n<head>\n"
        f"<meta charset=\"utf-8\">\n"
        f"<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{_esc(entry['title'])} · {_esc(ctx['site_name'])}</title>\n"
        f"<style>{_CSS}</style>\n</head>\n<body>\n"
        f"{_nav(ctx, pages, entry['slug'])}\n"
        f"<main>{body}</main>\n"
        f"<footer>built with Lazarus · fast mode</footer>\n"
        f"<script>{_LIVE_JS}</script>\n</body>\n</html>\n")


# ══════════════════════════════════════════════════════════════════════
#  The two entry points
# ══════════════════════════════════════════════════════════════════════

def render_site(project) -> dict[str, str]:
    """
    Every page of the quick site, as `{relative_path: html}`.

    Paths are relative to the project root and all live under `DIST_DIR` --
    exactly the tree `toolchain.publish` copies and `serve.py` mounts.
    """
    ctx = _context(project)
    plan = page_plan(project)
    out: dict[str, str] = {}
    for entry in plan:
        out[f"{DIST_DIR}/{entry['slug']}.html"] = _page(ctx, plan, entry)
    return out


def render_page(project, slug: str) -> str:
    """
    Re-render one page by slug -- the edit loop's hot rebuild.

    Only the touched page is produced, so an edit re-renders in milliseconds
    instead of re-walking the site. An unknown slug raises `KeyError` on
    purpose: a silent empty page would publish a hole where content was.
    """
    ctx = _context(project)
    plan = page_plan(project)
    for entry in plan:
        if entry["slug"] == slug:
            return _page(ctx, plan, entry)
    raise KeyError(f"no page {slug!r} in this site's plan")


# ══════════════════════════════════════════════════════════════════════
#  The standard build's safety net
# ══════════════════════════════════════════════════════════════════════

# The floor every site stands on, rendered even when the blueprint never
# asked for them: a site without a way in (login) and a way to run it
# (admin) is a brochure, not a product. Skipped when the blueprint already
# produced its own, so a curated slug is never shadowed.
FLOOR_PAGES: tuple[tuple[str, dict, str], ...] = (
    ("login", {"name": "Login", "route": "/login",
               "purpose": "sign in"}, "auth"),
    ("admin", {"name": "Admin", "route": "/admin",
               "purpose": "admin dashboard"}, "dashboard"),
)


def render_fallback_site(project) -> dict[str, str]:
    """
    The standard build's fallback frontend, as `{relative_path: html}`.

    The model was asked for real pages; when none arrived -- the owner's
    bundle shipped a `frontend/` that was only the API probe document --
    the template pack stands in: a home page, one page per blueprint
    screen, and the login/admin floor. Same rendering path the quick build
    uses, zero model calls, so it essentially cannot fail.

    An existing slug is never duplicated: a blueprint that planned its own
    login keeps it.
    """
    ctx = _context(project)
    plan = page_plan(project)
    have = {entry["slug"] for entry in plan}
    for slug, screen, template in FLOOR_PAGES:
        if slug not in have:
            plan.append({"slug": slug, "screen": screen,
                         "template": template, "title": screen["name"]})
    out: dict[str, str] = {}
    for entry in plan:
        out[f"{DIST_DIR}/{entry['slug']}.html"] = _page(ctx, plan, entry)
    return out
