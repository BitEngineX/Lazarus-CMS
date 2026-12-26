"""
Rule-based server-side rendered pages for quick builds: ten page templates.

The quick blueprint already names one template id per screen (see
`engine/blueprint_stages.PAGE_TEMPLATES`). This module renders each screen as
a static HTML page into `frontend/dist/` with **no model calls** -- it is the
deterministic safety net under the quick build and the standard build's
frontend fallback.

The contract between the two sides: `blueprint_stages.PAGE_TEMPLATES` ids are
the vocabulary, and every id it names has a body builder here. `fallback` is
an internal eleventh shape for a screen that names nothing known. A quick
site is a user-facing product, not an API console: pages show real content
and real controls (list, detail, create/edit form, admin dashboard) bound to
the site's own endpoints. No endpoint tables, no debug probes, no English
placeholder text on a Persian page.

Every interpolated value is HTML-escaped. All fetched values enter the DOM
through `textContent`.
"""

from __future__ import annotations

import html
import json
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
#  The template pack
# ══════════════════════════════════════════════════════════════════════
#
# One entry per page archetype the quick blueprint can ask for. The ids match
# `engine/blueprint_stages.PAGE_TEMPLATES`; `fallback` is internal. `matches`
# keywords are only a fallback for a screen that carries no template id.

TEMPLATES: dict[str, dict] = {
    "home": {
        "name": "Home / landing",
        "description": "hero with site name and tagline, a preview of the main "
                       "collection and the product's highlights",
        "matches": ("home", "landing", "index", "main page", "hero", "خانه",
                    "اصلی", "صفحه اصلی", "لندینگ"),
    },
    "list": {
        "name": "Collection / list",
        "description": "card grid of the site's primary items with a link to "
                       "each item and a create button",
        "matches": ("list", "blog", "posts", "news", "products", "articles",
                    "archive", "feed", "لیست", "وبلاگ", "مقالات", "محصولات",
                    "اخبار"),
    },
    "detail": {
        "name": "Detail / article",
        "description": "single-item page fed by the collection endpoint",
        "matches": ("detail", "article", "item", "read", "single",
                    "جزئیات", "مطلب", "نوشته"),
    },
    "form": {
        "name": "Form",
        "description": "create or edit one record, wired to POST/PUT",
        "matches": ("form", "new", "create", "edit", "add", "submit",
                    "فرم", "جدید", "ساختن", "ویرایش", "افزودن"),
    },
    "auth": {
        "name": "Sign in",
        "description": "sign-in form over the auth endpoint when it exists",
        "matches": ("auth", "login", "sign in", "signin", "signup", "register",
                    "account", "ورود", "ثبت نام", "حساب", "رمز"),
    },
    "dashboard": {
        "name": "Dashboard",
        "description": "management table over the collection with edit and "
                       "delete actions and a create button",
        "matches": ("dashboard", "admin", "panel", "reports", "metrics",
                    "پنل", "مدیریت", "داشبورد", "گزارش"),
    },
    "profile": {
        "name": "Profile",
        "description": "one person's identity and activity from the data",
        "matches": ("profile", "account page", "پروفایل", "حساب کاربری"),
    },
    "settings": {
        "name": "Settings",
        "description": "preference form when an update endpoint exists",
        "matches": ("settings", "preferences", "config", "تنظیمات", "پیکربندی"),
    },
    "contact": {
        "name": "Contact",
        "description": "contact details and a form wired to a POST endpoint "
                       "when one exists",
        "matches": ("contact", "feedback", "support", "message us", "تماس",
                    "ارتباط", "پیام", "پشتیبانی"),
    },
    "error": {
        "name": "Not found",
        "description": "friendly miss with a link back to the home page",
        "matches": ("error", "not found", "404", "خطا", "پیدا نشد"),
    },
    "fallback": {
        "name": "Generic page",
        "description": "clean content page for anything the other templates "
                       "do not claim",
        "matches": (),
    },
}

DEFAULT_TEMPLATE = "fallback"

# Localized micro-copy. The Persian side is the default for RTL sites; every
# user-visible string the templates write themselves lives here (no more
# "nothing to show yet" / "Feature 1" on a Persian page).
_TEXT: dict[str, tuple[str, str]] = {
    "loading": ("در حال بارگذاری…", "Loading…"),
    "empty": ("هنوز موردی ثبت نشده است.", "Nothing here yet."),
    "error": ("خطا", "Error"),
    "save": ("ذخیره", "Save"),
    "publish": ("ثبت", "Submit"),
    "delete": ("حذف", "Delete"),
    "edit": ("ویرایش", "Edit"),
    "add_new": ("ایجاد مورد جدید", "Add new"),
    "confirm_delete": ("این مورد حذف شود؟", "Delete this item?"),
    "actions": ("عملیات", "Actions"),
    "title": ("عنوان", "Title"),
    "summary": ("خلاصه", "Summary"),
    "body": ("متن", "Body"),
    "name": ("نام", "Name"),
    "message": ("پیام", "Message"),
    "email": ("ایمیل", "Email"),
    "password": ("رمز عبور", "Password"),
    "sign_in": ("ورود", "Sign in"),
    "send": ("ارسال", "Send"),
    "saved": ("ذخیره شد.", "Saved."),
    "deleted": ("حذف شد.", "Deleted."),
    "sign_in_unavailable": ("سرویس ورود در این نسخه فعال نیست.",
                            "Sign-in is not available in this build."),
    "contact_unavailable": ("راه ارتباطی ثبت نشده است.",
                            "No contact endpoint is available."),
    "no_collection": ("هنوز داده‌ای برای نمایش نیست.",
                      "Nothing to display yet."),
    "settings_note": ("تنظیمات این صفحه در این نسخه قابل تغییر نیست.",
                      "These settings cannot be changed in this build."),
    "not_found_title": ("صفحه پیدا نشد", "Page not found"),
    "not_found_body": ("نشانی که خواستید وجود ندارد.",
                       "The address you asked for does not exist."),
    "back_home": ("بازگشت به خانه", "Back to home"),
    "profile_note": ("این صفحه اطلاعات کاربر را از داده‌های سایت نشان می‌دهد.",
                     "This page shows an account from the site's data."),
    "form_title_new": ("افزودن", "Create"),
    "form_title_edit": ("ویرایش", "Edit"),
    "form_body": ("این اطلاعات در سایت ذخیره می‌شود.",
                  "This information is saved to the site."),
    "collection": ("فهرست", "Collection"),
}

# Common screen names the quick map writes in English -> Persian, so an RTL
# site's navigation reads in Persian instead of "Post form / Admin dashboard".
_FA_TITLES = {
    "home": "خانه", "landing": "خانه", "posts": "نوشته‌ها", "post list": "نوشته‌ها",
    "post": "پست", "post detail": "پست", "post form": "فرم پست",
    "new post": "پست تازه", "add post": "پست تازه", "create post": "پست تازه",
    "admin": "مدیریت", "admin dashboard": "داشبورد مدیریت",
    "dashboard": "داشبورد", "login": "ورود", "sign in": "ورود",
    "contact": "تماس با ما", "contact us": "تماس با ما", "about": "دربارهٔ ما",
    "profile": "پروفایل", "settings": "تنظیمات", "not found": "صفحه پیدا نشد",
    "menu": "منو", "menu list": "منو", "dish detail": "جزئیات غذا",
}


def _t(ctx: dict, key: str) -> str:
    fa, en = _TEXT.get(key, (key, key))
    return fa if ctx.get("rtl") else en


# ══════════════════════════════════════════════════════════════════════
#  The machine-readable map
# ══════════════════════════════════════════════════════════════════════

def catalog() -> list[dict]:
    """The templates as data: id, name, description, match keywords."""
    return [{"id": tid, "name": spec["name"],
             "description": spec["description"], "matches": list(spec["matches"])}
            for tid, spec in sorted(TEMPLATES.items())]


def pick_template(screen: dict) -> str:
    """
    The template id a screen renders with when the blueprint named none.

    Pure keyword evidence over the screen's own words -- no call, no model.
    The longest keyword hit wins; nothing matching lands on the generic page.
    """
    text = " ".join(str(screen.get(k) or "") for k in
                    ("id", "name", "title", "purpose", "route")).lower()
    best, best_len = DEFAULT_TEMPLATE, 0
    for tid, spec in TEMPLATES.items():
        for word in spec["matches"]:
            if word in text and len(word) > best_len:
                best, best_len = tid, len(word)
    return best


def screen_template(screen: dict) -> str:
    """
    The renderer's template id for a blueprint screen.

    The quick blueprint names a template in `screen["template"]` (its catalog
    is `blueprint_stages.PAGE_TEMPLATES`). The renderer honours that id --
    keyword guessing is only the fallback for older blueprints that carry
    none (or an unknown id).
    """
    tid = str(screen.get("template") or "").strip().lower()
    if tid in _BODIES:
        return tid
    return pick_template(screen)


# ══════════════════════════════════════════════════════════════════════
#  Context: everything the templates render, read from the project
# ══════════════════════════════════════════════════════════════════════

def _engine_file(project, attribute: str) -> dict:
    """
    One engine file of the project, or {} when it is not there.

    Tolerant on purpose: the fallback emitter must render for any project
    the build can hand it -- a missing file renders an empty section, a
    missing attribute renders nothing.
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
    rtl = _is_rtl(language)
    tagline = str(brief.get("one_liner") or context.get("one_liner") or "").strip()
    # The quick proposal may echo the user's raw prompt as the one-liner; a
    # hero should not repeat "I want a website with ...". A request-shaped
    # sentence (or a long one) is dropped rather than pasted under the name.
    request_like = re.search(
        r"(می[\u200c ]?خوام|می[\u200c ]?خواهم|می[\u200c ]?خواهیم|بساز|لطفا|لطفاً|"
        r"\bi want\b|\bi need\b|\bbuild me\b|\bmake me\b|\bcreate\b|\bplease\b)",
        tagline, re.IGNORECASE)
    if len(tagline) > 90 or request_like or tagline == str(
            proposal.get("user_description") or "").strip():
        tagline = ""
    tables = ((blueprint.get("data_model") or {}).get("tables") or [])
    return {
        "site_name": str(name),
        "tagline": tagline,
        "features": [str(f) for f in (brief.get("core_features") or [])[:6]],
        "endpoints": _endpoints(blueprint),
        "screens": _screens(blueprint),
        "tables": [t for t in tables if isinstance(t, dict)],
        "rtl": rtl,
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


def _display_title(title: str, ctx: dict) -> str:
    text = str(title or "").strip()
    if ctx.get("rtl"):
        translated = _FA_TITLES.get(text.lower())
        if translated:
            return translated
    return text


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


def _new_page(plan: list[dict], template: str, screen: dict, ctx: dict,
              used: set[str]) -> dict:
    title = str(screen.get("name") or screen.get("id")
                or TEMPLATES.get(template, {}).get("name") or "page")
    return {"slug": _slug(screen, used), "screen": screen,
            "template": template, "title": title}


def page_plan(project) -> list[dict]:
    """
    The pages a quick site renders: index first, then one per screen.

    The index comes from the screen that owns `/` (or the first home-ish
    screen); every other screen becomes its own page under `DIST_DIR`,
    rendered with the template its blueprint named. A blueprint with no
    screens at all still gets a home page.
    """
    ctx = _context(project)
    screens = list(ctx["screens"])
    plan: list[dict] = []
    used: set[str] = set()

    home_idx = next((i for i, s in enumerate(screens)
                     if str(s.get("route") or "").rstrip("/") == ""), None)
    if home_idx is None:
        home_idx = next((i for i, s in enumerate(screens)
                         if screen_template(s) == "home"), None)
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
        template = screen_template(screen)
        if template == "home":
            template = "fallback"  # one home per site
        plan.append(_new_page(plan, template, screen, ctx, used))
    return plan


# ══════════════════════════════════════════════════════════════════════
#  Rendering: shared CSS and one live script per page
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
a.card{text-decoration:none;color:inherit}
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
form{display:grid;gap:.8rem;max-width:26rem}
label{font-size:.9rem;color:var(--dim)}
input,textarea{background:var(--bg);border:1px solid var(--line);border-radius:8px;
color:var(--ink);padding:.55rem .7rem;font:inherit}
button,.btn{background:var(--acc);color:#0b1020;border:none;border-radius:8px;
padding:.6rem 1.1rem;font:inherit;font-weight:600;cursor:pointer;
text-decoration:none;display:inline-block}
.btn.ghost{background:var(--panel);color:var(--ink);border:1px solid var(--line)}
button.danger{background:var(--err)}
.row-actions{white-space:nowrap}
.row-actions .btn{padding:.35rem .7rem;font-size:.85rem;margin-inline-end:.4rem}
.status{font-size:.9rem;padding:.6rem .8rem;border-radius:8px;
border:1px solid var(--line);background:var(--panel);color:var(--dim)}
.status.ok{color:var(--ok);border-color:var(--ok)}
.status.err{color:var(--err);border-color:var(--err)}
footer{border-top:1px solid var(--line);color:var(--dim);font-size:.85rem;
padding:1rem 1.5rem;text-align:center}
[dir=rtl] nav,[dir=rtl] .grid{direction:rtl}
"""


def _esc(value) -> str:
    return html.escape(str(value), quote=True)


def _xmlid(value) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", str(value or "")) or "page"


# One shared script per page. Every fetched value enters the DOM through
# `textContent`; every page carries the localized strings in `T`.
_LIVE_JS = """
(function(){
  "use strict";
  var T=__T__;
  function $(id){return document.getElementById(id)}
  function pick(o,keys){for(var i=0;i<keys.length;i++){var v=o[keys[i]];
    if(v!=null&&v!=="")return v}return null}
  function idOf(item){return pick(item,["id","Id","ID","_id"])}
  function itemPath(base,id){return base.replace(/\\{id\\}/,encodeURIComponent(String(id)))}
  function getJSON(path){
    return fetch(path,{headers:{"Accept":"application/json"}})
      .then(function(r){
        if(!r.ok)throw new Error("HTTP "+r.status);
        return r.json();
      });
  }
  function sendJSON(method,path,body){
    return fetch(path,{method:method,headers:{"Accept":"application/json",
      "Content-Type":"application/json"},body:JSON.stringify(body||{})})
      .then(function(r){
        if(r.status===204)return null;
        return r.json().catch(function(){return null}).then(function(d){
          if(!r.ok)throw new Error((d&&d.error)||("HTTP "+r.status));return d});
      });
  }
  function listOf(data){
    if(Array.isArray(data))return data;
    if(data&&Array.isArray(data.items))return data.items;
    if(data&&Array.isArray(data.results))return data.results;
    if(data&&Array.isArray(data.data))return data.data;
    return null;
  }
  function statusIn(container,text,cls){
    container.textContent="";
    var p=document.createElement("p");
    p.className="status"+(cls?" "+cls:"");
    p.textContent=text;
    container.appendChild(p);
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
      if(!items.length){statusIn(section,T.empty,"");return}
      var grid=document.createElement("div");grid.className="grid";
      (limit>0?items.slice(0,limit):items).forEach(function(item){
        grid.appendChild(card(item,detail));
      });
      section.appendChild(grid);
    }).catch(function(err){
      statusIn(section,path+" -> "+err.message,"err");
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
      if(!item){statusIn(section,T.empty,"");return}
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
      var edit=section.querySelector("[data-live-edit]");
      var editPage=section.getAttribute("data-edit");
      if(edit&&editPage&&idOf(item)){edit.href=editPage+"?id="+encodeURIComponent(idOf(item));edit.hidden=false}
      var loading=section.querySelector("[data-live-loading]");
      if(loading&&loading.parentNode)loading.parentNode.removeChild(loading);
    }).catch(function(err){
      statusIn(section,path+" -> "+err.message,"err");
    });
  }
  function fillDashboard(section){
    var path=section.getAttribute("data-collection");
    var itemTpl=section.getAttribute("data-item")||"";
    var editPage=section.getAttribute("data-edit")||"";
    var box=section.querySelector("[data-rows]")||section;
    function load(){
      getJSON(path).then(function(data){
        var items=listOf(data);
        if(!items)throw new Error("the API did not return a list");
        box.textContent="";
        if(!items.length){statusIn(box,T.empty,"");return}
        var table=document.createElement("table");
        var head=document.createElement("tr");
        ["title","summary",""].forEach(function(key){
          var th=document.createElement("th");
          th.textContent=key==="title"?T.title:(key==="summary"?T.summary:T.actions);
          head.appendChild(th);
        });
        table.appendChild(head);
        items.forEach(function(item){
          var tr=document.createElement("tr");
          var tdTitle=document.createElement("td");
          tdTitle.textContent=pick(item,["title","name","heading"])||"(untitled)";
          var tdSum=document.createElement("td");
          tdSum.textContent=String(pick(item,["summary","description","excerpt","body","content"])||"");
          var tdAct=document.createElement("td");tdAct.className="row-actions";
          if(editPage){
            var a=document.createElement("a");a.className="btn ghost";
            a.href=editPage+"?id="+encodeURIComponent(idOf(item));
            a.textContent=T.edit;tdAct.appendChild(a);
          }
          if(itemTpl){
            var del=document.createElement("button");del.type="button";
            del.className="danger";del.textContent=T.delete;
            del.addEventListener("click",function(){
              if(!window.confirm(T.confirm_delete))return;
              sendJSON("DELETE",itemPath(itemTpl,idOf(item))).then(function(){
                load();
              }).catch(function(err){
                statusIn(box,err.message,"err");
              });
            });
            tdAct.appendChild(del);
          }
          tr.appendChild(tdTitle);tr.appendChild(tdSum);tr.appendChild(tdAct);
          table.appendChild(tr);
        });
        box.appendChild(table);
      }).catch(function(err){statusIn(box,path+" -> "+err.message,"err")});
    }
    load();
  }
  function bindForm(form){
    var collection=form.getAttribute("data-collection");
    var itemTpl=form.getAttribute("data-item")||"";
    var success=form.getAttribute("data-success")||"";
    var status=$(form.getAttribute("data-status")||"");
    var id=new URLSearchParams(window.location.search).get("id");
    var editing=!!(id&&itemTpl);
    form.addEventListener("submit",function(ev){
      ev.preventDefault();
      var payload={};
      Array.prototype.forEach.call(form.elements,function(el){
        if(el.name&&!el.disabled){payload[el.name]=el.value}
      });
      if(status){status.hidden=false;status.className="status";
        status.textContent=T.loading}
      var req=editing?sendJSON("PUT",itemPath(itemTpl,id),payload)
                      :sendJSON("POST",collection,payload);
      req.then(function(saved){
        if(status){status.className="status ok";status.textContent=T.saved}
        var newId=saved&&idOf(saved);
        if(success){
          window.location.href=success+(newId?"?id="+encodeURIComponent(newId):"");
          return;
        }
        form.reset();
      }).catch(function(err){
        if(status){status.className="status err";
          status.textContent=T.error+": "+err.message}
      });
    });
  }
  Array.prototype.forEach.call(
    document.querySelectorAll("[data-live-endpoint]"),fillList);
  var item=$("live-item");
  if(item)fillItem(item);
  Array.prototype.forEach.call(
    document.querySelectorAll("[data-collection][data-dashboard]"),fillDashboard);
  Array.prototype.forEach.call(document.querySelectorAll("form[data-collection]"),bindForm);
})();
"""


# ─────────────────────────── helpers ───────────────────────────

def _plural_snake(name: str) -> str:
    """Post -> posts, Category -> categories, Person -> persons."""
    word = re.sub(r"(?<!^)(?=[A-Z])", "_", str(name or "")).lower()
    word = re.sub(r"[^a-z0-9_]+", "", word).strip("_") or "items"
    if word.endswith("y") and len(word) > 1 and word[-2] not in "aeiou":
        return word[:-1] + "ies"
    if word.endswith(("s", "x", "z", "ch", "sh")):
        return word + "es"
    return word + "s"


def _templated(path: str) -> bool:
    return any(ch in str(path) for ch in "{}<>:?")


def _collection_endpoint(ctx: dict, screen: dict) -> str:
    """
    The GET path a live section binds to, or "" when none qualifies.

    Placeholder paths (`/api/posts/{id}`) are never bound. Among the readable
    paths, the one sharing the most words with the screen's own name wins.
    """
    gets = [e for e in ctx["endpoints"] if e["method"] == "GET"]
    free = [e for e in gets if not _templated(e["path"])]
    if not free:
        return ""
    words = set(re.findall(r"[a-z]+", " ".join(
        str(screen.get(k) or "")
        for k in ("id", "name", "route", "purpose")).lower()))

    def score(e: dict) -> int:
        return len(words & set(re.findall(r"[a-z]+", e["path"].lower())))

    return max(free, key=score)["path"]


def _entity_collection(ctx: dict, entity: str) -> str:
    """The GET collection path for an entity name, or ""."""
    if not entity:
        return ""
    plural = _plural_snake(entity)
    gets = [e for e in ctx["endpoints"]
            if e["method"] == "GET" and not _templated(e["path"])]
    for e in gets:
        if e["path"].rstrip("/").lower().endswith("/" + plural.lower()):
            return e["path"]
    for e in gets:
        if plural.lower() in e["path"].lower():
            return e["path"]
    return ""


def _create_endpoint(ctx: dict, collection: str = "") -> str:
    posts = [e for e in ctx["endpoints"]
             if e["method"] == "POST" and not _templated(e["path"])]
    if not posts:
        return ""
    if collection:
        for e in posts:
            if e["path"] == collection:
                return e["path"]
    return posts[0]["path"]


def _item_endpoint(ctx: dict, collection: str, method: str) -> str:
    """The `{id}` path for PUT/DELETE next to a collection path."""
    if not collection:
        return ""
    base = collection.rstrip("/")
    templated = [e for e in ctx["endpoints"]
                 if e["method"] == method and _templated(e["path"])]
    for e in templated:
        if e["path"].rstrip("/").startswith(base + "/"):
            return e["path"]
    return base + "/{id}"


def _table_for(ctx: dict, entity: str) -> dict:
    """The blueprint table of an entity, or the first table."""
    tables = ctx.get("tables") or []
    if not tables:
        return {}
    if entity:
        low = str(entity).lower()
        for table in tables:
            if str(table.get("maps_to_class") or "").lower() == low \
                    or str(table.get("name") or "").lower() == _plural_snake(entity):
                return table
    return tables[0]


def _form_fields(ctx: dict, screen: dict) -> list[dict]:
    """
    The inputs of a create/edit form for the screen's entity.

    Read from the blueprint table (every column except the primary key and
    the timestamp bookkeeping). A blueprint without tables still gets a
    title/body form so the page is usable.
    """
    table = _table_for(ctx, str(screen.get("entity") or ""))
    fields = []
    for column in (table.get("columns") or []):
        if not isinstance(column, dict):
            continue
        name = str(column.get("name") or "")
        if not name or column.get("primary_key") \
                or name in ("created_at", "updated_at"):
            continue
        label = str(column.get("description") or "").strip()
        fields.append({"name": name, "label": label or None,
                       "multiline": name in ("body", "content", "description",
                                             "summary", "text", "message")})
    if not fields:
        fields = [{"name": "title", "label": None, "multiline": False},
                  {"name": "body", "label": None, "multiline": True}]
    return fields


def _field_label(ctx: dict, field: dict) -> str:
    if field.get("label"):
        return field["label"]
    known = {"title": "title", "body": "body", "summary": "summary",
             "name": "name", "message": "message", "email": "email",
             "password": "password"}
    key = known.get(field["name"])
    return _t(ctx, key) if key else field["name"]


def _field_input(field: dict) -> str:
    name = _esc(field["name"])
    if field.get("multiline"):
        return f'<textarea id="f-{_xmlid(field["name"])}" name="{name}" rows="6"></textarea>'
    return f'<input id="f-{_xmlid(field["name"])}" name="{name}" type="text">'


# ─────────────────────────── page bodies ───────────────────────────

def _cards(items: list[tuple[str, str]]) -> str:
    cards = "".join(f"<div class=\"card\"><h3>{_esc(t)}</h3><p>{_esc(d)}</p></div>"
                    for t, d in items)
    if cards:
        return f"<div class=\"grid\">{cards}</div>"
    return ""


def _live_list(ctx: dict, endpoint: str, detail_slug: str = "",
               limit: int = 0) -> str:
    """A section the shared script fills with the collection's real items."""
    attrs = (f"<section data-live-endpoint=\"{_esc(endpoint)}\""
             + (f" data-live-detail=\"{_esc(detail_slug)}\"" if detail_slug else "")
             + (f" data-live-limit=\"{limit}\"" if limit else "") + ">")
    return (attrs
            + f"<p class=\"status\" data-live-loading>{_esc(_t(ctx, 'loading'))}</p>"
            + "</section>")


def _hero(ctx: dict, title: str, tagline: str = "") -> str:
    shown = _display_title(title, ctx)
    sub = f"<p>{_esc(tagline)}</p>" if tagline else ""
    return f"<div class=\"hero\"><h1>{_esc(shown)}</h1>{sub}</div>"


def _create_button(ctx: dict, entry: dict) -> str:
    slug = entry.get("form_slug")
    if not slug:
        return ""
    return (f"<p style=\"margin:1rem 0\"><a class=\"btn\" "
            f"href=\"{_esc(slug)}.html\">{_esc(_t(ctx, 'add_new'))}</a></p>")


def _body_home(ctx: dict, entry: dict) -> str:
    screen = entry["screen"]
    endpoint = _collection_endpoint(ctx, screen)
    preview = _live_list(ctx, endpoint, entry.get("detail_slug") or "", 3) \
        if endpoint else ""
    if not preview and not ctx["features"]:
        preview = f"<p class=\"status\">{_esc(_t(ctx, 'empty'))}</p>"
    cards = ""
    # Feature cards without the "Feature 1" prefix: the text is the content.
    if ctx["features"]:
        cards = "<div class=\"grid\">" + "".join(
            f"<div class=\"card\"><p>{_esc(text)}</p></div>"
            for text in ctx["features"]) + "</div>"
    return _hero(ctx, ctx["site_name"], ctx["tagline"]) + preview + cards


def _body_list(ctx: dict, entry: dict) -> str:
    screen = entry["screen"]
    endpoint = (_entity_collection(ctx, str(screen.get("entity") or ""))
                or _collection_endpoint(ctx, screen))
    body = _hero(ctx, entry["title"])
    if not endpoint:
        return body + f"<p class=\"status\">{_esc(_t(ctx, 'empty'))}</p>" \
            + _create_button(ctx, entry)
    return body + _live_list(ctx, endpoint, entry.get("detail_slug") or "") \
        + _create_button(ctx, entry)


def _body_detail(ctx: dict, entry: dict) -> str:
    screen = entry["screen"]
    endpoint = (_entity_collection(ctx, str(screen.get("entity") or ""))
                or _collection_endpoint(ctx, screen))
    body = _hero(ctx, entry["title"])
    if not endpoint:
        return body + f"<p class=\"status\">{_esc(_t(ctx, 'empty'))}</p>"
    edit_attr = (f" data-edit=\"{_esc(entry['form_slug'])}.html\""
                 if entry.get("form_slug") else "")
    edit = ("<p style=\"margin-top:1rem\"><a class=\"btn ghost\" "
            "data-live-edit hidden>"
            f"{_esc(_t(ctx, 'edit'))}</a></p>" if entry.get("form_slug") else "")
    return (body
            + f"<section id=\"live-item\" data-endpoint=\"{_esc(endpoint)}\"{edit_attr}>"
            + f"<p class=\"status\" data-live-loading>{_esc(_t(ctx, 'loading'))}</p>"
            + "<div data-live-body></div>" + edit + "</section>")


def _body_form(ctx: dict, entry: dict) -> str:
    screen = entry["screen"]
    entity = str(screen.get("entity") or "")
    collection = (_entity_collection(ctx, entity)
                  or _collection_endpoint(ctx, screen))
    create = _create_endpoint(ctx, collection)
    # The item template follows the collection the form actually POSTs to.
    base = create or collection
    item_tpl = _item_endpoint(ctx, base, "PUT") if base else ""
    fields = _form_fields(ctx, screen)
    body = _hero(ctx, entry["title"], _t(ctx, "form_body"))
    if not collection or not create:
        return body + f"<p class=\"status\">{_esc(_t(ctx, 'empty'))}</p>"
    inputs = "".join(
        f"<label for=\"f-{_xmlid(f['name'])}\">{_esc(_field_label(ctx, f))}</label>"
        + _field_input(f)
        for f in fields)
    success = f"{entry['detail_slug']}.html" if entry.get("detail_slug") else ""
    return (body
            + f"<section><form data-collection=\"{_esc(create)}\" "
            + f"data-item=\"{_esc(item_tpl)}\" data-success=\"{_esc(success)}\" "
            + "data-status=\"form-status\">"
            + inputs
            + f"<button type=\"submit\">{_esc(_t(ctx, 'save'))}</button>"
            + "<p class=\"status\" id=\"form-status\" hidden></p></form></section>")


def _body_auth(ctx: dict, entry: dict) -> str:
    authed = [e for e in ctx["endpoints"]
              if e["method"] == "POST" and any(
                  w in e["path"].lower()
                  for w in ("login", "auth", "register", "session"))]
    body = _hero(ctx, entry["title"])
    if not authed:
        return body + f"<section><p class=\"status\">{_esc(_t(ctx, 'sign_in_unavailable'))}</p></section>"
    return (body
            + "<section><form data-collection=\"" + _esc(authed[0]["path"]) + "\" "
            + "data-status=\"auth-status\">"
            + f"<label for=\"f-email\">{_esc(_t(ctx, 'email'))}</label>"
            + "<input id=\"f-email\" name=\"email\" type=\"email\">"
            + f"<label for=\"f-password\">{_esc(_t(ctx, 'password'))}</label>"
            + "<input id=\"f-password\" name=\"password\" type=\"password\">"
            + f"<button type=\"submit\">{_esc(_t(ctx, 'sign_in'))}</button>"
            + "<p class=\"status\" id=\"auth-status\" hidden></p></form></section>")


def _body_contact(ctx: dict, entry: dict) -> str:
    posts = [e for e in ctx["endpoints"]
             if e["method"] == "POST" and not _templated(e["path"])]
    body = _hero(ctx, entry["title"])
    if not posts:
        return body + f"<section><p class=\"status\">{_esc(_t(ctx, 'contact_unavailable'))}</p></section>"
    return (body
            + "<section><form data-collection=\"" + _esc(posts[0]["path"]) + "\" "
            + "data-status=\"contact-status\">"
            + f"<label for=\"f-name\">{_esc(_t(ctx, 'name'))}</label>"
            + "<input id=\"f-name\" name=\"name\" type=\"text\">"
            + f"<label for=\"f-message\">{_esc(_t(ctx, 'message'))}</label>"
            + "<textarea id=\"f-message\" name=\"message\" rows=\"4\"></textarea>"
            + f"<button type=\"submit\">{_esc(_t(ctx, 'send'))}</button>"
            + "<p class=\"status\" id=\"contact-status\" hidden></p></form></section>")


def _body_dashboard(ctx: dict, entry: dict) -> str:
    screen = entry["screen"]
    collection = (_collection_endpoint(ctx, screen)
                  or _entity_collection(ctx, str(screen.get("entity") or "")))
    body = _hero(ctx, entry["title"])
    if not collection:
        return body + f"<section><p class=\"status\">{_esc(_t(ctx, 'empty'))}</p></section>"
    item_tpl = _item_endpoint(ctx, collection, "DELETE")
    edit_attr = f" data-edit=\"{_esc(entry['form_slug'])}.html\"" \
        if entry.get("form_slug") else ""
    return (body
            + "<section data-collection=\"" + _esc(collection) + "\" "
            + f"data-item=\"{_esc(item_tpl)}\" data-dashboard{edit_attr}>"
            + _create_button(ctx, entry)
            + f"<div data-rows><p class=\"status\">{_esc(_t(ctx, 'loading'))}</p></div>"
            + "</section>")


def _body_profile(ctx: dict, entry: dict) -> str:
    endpoint = _collection_endpoint(ctx, entry["screen"])
    body = _hero(ctx, entry["title"], _t(ctx, "profile_note"))
    if not endpoint:
        return body + f"<section><p class=\"status\">{_esc(_t(ctx, 'empty'))}</p></section>"
    return (body
            + f"<section id=\"live-item\" data-endpoint=\"{_esc(endpoint)}\">"
            + f"<p class=\"status\" data-live-loading>{_esc(_t(ctx, 'loading'))}</p>"
            + "<div data-live-body></div></section>")


def _body_settings(ctx: dict, entry: dict) -> str:
    body = _hero(ctx, entry["title"])
    updates = [e for e in ctx["endpoints"]
               if e["method"] in ("PUT", "PATCH", "POST")]
    if not updates:
        return body + f"<section><p class=\"status\">{_esc(_t(ctx, 'settings_note'))}</p></section>"
    return (body + f"<section><p class=\"status\">{_esc(_t(ctx, 'settings_note'))}</p></section>")


def _body_error(ctx: dict, entry: dict) -> str:
    return (f"<div class=\"hero\"><h1>{_esc(_t(ctx, 'not_found_title'))}</h1>"
            f"<p>{_esc(_t(ctx, 'not_found_body'))}</p></div>"
            f"<p style=\"text-align:center\"><a class=\"btn\" href=\"index.html\">"
            f"{_esc(_t(ctx, 'back_home'))}</a></p>")


def _body_fallback(ctx: dict, entry: dict) -> str:
    purpose = entry["screen"].get("purpose") or ""
    body = _hero(ctx, entry["title"])
    return body + (f"<section><p class=\"status\">{_esc(str(purpose))}</p></section>"
                   if purpose else "")


_BODIES = {
    "home": _body_home, "list": _body_list, "detail": _body_detail,
    "form": _body_form, "auth": _body_auth, "dashboard": _body_dashboard,
    "profile": _body_profile, "settings": _body_settings,
    "contact": _body_contact, "error": _body_error, "fallback": _body_fallback,
}


def _slug_for(plan: list[dict], template: str) -> str:
    for entry in plan:
        if entry["template"] == template:
            return entry["slug"]
    return ""


def _detail_slug(plan: list[dict]) -> str:
    """The site's detail page slug, for cards that link to one item."""
    return _slug_for(plan, "detail")


def _page(ctx: dict, pages: list[dict], entry: dict) -> str:
    """One complete HTML document: skeleton + the template's body."""
    entry = dict(entry, detail_slug=_detail_slug(pages),
                 form_slug=_slug_for(pages, "form"))
    body = _BODIES[entry["template"]](ctx, entry)
    # The dir attribute is computed outside the f-string expression: a backslash
    # inside an f-string expression part is a SyntaxError on Python < 3.12.
    dir_attr = ' dir="rtl"' if ctx["rtl"] else ""
    strings = {key: _t(ctx, key) for key in _TEXT}
    script = _LIVE_JS.replace("__T__", json.dumps(strings, ensure_ascii=False))
    return (
        f"<!DOCTYPE html>\n<html lang=\"{_esc(ctx['language'] or 'en')}\""
        f"{dir_attr}>\n<head>\n"
        f"<meta charset=\"utf-8\">\n"
        f"<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{_esc(_display_title(entry['title'], ctx))} · {_esc(ctx['site_name'])}</title>\n"
        f"<style>{_CSS}</style>\n</head>\n<body>\n"
        f"{_nav(ctx, pages, entry['slug'])}\n"
        f"<main>{body}</main>\n"
        f"<footer>© {_esc(ctx['site_name'])}</footer>\n"
        f"<script>{script}</script>\n</body>\n</html>\n")


def _nav(ctx: dict, pages: list[dict], current: str) -> str:
    """The site header. The current page's link carries the brand class."""
    links = []
    for page in pages:
        klass = "brand" if page["slug"] == current else ""
        attr = f' class="{klass}"' if klass else ""
        links.append(f'<a href="{_esc(page["slug"])}.html"{attr}>'
                     f'{_esc(_display_title(page["title"], ctx))}</a>')
    return "<header>" + "".join(links) + "</header>"


# ══════════════════════════════════════════════════════════════════════
#  The entry points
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
# asked for them. Skipped when the blueprint already produced its own, so a
# curated slug is never shadowed.
FLOOR_PAGES: tuple[tuple[str, dict, str], ...] = (
    ("login", {"name": "Login", "route": "/login",
               "purpose": "sign in"}, "auth"),
    ("admin", {"name": "Admin", "route": "/admin",
               "purpose": "admin dashboard", "template": "dashboard"}, "dashboard"),
)


def render_fallback_site(project) -> dict[str, str]:
    """
    The standard build's fallback frontend, as `{relative_path: html}`.

    The model was asked for real pages; when none arrived -- the owner's
    bundle shipped a `frontend/` that was only the API probe document -- the
    template pack stands in: a home page, one page per blueprint screen, and
    the login/admin floor. Same rendering path the quick build uses, zero
    model calls, so it essentially cannot fail.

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
