"""Fast Mode UI (FD): the fm payload contract, the preview iframe CSP, and
the two-column chat page's smoke tests.

The fm block is the page's single source of truth for mode, budgets and the
live-site state, so the tests pin it to config -- if a number ever starts
coming from anywhere else, these fail. The frame-ancestors tests pin the one
CSP relaxation the preview iframe is allowed (and only that one). The node
harness at the bottom executes the page's real script against a stub DOM and
walks the fake events a real pipeline will one day send.
"""
import json
import re
import shutil
import subprocess
import threading
import types

import pytest

from lazarus.core.config import FAST_MODE_DEFAULTS, Config


_CSRF_INPUT = re.compile(r'name="csrf_token" value="([^"]+)"')


def _csrf_of(client) -> str:
    page = client.get("/admin/login").get_data(as_text=True)
    found = _CSRF_INPUT.search(page)
    assert found, "login page rendered without a csrf_token field"
    return found.group(1)


def _login(client, username="ali", password="testpass123"):
    return client.post("/admin/login", data={
        "username": username,
        "password": password,
        "csrf_token": _csrf_of(client),
    })


@pytest.fixture
def app_ctx(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    cfg = Config()
    cfg.generated_password  # noqa: B018 -- mirrors test_web's setup shape
    cfg.complete_setup("ali", "testpass123")

    out = cfg.output_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(
        "<!DOCTYPE html><html><body>GENERATED SITE</body></html>", "utf-8")
    (out / "style.css").write_text("body{color:red}", "utf-8")

    from lazarus.web.app import create_app
    app = create_app()
    app.config.update(TESTING=True)
    app.config["OUTPUT_URL"] = "http://localhost:5200/"
    return app, cfg, "testpass123"


@pytest.fixture
def auth_client(app_ctx):
    app, _, _ = app_ctx
    c = app.test_client()
    r = _login(c)
    assert r.status_code == 302, f"login failed: {r.status_code}"
    c.csrf_token = _csrf_of(c)
    return c


# ═══════════════════════════ config: the single source ════════════════════

def test_config_has_fast_mode_defaults(tmp_path, monkeypatch):
    """A fresh install carries the spec's budgets, and only there."""
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    cfg = Config()
    fm = cfg.data["fast_mode"]
    assert fm["default_depth"] == "quick"
    assert fm["total_seconds"] == 2000
    assert fm["max_calls"] == 17
    assert set(fm["stage_budgets"]) >= {"proposal", "blueprint", "build",
                                        "install"}


def test_config_migration_fills_fast_mode(tmp_path, monkeypatch):
    """A config written before Fast Mode picks the block up on first load."""
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    base = tmp_path / ".lazarus"
    base.mkdir()
    old = {
        "username": "ali",
        "password_hash": Config.hash_password("whatever1"),
        "secret_key": "s" * 16,
        "api": {"url": "", "key": "", "model": ""},
        "models": [],
        "build_depth": "standard",
        "is_first_run": False,
    }
    (base / "config.json").write_text(json.dumps(old), "utf-8")
    cfg = Config()
    fm = cfg.data["fast_mode"]
    assert fm["total_seconds"] == FAST_MODE_DEFAULTS["total_seconds"]
    assert fm["stage_budgets"] == FAST_MODE_DEFAULTS["stage_budgets"]
    # The operator's own choice is untouched by the migration.
    assert cfg.data["build_depth"] == "standard"


# ═══════════════════════════ the fm payload contract ══════════════════════

def test_chat_history_ships_fm_block(app_ctx, auth_client):
    """The page's first request carries mode, budgets and site state."""
    _, cfg, _ = app_ctx
    fm = auth_client.get("/api/chat-history").get_json()["fm"]
    assert fm["mode"] == cfg.data["build_depth"]
    assert fm["budgets"] == cfg.data["fast_mode"]["stage_budgets"]
    assert fm["total_seconds"] == cfg.data["fast_mode"]["total_seconds"]
    assert fm["max_calls"] == cfg.data["fast_mode"]["max_calls"]
    assert fm["site"]["live"] is False
    assert fm["site"]["output_url"] == "http://localhost:5200/"
    assert fm["edits"] == []


def test_fm_numbers_follow_config_not_hardcode(app_ctx, auth_client):
    """Change the config, the page changes -- the no-hardcode rule, proven."""
    _, cfg, _ = app_ctx
    cfg.data["fast_mode"]["total_seconds"] = 1000
    cfg.data["fast_mode"]["max_calls"] = 9
    cfg.data["fast_mode"]["stage_budgets"]["blueprint"] = 60
    cfg.data["build_depth"] = "standard"
    cfg.save()
    fm = auth_client.get("/api/chat-history").get_json()["fm"]
    assert fm["total_seconds"] == 1000
    assert fm["max_calls"] == 9
    assert fm["budgets"]["blueprint"] == 60
    assert fm["mode"] == "standard"


def test_poll_payload_carries_fm(app_ctx, auth_client):
    """A running poll feeds the budgeted stage bar without a second request."""
    from lazarus.modules import jobs

    started = threading.Event()
    release = threading.Event()

    def work(job):
        started.set()
        release.wait(5)
        return {"response": "done", "status": "done", "files": []}

    job = jobs.registry.start("blueprint", work, label="blueprint")
    try:
        assert started.wait(5), "the job never started"
        data = auth_client.get(f"/api/build/{job.id}").get_json()
        assert data["status"] == "working"
        assert data["job_state"] == "running"
        assert data["kind"] == "blueprint"
        assert data["fm"]["mode"] in ("quick", "standard")
        assert data["fm"]["budgets"]["blueprint"] == 420
        assert data["fm"]["site"]["output_url"] == "http://localhost:5200/"
    finally:
        release.set()
        for _ in range(100):
            if job.state != jobs.RUNNING:
                break
            threading.Event().wait(0.05)


def test_fm_payload_reads_session_best_effort(app_ctx):
    """site/smoke/degraded/edits come from the session file when recorded --
    and read as empty before FC's edit loop exists, never raising."""
    from lazarus.web.app import FM_EDITS_MAX, _fm_payload

    _, cfg, _ = app_ctx

    class Live:
        state = "live"
        data = {"site_url": "http://localhost:5113/",
                "smoke": "GET / -> 200, 4120 bytes",
                "degraded": "سقف repair پر شد",
                "edits": ["تغییر"] * 20}

    p = _fm_payload(cfg, Live(), "http://localhost:5200/")
    assert p["site"]["live"] is True
    assert p["site"]["url"] == "http://localhost:5113/"
    assert p["smoke"] == "GET / -> 200, 4120 bytes"
    assert p["degraded"] == "سقف repair پر شد"
    # Twenty edits ship as the last twelve: a chip strip, not a wall.
    assert len(p["edits"]) == FM_EDITS_MAX

    # No session at all (fresh install, no project): honest empties.
    empty = _fm_payload(cfg, None, "")
    assert empty["site"]["live"] is False
    assert empty["site"]["url"] == ""
    assert empty["smoke"] == "" and empty["edits"] == []


def test_fm_payload_tolerates_junk_session_fields(app_ctx):
    """A malformed session file must not take the chat page down with it."""
    from lazarus.web.app import _fm_payload

    _, cfg, _ = app_ctx
    junk = types.SimpleNamespace(
        state="live",
        data={"site_url": 12345, "edits": "not-a-list",
              "smoke": {"not": "a string"}, "degraded": ["nope"]})
    p = _fm_payload(cfg, junk, "")
    assert p["site"]["url"] == ""  # a non-string url is no url
    assert p["edits"] == [] and p["smoke"] == "" and p["degraded"] == ""


# ═══════════════════════════ the preview iframe's CSP ═════════════════════

def test_output_csp_default_stays_unembeddable():
    """No ancestors passed -> the historical policy, byte for byte."""
    from lazarus.web.app import OUTPUT_CSP, output_csp

    assert output_csp() == OUTPUT_CSP
    assert "frame-ancestors 'none'" in output_csp()
    assert "frame-ancestors 'none'" in output_csp([])


def test_output_csp_opens_framing_only_for_named_origins():
    from lazarus.web.app import output_csp

    csp = output_csp(["http://localhost:5000", "http://127.0.0.1:5000"])
    assert ("frame-ancestors http://localhost:5000 "
            "http://127.0.0.1:5000") in csp
    assert "frame-ancestors 'none'" not in csp
    # Exactly one directive relaxes; the rest of the wall stands.
    assert "connect-src 'none'" in csp
    assert "form-action 'none'" in csp
    assert "script-src 'self' 'unsafe-inline'" in csp


def test_output_app_serves_frame_ancestors_header(app_ctx):
    """The header on generated HTML names the admin plane as embedder."""
    from lazarus.web.app import create_output_app

    _, cfg, _ = app_ctx
    out_app = create_output_app(
        cfg.output_dir, frame_ancestors=["http://localhost:5000"])
    out_app.config.update(TESTING=True)
    c = out_app.test_client()

    r = c.get("/preview/index.html")
    csp = r.headers["Content-Security-Policy"]
    assert "frame-ancestors http://localhost:5000" in csp
    # Non-HTML carries no CSP at all (as before).
    assert "Content-Security-Policy" not in c.get("/preview/style.css").headers


def test_output_app_without_ancestors_keeps_none(app_ctx):
    """Every caller that does not opt in keeps the un-embeddable policy."""
    from lazarus.web.app import create_output_app

    _, cfg, _ = app_ctx
    out_app = create_output_app(cfg.output_dir)
    out_app.config.update(TESTING=True)
    r = out_app.test_client().get("/preview/index.html")
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]


def test_admin_frame_origins():
    from lazarus.web.app import admin_frame_origins

    assert admin_frame_origins("127.0.0.1", 5000) == [
        "http://localhost:5000", "http://127.0.0.1:5000"]
    # No port (the output app started standalone) -> no grant at all.
    assert admin_frame_origins("127.0.0.1", 0) is None
    assert admin_frame_origins("127.0.0.1", None) is None
    # A concrete LAN host is named as itself; 0.0.0.0 is not an origin.
    origins = admin_frame_origins("192.168.1.5", 5000)
    assert "http://192.168.1.5:5000" in origins
    assert "http://localhost:5000" in origins
    assert not any("0.0.0.0" in o for o in admin_frame_origins("0.0.0.0", 5000))


# ═══════════════════════════ the page itself ══════════════════════════════

def test_chat_page_renders_two_column_shell(auth_client):
    """The AI Studio layout, the selector, the budget line, the panels."""
    page = auth_client.get("/admin/chat").get_data(as_text=True)
    for needle in ("fm-shell", "fm-chat-col", "fm-preview",
                   "fm-mode-pill", 'data-mode="quick"', 'data-mode="standard"',
                   "fmModePills", "stage-budget", "fmFrame",
                   "fmEditChips", "fmStatusStrip", "fm-mobile-tabs",
                   "setMode(", "fmRefresh("):
        assert needle in page, f"chat page lost {needle}"


def test_chat_page_ships_no_hardcoded_budget(auth_client):
    """The template must not bake spec numbers in -- they render from the
    fm block. The distinctive budget literals (420s blueprint, 960s install,
    180s proposal) must not appear outside comments; the poll interval's
    2000ms is not a budget, so the total ceiling is checked by its dynamic
    read instead."""
    page = auth_client.get("/admin/chat").get_data(as_text=True)
    script = _chat_script(page)
    body = re.sub(r"//[^\n]*", "", script)  # strip line comments first
    for literal in ("420", "960", "180"):
        assert not re.search(rf"\b{literal}\b", body), (
            f"budget literal {literal} is hardcoded in the page script")
    # The numbers the card shows must come from the fm block, read live:
    for field in ("total_seconds", "max_calls", "budgets"):
        assert field in body, f"script never reads fm.{field}"


def _chat_script(page: str) -> str:
    """The page's own script, distinguished from base.html's by its content."""
    scripts = re.findall(r"<script>(.*?)</script>", page, re.S)
    for body in scripts:
        if "const STAGES=" in body:
            return body
    raise AssertionError("chat script not found in the rendered page")


# ═══════════════════════════ the real script, executed ════════════════════

NODE_HARNESS = r"""
const fs = require('fs');
// A DOM just wide enough for the chat script: per-id singletons, generic
// element stubs, and nothing that could execute the page's logic for it.
function classList(){const s=new Set();return{
  add:c=>s.add(c),remove:c=>s.delete(c),
  toggle:(c,f)=>{if(f===undefined){s.has(c)?s.delete(c):s.add(c);}else if(f){s.add(c);}else{s.delete(c);}return s.has(c);},
  contains:c=>s.has(c)};}
function el(id){return{
  id,nodeType:1,style:{},dataset:{},children:[],textContent:'',className:'',removed:false,
  classList:classList(),
  appendChild(c){this.children.push(c);return c;},
  remove(){this.removed=true;},
  querySelector(){return el();},
  addEventListener(){}};}
const byId={};
global.document={
  getElementById:i=>(byId[i]=byId[i]||el(i)),
  createElement:()=>el(),
  querySelectorAll:()=>[],
  body:el('body')};
global.Node={ELEMENT_NODE:1};
global.window={open:u=>{global.__opened=u;}};
global.fetch=()=>Promise.reject(new Error('offline'));

eval(fs.readFileSync(process.argv[2],'utf8'));

const out=[];
function assert(cond,msg){out.push((cond?'ok  ':'FAIL ')+msg);if(!cond)process.exitCode=1;}

// 1. fm block with a live site: iframe takes the runtime url; the mode card
//    shows the three numbers; edit mode + chips + smoke line all react.
fmApply({mode:'quick',
         budgets:{proposal:180,blueprint:420,compile:90,build:90,install:960},
         total_seconds:2000,max_calls:17,
         site:{live:true,url:'http://localhost:5100/',
               output_url:'http://localhost:5200/'},
         smoke:'GET / -> 200',degraded:'',
         edits:['تیتر هیرو را عوض کن']});
const F=byId['fmFrame'],N=byId['fmModeNums'],I=byId['chatInput'],
      C=byId['fmChipsRow'],S=byId['fmStatusStrip'],B=byId['stageBudget'],
      E=byId['fmEmptyHint'];
assert(F.src==='http://localhost:5100/','iframe uses the live runtime url');
assert(N.textContent.indexOf('33')>=0,'mode card shows minutes from config');
assert(N.textContent.indexOf('17')>=0,'mode card shows the call ceiling');
assert(N.textContent.indexOf('قابل‌نمایش')>=0,'mode card names the scope');
assert(I.placeholder.indexOf('تغییر')>=0,'edit-mode placeholder when live');
assert(C.children.length===1,'edit chip rendered from fm.edits');
assert(S.textContent.indexOf('smoke')>=0,'status strip shows the smoke line');

// 2. The budgeted trio on a running install that is over budget: the three
//    numbers are time-honest, and being over is said outright.
updateStages('live',{job_state:'running',kind:'install',done:3,total:5,
                     now:'publishing',elapsed:1200});
assert(B.textContent.indexOf('16:00')>=0,'budget 960s renders as 16:00');
assert(B.textContent.indexOf('20:00')>=0,'elapsed 1200s renders as 20:00');
assert(B.textContent.indexOf('فراتر')>=0,'over budget said outright');
assert(byId['stageBar'].classList.contains('on')===true,'bar visible mid-run');

// 3. A fake pipeline event refreshes the preview (cache-busted).
const before=F.src;
fmOnJobFinished({event:'preview_ready'});
assert(F.src!==before&&F.src.indexOf('fm_refresh=')>0,
       'preview_ready refreshes the preview');
// 4. The conversation settling on live refreshes it too. The clock is
//    advanced explicitly: two refreshes in one real millisecond would
//    share a cache-buster and the assertion would lie for timing reasons.
let tick=Date.now();
const realNow=Date.now;
Date.now=()=>(tick+=1000);
const b2=F.src;
fmOnJobFinished({state:'live'});
Date.now=realNow;
assert(F.src!==b2,'state=live refreshes the preview');

// 5. The scope card is a real DOM card carrying the same numbers.
addScopeCard();
const M=byId['chatMessages'];
const msg=M.children[M.children.length-1];
const box=msg.children[1].children[0].children[0];
assert(box.className==='fm-scope-card','scope card is a distinct card');
assert(box.children[0].textContent.indexOf('Quick')>=0,
       'scope card names the mode');
assert(box.children[1].textContent.indexOf('17')>=0,
       'scope card carries the call ceiling');

// 6. A static-only install (no runtime yet) still previews, from output.
fmApply({mode:'quick',budgets:{},total_seconds:2000,max_calls:17,
         site:{live:false,url:'',output_url:'http://localhost:5200/'},
         smoke:'',degraded:'',edits:[]});
assert(F.src.indexOf('5200')>0,'static output origin previews when not live');

console.log(out.join('\n'));
if(process.exitCode)console.log('HARNESS FAILED');
else console.log('HARNESS OK');
"""


@pytest.mark.skipif(shutil.which("node") is None,
                    reason="node not installed on this runner")
def test_js_smoke_mode_card_and_preview_refresh(app_ctx, auth_client, tmp_path):
    """Run the page's actual script under node with a stub DOM and walk the
    fake events: live-site preview, budget trio, preview_ready refresh, the
    scope card, and the static fallback."""
    page = auth_client.get("/admin/chat").get_data(as_text=True)
    script_path = tmp_path / "chat_page_script.js"
    script_path.write_text(_chat_script(page), "utf-8")
    harness_path = tmp_path / "fm_harness.js"
    harness_path.write_text(NODE_HARNESS, "utf-8")

    finished = subprocess.run(
        ["node", str(harness_path), str(script_path)],
        capture_output=True, text=True, timeout=60)
    assert finished.returncode == 0, (
        f"js harness failed:\n{finished.stdout}\n{finished.stderr}")
    assert "FAIL" not in finished.stdout
    assert "HARNESS OK" in finished.stdout
