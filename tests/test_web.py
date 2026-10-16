"""Web tests: preview route, auth gating, path traversal, rate limit."""
import re

import pytest

from lazarus.core.config import Config


_CSRF_INPUT = re.compile(r'name="csrf_token" value="([^"]+)"')


def _csrf_of(client) -> str:
    """Mint the session's CSRF token by rendering any form-bearing page.

    The token lives in the session and is injected into every template, so a
    GET is enough to create it; the POST that follows must carry it back or
    csrf_protect rejects the request with 400 before the route even runs.
    """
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


def _post_json(client, path, payload):
    """An authenticated JSON POST, carrying the session's CSRF header.

    This is the test-suite twin of the fetch wrapper in base.html, which adds
    X-CSRF-Token to every state-changing call it makes.
    """
    return client.post(path, json=payload,
                       headers={"X-CSRF-Token": client.csrf_token})


@pytest.fixture
def app_ctx(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    cfg = Config()
    password = cfg.generated_password
    cfg.complete_setup("ali", "testpass123")

    out = cfg.output_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(
        "<!DOCTYPE html><html><body>GENERATED SITE</body></html>", "utf-8")
    (out / "style.css").write_text("body{color:red}", "utf-8")

    # A secret sitting outside the output dir — traversal must not reach it.
    (tmp_path / "secret.html").write_text("TOP SECRET", "utf-8")

    from lazarus.web.app import create_app
    app = create_app()
    app.config.update(TESTING=True)
    # As if __main__ had started the output app at boot (T1.2): admin links
    # point at the generated site's own origin.
    app.config["OUTPUT_URL"] = "http://localhost:5200/"
    return app, cfg, password


@pytest.fixture
def client(app_ctx):
    app, _, _ = app_ctx
    return app.test_client()


@pytest.fixture
def output_client(app_ctx):
    """The generated site's own origin (T1.2): static output, nothing else."""
    from lazarus.web.app import create_output_app
    _, cfg, _ = app_ctx
    output_app = create_output_app(cfg.output_dir)
    output_app.config.update(TESTING=True)
    return output_app.test_client()


@pytest.fixture
def auth_client(app_ctx):
    app, _, _ = app_ctx
    c = app.test_client()
    r = _login(c)
    assert r.status_code == 302, f"login failed: {r.status_code}"
    # The token lives in the session, so re-rendering any page hands the same
    # one back; stash it for the JSON posts below.
    c.csrf_token = _csrf_of(c)
    return c


# ===== the reported bug =====

def test_preview_route_exists(output_client):
    """Regression: admin linked to /preview/... which had no route -> Not found."""
    r = output_client.get("/preview/index.html")
    assert r.status_code == 200
    assert b"GENERATED SITE" in r.data


def test_admin_view_link_actually_resolves(auth_client, output_client):
    """The admin link points at the output origin and the file exists there."""
    page = auth_client.get("/admin").get_data(as_text=True)
    assert "http://localhost:5200/preview/index.html" in page
    assert output_client.get("/preview/index.html").status_code == 200


def test_preview_serves_css_with_right_type(output_client):
    r = output_client.get("/preview/style.css")
    assert r.status_code == 200
    assert "text/css" in r.headers["Content-Type"]


def test_preview_missing_file_404(output_client):
    assert output_client.get("/preview/nope.html").status_code == 404


# ===== the trust boundary (T1.2) =====

def test_admin_origin_never_serves_generated_files(client):
    """The admin app has no output catch-all: generated files live elsewhere."""
    assert client.get("/index.html").status_code == 404
    assert client.get("/style.css").status_code == 404


def test_admin_root_renders_landing_not_generated_site(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"GENERATED SITE" not in r.data


def test_preview_route_redirects_to_the_output_origin(client):
    """Old links survive as a redirect; the file is never served from here."""
    r = client.get("/preview/index.html")
    assert r.status_code == 302
    assert r.headers["Location"].startswith("http://localhost:5200/")


def test_output_app_html_carries_a_network_free_csp(output_client):
    """A generated page may run its own scripts, but must reach nothing."""
    csp = output_client.get("/preview/index.html").headers["Content-Security-Policy"]
    assert "connect-src 'none'" in csp
    assert "form-action 'none'" in csp
    assert "frame-ancestors 'none'" in csp


# ===== path traversal =====

@pytest.mark.parametrize("attack", [
    "../secret.html",
    "../../secret.html",
    "..%2f..%2fsecret.html",
    "foo/../../secret.html",
])
def test_traversal_blocked(output_client, attack):
    for prefix in ("/preview/", "/"):
        r = output_client.get(prefix + attack)
        assert r.status_code == 404, f"{prefix}{attack} leaked"
        assert b"TOP SECRET" not in r.data


def test_disallowed_extension_blocked(client, output_client):
    assert client.get("/../.lazarus/config.json").status_code == 404
    assert output_client.get("/preview/anything.exe").status_code == 404


# ===== auth =====

@pytest.mark.parametrize("path", [
    "/admin", "/admin/chat", "/admin/settings", "/admin/settings/api",
])
def test_admin_pages_require_login(client, path):
    r = client.get(path)
    assert r.status_code == 302
    assert "/admin/login" in r.headers["Location"]


@pytest.mark.parametrize("path", [
    "/api/chat", "/api/save-password", "/api/save-api", "/api/add-model",
])
def test_api_post_requires_login(client, path):
    assert client.post(path, json={}).status_code == 401


def test_api_get_requires_login(client):
    assert client.get("/api/chat-history").status_code == 401
    assert client.get("/api/models-list").status_code == 401


def test_login_with_wrong_password_fails(client):
    r = client.get("/admin")
    assert r.status_code == 302
    r = _login(client, password="nope")
    assert r.status_code == 200
    assert client.get("/admin").status_code == 302


def test_logout_clears_session(auth_client):
    """Sign-out is a POST with the CSRF token now (T5.2)."""
    assert auth_client.get("/admin").status_code == 200
    r = auth_client.post("/logout", data={"csrf_token": auth_client.csrf_token})
    assert r.status_code == 302
    assert auth_client.get("/admin").status_code == 302


def test_logout_refuses_get_and_bare_post(auth_client):
    """A GET link used to log the admin out. GET must never clear the
    session now, and a POST without the token is 400."""
    assert auth_client.get("/admin").status_code == 200
    auth_client.get("/logout")                           # whatever it answers
    assert auth_client.get("/admin").status_code == 200  # session survived
    assert auth_client.post("/logout").status_code == 400
    assert auth_client.get("/admin").status_code == 200  # still survived


def test_login_rate_limited(client):
    # One token is reused for all attempts: csrf_protect runs before the
    # throttle, so a fresh token per attempt would test the limiter, not the
    # limiter under a real browser session that mints the token once.
    token = _csrf_of(client)
    codes = [client.post("/admin/login",
                         data={"username": "ali", "password": "bad",
                               "csrf_token": token}).status_code
             for _ in range(12)]
    assert 429 in codes


# ===== secret leakage =====

def test_admin_page_leaks_no_secrets(auth_client, app_ctx):
    _, cfg, _ = app_ctx
    cfg.data["api"]["key"] = "sk-super-secret-key"
    cfg.add_model("provider-b", "https://b.example/v1", "sk-saved-model-key")
    cfg.save()
    for path in ("/admin", "/admin/settings", "/admin/chat",
                 "/admin/settings/api"):
        body = auth_client.get(path).get_data(as_text=True)
        assert cfg.data["password_hash"] not in body
        assert cfg.data["secret_key"] not in body
        assert "sk-super-secret-key" not in body
        assert "sk-saved-model-key" not in body


def test_models_list_never_ships_keys(auth_client, app_ctx):
    """The list the Saved Models page renders is redacted, index-addressable."""
    _, cfg, _ = app_ctx
    cfg.add_model("provider-b", "https://b.example/v1", "sk-saved-model-key")
    data = auth_client.get("/api/models-list").get_json()
    assert data["models"][0]["name"] == "provider-b"
    assert "key" not in data["models"][0]


# ===== T1.6: the Active Model card tells the truth =====

def test_active_model_card_shows_the_active_provider(auth_client, app_ctx):
    """
    The card used to show models[0] -- the first SAVED entry -- instead of
    config.api, so the page named a provider the chat never spends (zone-4
    crosscheck C1). Now it is rendered server-side from config.api.
    """
    _, cfg, _ = app_ctx
    cfg.add_model("first-saved", "https://first.example/v1", "sk-1")
    cfg.data["api"]["url"] = "https://active.example/v1"
    cfg.data["api"]["model"] = "active-model-id"
    cfg.save()
    page = auth_client.get("/admin/settings/api").get_data(as_text=True)
    card = page.split("CURRENT MODEL", 1)[1].split("Saved Models", 1)[0]
    assert "active-model-id" in card
    assert "https://active.example/v1" in card
    assert "first-saved" not in card
    assert "Loading..." not in page


def test_active_model_card_without_a_configured_model(auth_client, app_ctx):
    _, cfg, _ = app_ctx
    cfg.data["api"]["model"] = ""
    cfg.save()
    page = auth_client.get("/admin/settings/api").get_data(as_text=True)
    assert "No model configured" in page
    assert "Loading..." not in page


def test_use_saved_model_activates_its_own_key(auth_client, app_ctx):
    """
    Regression: the page could not send a key (models-list is redacted), so
    "Use" activated url+model while the OLD active key stayed put -- a provider
    silently paired with a credential that was never its own. The index is the
    contract now: the server copies the whole entry.
    """
    _, cfg, _ = app_ctx
    cfg.data["api"].update(url="https://a.example/v1", key="sk-active-key",
                           model="model-a")
    cfg.add_model("provider-b", "https://b.example/v1", "sk-b-key")
    cfg.save()

    r = _post_json(auth_client, "/api/save-api", {"model_index": 0})
    assert r.status_code == 200
    fresh = cfg.__class__()
    assert fresh.data["api"]["url"] == "https://b.example/v1"
    assert fresh.data["api"]["key"] == "sk-b-key"
    assert fresh.data["api"]["model"] == "provider-b"


def test_use_saved_model_with_bad_index_is_rejected(auth_client, app_ctx):
    _, cfg, _ = app_ctx
    cfg.data["api"].update(url="https://a.example/v1", key="sk-active-key",
                           model="model-a")
    cfg.save()
    r = _post_json(auth_client, "/api/save-api", {"model_index": 7})
    assert r.status_code == 200
    fresh = cfg.__class__()
    assert fresh.data["api"]["key"] == "sk-active-key"   # nothing changed


def test_test_saved_model_uses_its_own_key(auth_client, app_ctx, monkeypatch):
    """Testing a saved entry asks the saved URL with the saved key."""
    _, cfg, _ = app_ctx
    cfg.data["api"].update(url="https://a.example/v1", key="sk-active-key",
                           model="model-a")
    cfg.add_model("provider-b", "https://b.example/v1", "sk-b-key")
    cfg.save()

    import lazarus.web.app as web_app

    seen = {}

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {"choices": [{"message": {"content": "ok"}}]}

    def fake_post(url, headers=None, json=None, **kw):
        seen["url"] = url
        seen["auth"] = (headers or {}).get("Authorization")
        return FakeResponse()

    monkeypatch.setattr(web_app.requests, "post", fake_post)
    r = _post_json(auth_client, "/api/test-model", {"model_index": 0})
    assert r.get_json()["ok"] is True
    assert seen["url"] == "https://b.example/v1/chat/completions"
    assert seen["auth"] == "Bearer sk-b-key"


def test_secret_key_not_hardcoded(app_ctx):
    app, cfg, _ = app_ctx
    assert app.secret_key == cfg.data["secret_key"]
    assert app.secret_key != "42f161997178fe6461f6c1f9adff5571"


# ===== version =====

def test_pages_show_the_real_version(auth_client):
    """The version box tracks lazarus.__version__ rather than a typed literal.

    This is the check a hardcoded number could not survive: it asserts the
    rendered page contains the *current* version, so pinning a literal in the
    template breaks the test on the next release instead of quietly showing a
    stale number to whoever opens /admin.

    Only /admin is checked. `/` serves the generated site when one exists, so
    it renders no template and asserting on it would test the fixture.
    """
    from lazarus import __version__

    assert f"v{__version__}" in auth_client.get("/admin").get_data(as_text=True)


def test_no_template_hardcodes_a_version():
    """No template may carry a literal vN.N of its own."""
    import re
    from pathlib import Path

    import lazarus.web as web

    templates = Path(web.__file__).parent / "templates"
    offenders = [
        f"{path.name}:{line}"
        for path in sorted(templates.glob("*.html"))
        for line in re.findall(r"v\d+\.\d+(?:\.\d+)?", path.read_text("utf-8"))
    ]
    assert offenders == [], f"hardcoded version(s): {offenders}"


def test_no_template_shows_theater_or_fabricated_commands():
    """
    Two honesty regressions, pinned:
    * a 2.5s fake "Security check" spinner that gated the login button while
      performing no check (the real protections are all server-side);
    * typing animations advertising CLI commands that do not exist
      ("build \\"landing page\\"", "deploy --instant", "curl -X POST /api/build").
      A UI that invents features trains the user to distrust every page.
    """
    from pathlib import Path

    import lazarus.web as web

    templates = Path(web.__file__).parent / "templates"
    for path in sorted(templates.glob("*.html")):
        text = path.read_text("utf-8")
        assert "Security check passed" not in text, path.name
        assert "deploy --instant" not in text, path.name
        assert "build \\" not in text or "landing page" not in text, path.name


def test_admin_activity_says_only_what_is_known(auth_client):
    """The activity list may not claim events with times it invented."""
    page = auth_client.get("/admin").get_data(as_text=True)
    assert "just now" not in page
    assert "Signed in as" in page


def _load_pyproject():
    """Parse pyproject.toml with the stdlib parser (tomli on Python < 3.11)."""
    try:
        import tomllib
    except ModuleNotFoundError:  # Python 3.10 -- official backport, see dev extras
        import tomli as tomllib
    return tomllib


def test_packaged_version_matches_the_module():
    """pyproject declares the version dynamically, so it cannot drift."""
    tomllib = _load_pyproject()
    from pathlib import Path

    import lazarus

    root = Path(lazarus.__file__).resolve().parents[2]
    data = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))
    project = data["project"]
    assert "version" not in project, "a static version would shadow the dynamic one"
    assert "version" in project.get("dynamic", [])
    assert data["tool"]["setuptools"]["dynamic"]["version"] == {
        "attr": "lazarus.__version__"}
    assert lazarus.__version__


def test_tomli_backport_is_pinned_for_python_310():
    """Regression lock for the 3.10 CI matrix (#50): removing the conditional
    tomli pin from the dev extras would re-break `import tomllib` fallbacks
    on the lowest supported interpreter, silently, on every machine >= 3.11."""
    tomllib = _load_pyproject()
    from pathlib import Path

    import lazarus

    root = Path(lazarus.__file__).resolve().parents[2]
    data = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))
    dev = data["project"]["optional-dependencies"]["dev"]
    pins = [d for d in dev if "tomli" in d and 'python_version < "3.11"' in d]
    assert pins, "dev extras lost the tomli backport pin -- 3.10 suite breaks again"


# ===== chat guard =====

def test_chat_without_api_configured_returns_message(auth_client):
    r = _post_json(auth_client, "/api/chat", {"message": "یه سایت بساز"})
    assert r.status_code == 200
    assert r.get_json()["status"] == "error"


def test_chat_empty_message(auth_client):
    assert _post_json(auth_client, "/api/chat", {"message": "  "}).status_code == 400


# ===== public site =====

def test_root_serves_generated_site(output_client):
    r = output_client.get("/")
    assert r.status_code == 200
    assert b"GENERATED SITE" in r.data


# ═══════════════════════════════════════════════════════════════════
#  The key never travels to a URL the config does not vouch for (T1.2)
# ═══════════════════════════════════════════════════════════════════

class _FakeResp:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload


def _never_leaves(*args, **kwargs):
    raise AssertionError("the request must never leave the machine")


def test_fetch_models_refuses_plain_http_to_a_remote_host(auth_client,
                                                           monkeypatch):
    monkeypatch.setattr("lazarus.web.app.requests.get", _never_leaves)
    r = _post_json(auth_client, "/api/fetch-models",
                   {"api_url": "http://attacker.example/v1",
                    "api_key": "sk-x"})
    assert "کلید" in r.get_json()["error"]


def test_fetch_models_allows_https(auth_client, monkeypatch):
    seen = {}
    monkeypatch.setattr("lazarus.web.app._host_resolves_public",
                        lambda host: True)

    def fake_get(url, headers=None, **kw):
        seen["url"], seen["auth"] = url, (headers or {}).get("Authorization")
        return _FakeResp({"data": [{"id": "m2"}, {"id": "m1"}]})

    monkeypatch.setattr("lazarus.web.app.requests.get", fake_get)
    r = _post_json(auth_client, "/api/fetch-models",
                   {"api_url": "https://api.example.com/v1",
                    "api_key": "sk-x"})
    assert r.get_json()["models"] == ["m1", "m2"]
    assert seen["auth"] == "Bearer sk-x"


def test_fetch_models_allows_loopback_http(auth_client, monkeypatch):
    monkeypatch.setattr("lazarus.web.app.requests.get",
                        lambda *a, **kw: _FakeResp({"data": []}))
    r = _post_json(auth_client, "/api/fetch-models",
                   {"api_url": "http://127.0.0.1:1234/v1",
                    "api_key": "sk-x"})
    assert r.get_json()["models"] == []


def test_fetch_models_respects_the_allowlist(auth_client, app_ctx,
                                              monkeypatch):
    _, cfg, _ = app_ctx
    cfg.data["api_url_allowlist"] = ["api.openai.com"]
    cfg.save()
    monkeypatch.setattr("lazarus.web.app._host_resolves_public",
                        lambda host: False)  # not reached: allowlist refuses
    monkeypatch.setattr("lazarus.web.app.requests.get", _never_leaves)
    r = _post_json(auth_client, "/api/fetch-models",
                   {"api_url": "https://attacker.example/v1",
                    "api_key": "sk-x"})
    assert "api_url_allowlist" in r.get_json()["error"]


def test_test_model_refuses_the_active_key_to_a_remote_http_url(
        auth_client, app_ctx, monkeypatch):
    """The proven exfil: empty api_key used to fall back to the active one."""
    _, cfg, _ = app_ctx
    cfg.data["api"]["key"] = "sk-active"
    cfg.save()
    monkeypatch.setattr("lazarus.web.app.requests.post", _never_leaves)
    r = _post_json(auth_client, "/api/test-model",
                   {"api_url": "http://attacker.example/v1",
                    "api_key": ""})
    body = r.get_json()
    assert body["ok"] is False
    assert "کلید" in body["error"]


def test_test_model_allows_https(auth_client, monkeypatch):
    monkeypatch.setattr("lazarus.web.app._host_resolves_public",
                        lambda host: True)
    monkeypatch.setattr(
        "lazarus.web.app.requests.post",
        lambda *a, **kw: _FakeResp(
            {"choices": [{"message": {"content": "ok"}}]}))
    r = _post_json(auth_client, "/api/test-model",
                   {"api_url": "https://api.example.com/v1",
                    "api_key": "sk-x"})
    assert r.get_json()["ok"] is True


def test_saved_model_test_is_guarded_too(auth_client, app_ctx, monkeypatch):
    """model_index resolves the saved entry's own url+key: the same rule."""
    _, cfg, _ = app_ctx
    cfg.add_model("box-lan", "http://box.lan/v1", "sk-saved")
    monkeypatch.setattr("lazarus.web.app.requests.post", _never_leaves)
    r = _post_json(auth_client, "/api/test-model", {"model_index": 0})
    assert r.get_json()["ok"] is False
    assert "کلید" in r.get_json()["error"]


# ═══════════════════════════════════════════════════════════════════════
#  State hygiene (T5.5): bounded buckets, honest sweeps
# ═══════════════════════════════════════════════════════════════════════

def test_token_bucket_is_bounded():
    """3000 probed IPs used to mean 3000 live buckets that were never freed."""
    from lazarus.web.app import TokenBucket

    bucket = TokenBucket(rate=1000.0, capacity=10, maxlen=100)
    for i in range(150):
        bucket.allow(f"ip-{i}")
    assert len(bucket._buckets) <= 100
    assert bucket.allow("ip-0") is True   # still works: a seen key refills


def test_finished_job_pool_is_pruned():
    """_prune ran only in start(); an idle process never shrank its pool."""
    import time

    from lazarus.modules import jobs as jobs_mod

    registry = jobs_mod.Registry()
    for i in range(jobs_mod._KEEP_FINISHED + 4):
        registry.start(f"kind-{i}", lambda job: "ok")
        while registry.active() is not None:
            time.sleep(0.01)
    assert len(registry.finished()) <= jobs_mod._KEEP_FINISHED


def test_sweep_records_no_empty_lines(auth_client):
    """A reply-less job must not become an empty line in the transcript."""
    _finish("blueprint", {"status": "done", "files": [], "response": ""})
    auth_client.get("/api/chat-history")
    history = auth_client.get("/api/chat-history").get_json()["history"]
    assert not any(m["role"] == "assistant" and m["content"] == ""
                   for m in history)


# ═══════════════════════════════════════════════════════════════════════
#  The stage indicator, and replies that finish while nobody is looking
# ═══════════════════════════════════════════════════════════════════════

def _finish(kind, payload=None, boom=None, *, done=3, total=3):
    """Run a job to completion on the process registry and hand it back."""
    import time

    from lazarus.modules import jobs

    def work(job):
        job.plan(total)
        job.at(done, "working")
        if boom:
            raise RuntimeError(boom)
        return payload

    job = jobs.registry.start(kind, work, label=kind)
    for _ in range(300):
        if jobs.registry.get(job.id).state != "running":
            break
        time.sleep(0.02)
    assert jobs.registry.get(job.id).state != "running", "job never finished"
    return job


def test_chat_history_carries_state_and_running_job(auth_client):
    """The page draws its stage bar from this, so both fields have to be here."""
    data = auth_client.get("/api/chat-history").get_json()
    assert set(data) >= {"history", "state", "job"}
    assert data["state"] == "idle"
    assert data["job"] == ""


def test_every_session_state_is_a_step_on_the_bar(auth_client):
    """
    The bar maps states to steps by name. A state the map does not know reads
    as "nothing finished", so the two lists are checked against each other
    rather than trusted to stay in step by hand.
    """
    from lazarus.modules import session as chat

    page = auth_client.get("/admin/chat").get_data(as_text=True)
    for state in (chat.PROPOSAL_REVIEW, chat.BLUEPRINT_REVIEW,
                  chat.PROGRAM_REVIEW, chat.BUILT, chat.LIVE):
        assert f"{state}:" in page, f"the stage bar has no step for {state}"


def test_running_poll_reports_the_conversation_state(auth_client):
    """
    Mid-build the bar still has to know which steps are behind it. Without the
    conversation's state on every poll, the finished steps blank out for the
    fifteen minutes a blueprint runs and come back only when it ends.
    """
    job = _finish("blueprint", {"status": "done", "files": [],
                                "response": "ok", "state": "blueprint_review"},
                  done=10, total=10)
    data = auth_client.get(f"/api/build/{job.id}").get_json()
    assert data["state"] == "blueprint_review"
    assert data["done"] == data["total"] == 10


def test_failed_poll_still_reports_a_state(auth_client):
    """A stage that died must not take the whole bar down with it."""
    import json

    job = _finish("blueprint", boom="quota exhausted")
    data = auth_client.get(f"/api/build/{job.id}").get_json()
    assert data["status"] == "error"
    assert data["state"] == "idle"          # the session never moved
    # WEBCLI-04: the raw message stays in memory and the log; the page gets
    # the catalog sentence plus the correlation id.
    assert "quota exhausted" not in json.dumps(data, ensure_ascii=False)
    assert "خطای غیرمنتظره" in data["response"]
    assert job.id in data["response"]


def test_reply_survives_a_browser_that_stopped_polling(auth_client):
    """
    The reported symptom: a stage finishes, the tab was closed, and the
    transcript ends on a bare progress line with the reply gone.
    """
    _finish("blueprint", {"status": "done", "files": [],
                          "response": "نقشهٔ فنی آماده شد"})
    history = auth_client.get("/api/chat-history").get_json()["history"]
    assert any("نقشهٔ فنی آماده شد" in m["content"] for m in history)


def test_swept_reply_is_recorded_exactly_once(auth_client):
    """The sweep must not re-add what a poll already collected."""
    job = _finish("blueprint", {"status": "done", "files": [],
                                "response": "READY-ONCE"})
    auth_client.get(f"/api/build/{job.id}")    # poll collects it
    auth_client.get(f"/api/build/{job.id}")    # a late duplicate poll
    auth_client.get("/api/chat-history")       # reload -> sweep
    history = auth_client.get("/api/chat-history").get_json()["history"]
    assert sum(1 for m in history if m["content"] == "READY-ONCE") == 1


def test_swept_reply_lands_before_the_next_message(auth_client):
    """A recovered reply belongs where it happened, not after the next turn."""
    _finish("blueprint", {"status": "done", "files": [],
                          "response": "BLUEPRINT-DONE"})
    _post_json(auth_client, "/api/chat", {"message": "سلام"})
    texts = [m["content"]
             for m in auth_client.get("/api/chat-history").get_json()["history"]]
    assert texts.index("BLUEPRINT-DONE") < texts.index("سلام")


# ═══════════════════════════════════════════════════════════════════════
#  The stop button
# ═══════════════════════════════════════════════════════════════════════

def test_stop_reaches_the_running_job(auth_client):
    """
    Regression: Session.stop and Job.request_stop existed and were checked
    inside every stage, but no route could reach them -- a fifteen-minute
    blueprint ran to the end no matter what the user did.
    """
    import threading
    import time

    from lazarus.modules import jobs

    release = threading.Event()

    def work(job):
        job.plan(50)
        job.at(2, "grinding")
        release.wait(timeout=10)          # the safe point this job waits at
        return {"status": "done", "files": [], "response": "finished"}

    job = jobs.registry.start("blueprint", work, label="blueprint")
    time.sleep(0.2)                       # let the worker reach its safe point

    r = _post_json(auth_client, "/api/stop", {})
    assert r.status_code == 200
    assert r.get_json()["status"] == "working"   # stop was requested, not done

    release.set()
    for _ in range(300):
        if jobs.registry.get(job.id).state != "running":
            break
        time.sleep(0.02)
    assert jobs.registry.get(job.id).state == "stopped"


def test_stop_with_nothing_running_says_so(auth_client):
    """The button is safe to press twice; the answer is a message, not a 500."""
    r = _post_json(auth_client, "/api/stop", {})
    assert r.status_code == 200
    assert r.get_json()["status"] != "error"


def test_stop_requires_login(client):
    assert client.post("/api/stop", json={}).status_code == 401


# ═══════════════════════════════════════════════════════════════════════
#  Auth hardening (T5.2): guard lock, timing, framing
# ═══════════════════════════════════════════════════════════════════════

def test_x_frame_options_on_every_response(client):
    for path in ("/", "/admin/login", "/nope-not-here"):
        assert client.get(path).headers["X-Frame-Options"] == "DENY"


def test_login_guard_survives_concurrent_records(tmp_path):
    """threaded=True meant two logins could read-modify-write the table."""
    import threading

    from lazarus.web.app import LoginGuard

    guard = LoginGuard(path=tmp_path / "guard.json")

    def hammer():
        for _ in range(20):
            guard.record("1.2.3.4")

    threads = [threading.Thread(target=hammer) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(guard._attempts["1.2.3.4"]) == 160   # no lost updates


def test_wrong_username_still_costs_a_pbkdf2(tmp_path, monkeypatch):
    """A timing tell used to answer 'is this the username?' for free."""
    import lazarus.core.config as config_module
    from lazarus.core.config import Config

    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    cfg = Config()
    calls = []
    real = config_module.hashlib.pbkdf2_hmac

    def counting(*a, **kw):
        calls.append(1)
        return real(*a, **kw)

    monkeypatch.setattr(config_module.hashlib, "pbkdf2_hmac", counting)
    assert cfg.login("wrong-user", "whatever123") is False
    assert calls, "a wrong username must still burn one PBKDF2"

#  The error catalog (T5.4): bounded messages, tracebacks stay server-side
# ═══════════════════════════════════════════════════════════════════════

def test_chat_failure_names_no_raw_exception(auth_client, monkeypatch):
    """A session explosion used to ship str(e): paths, prompts, all of it."""
    from lazarus.modules import session as chat_session

    def boom(self, msg):
        raise RuntimeError(f"secret at /home/ali/.lazarus exploded: {msg}")

    monkeypatch.setattr(chat_session.Session, "handle", boom)
    r = _post_json(auth_client, "/api/chat", {"message": "سلام"})
    body = r.get_json()
    assert r.status_code == 500
    assert body["status"] == "error"
    assert "/home/ali" not in body["response"]
    assert "RuntimeError" not in body["response"]


def test_aierror_is_translated_honestly(auth_client, monkeypatch):
    from lazarus.engine.lib import AIError
    from lazarus.modules import session as chat_session

    def boom(self, msg):
        raise AIError("no usable reply")

    monkeypatch.setattr(chat_session.Session, "handle", boom)
    body = _post_json(auth_client, "/api/chat", {"message": "سلام"}).get_json()
    assert "سرویس هوش مصنوعی" in body["error"]
    assert "no usable reply" not in body["error"]


def test_execution_error_is_translated_honestly(auth_client, monkeypatch):
    """T5.4 names three known classes; ExecutionError is one of them."""
    from lazarus.modules.executor import ExecutionError
    from lazarus.modules import session as chat_session

    def boom(self, msg):
        raise ExecutionError("NameError: boom at /home/ali/.lazarus/app.py")

    monkeypatch.setattr(chat_session.Session, "handle", boom)
    body = _post_json(auth_client, "/api/chat", {"message": "سلام"}).get_json()
    assert "اجرای کد تولیدشده" in body["error"]
    assert "/home/ali" not in body["error"]
    assert "NameError" not in body["error"]


def test_compile_error_is_translated_honestly(auth_client, monkeypatch):
    """T5.4 names three known classes; CompileError is one of them."""
    from lazarus.engine.compiler_engine import CompileError
    from lazarus.modules import session as chat_session

    def boom(self, msg):
        raise CompileError("unknown opcode EMIT_X at /tmp/program.json")

    monkeypatch.setattr(chat_session.Session, "handle", boom)
    body = _post_json(auth_client, "/api/chat", {"message": "سلام"}).get_json()
    assert "برنامهٔ تولیدشده" in body["error"]
    assert "/tmp/program.json" not in body["error"]
    assert "EMIT_X" not in body["error"]


def test_fetch_models_translates_network_errors(auth_client, monkeypatch):
    import requests

    monkeypatch.setattr("lazarus.web.app._host_resolves_public",
                        lambda host: True)

    def refuse(*a, **kw):
        raise requests.exceptions.ConnectionError("refused to 10.0.0.1")

    monkeypatch.setattr("lazarus.web.app.requests.get", refuse)
    body = _post_json(auth_client, "/api/fetch-models",
                      {"api_url": "https://api.example.com/v1",
                       "api_key": "sk"}).get_json()
    assert "اتصال" in body["error"]
    assert "10.0.0.1" not in body["error"]


def test_job_error_string_is_translated_not_passed_through(auth_client, app_ctx):
    """WEBCLI-04: a long raw error is catalogued, never truncated raw.

    The old contract capped the string to a sentence; the audit showed the
    sentence itself could quote a config path or an API key. The catalog
    line plus the correlation id replace it wholesale.
    """
    job = _finish("blueprint", boom="x" * 400)
    data = auth_client.get(f"/api/build/{job.id}").get_json()
    assert "x" * 50 not in data["response"]
    assert "خطای غیرمنتظره" in data["response"]
    assert job.id in data["error"]


def test_unhandled_500_answers_json_and_logs(client, app_ctx):
    """The handler is the last line of defence; the traceback stays in the log."""
    import logging

    app, _, _ = app_ctx
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.route("/api/boom")
    def boom():
        raise RuntimeError("raw internal detail")

    records: list[logging.LogRecord] = []
    handler = logging.Handler()
    handler.emit = records.append
    app.logger.addHandler(handler)

    r = client.get("/api/boom")
    assert r.status_code == 500
    body = r.get_json()
    assert "خطای داخلی سرور" in body["error"]
    assert "raw internal detail" not in body["error"]
    assert records  # the traceback reached the server logger


def test_unhandled_500_renders_an_honest_html_page(client, app_ctx):
    app, _, _ = app_ctx
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.route("/boom-page")
    def boom_page():
        raise RuntimeError("nope")

    r = client.get("/boom-page")
    assert r.status_code == 500
    assert "خطای داخلی سرور" in r.get_data(as_text=True)
