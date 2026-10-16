"""Web security regression locks (T1.5 / C1-5, issue #11).

The four negative tests whose absence let a *full deletion* of `csrf_protect`
keep the whole suite green (mutation-proven in zone-4-crosscheck), plus first
behavioural coverage for the five routes that had none. Every lock here must
fail the moment its defence is removed -- that is the point of the file.

Locks:
  1. an authenticated POST with no/invalid CSRF token is 400
  2. the session cookie ships HttpOnly + SameSite=Lax on the wire
  3. the 11th chat message inside the burst window is 429
  4. the active API key never travels to an attacker-chosen URL
     (live since WEBCLI-01 landed: the route refuses before any HTTP call;
     the stale non-strict marker that kept it fail-open is gone -- audit
     TDC-01 -- and the global marker ban is enforced by tests/test_qa_gates.py)

Coverage: /api/save-depth /api/stats /api/fetch-models /api/remove-model
/api/save-username -- happy path, one rejection each, and 401 for anonymous.
"""
from lazarus.core.config import Config

# The helpers and fixtures are the suite's shared web harness: minting the
# CSRF token, logging in, and JSON posts that carry the session's header.
from test_web import (_csrf_of, _login, _post_json,
                      app_ctx, auth_client, client)  # noqa: F401

import lazarus.web.app as web_app


class _FakeResponse:
    """Minimal requests.Response stand-in for the two outbound routes."""

    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload


# ===== lock 1: CSRF rejection (mutation: delete csrf_protect -> red) =====

def test_authenticated_post_without_csrf_token_rejected(auth_client):
    """A logged-in POST with no token anywhere is 400, never silent success."""
    r = auth_client.post("/api/save-depth", json={"depth": "quick"})
    assert r.status_code == 400
    assert "CSRF" in r.get_json()["error"]


def test_authenticated_post_with_forged_csrf_token_rejected(auth_client):
    """compare_digest must see through a token the session never minted."""
    r = auth_client.post("/api/save-depth", json={"depth": "quick"},
                         headers={"X-CSRF-Token": "forged-by-attacker"})
    assert r.status_code == 400


def test_public_post_without_csrf_token_rejected(client):
    """Login/setup are public but state-changing: protected like the rest."""
    r = client.post("/admin/login", data={"username": "ali",
                                          "password": "testpass123"})
    assert r.status_code == 400


# ===== lock 2: cookie flags =====

def test_session_cookie_ships_httponly_and_samesite(client):
    """The browser-level half of the CSRF defence must stay on the wire.

    HttpOnly keeps generated-site script (C1-2's trust boundary) from reading
    the session cookie; SameSite=Lax keeps it off cross-site sends.
    """
    r = _login(client)
    assert r.status_code == 302
    set_cookie = r.headers.get("Set-Cookie", "")
    assert "HttpOnly" in set_cookie, set_cookie
    assert "SameSite=Lax" in set_cookie, set_cookie


# ===== lock 3: chat limiter =====

def test_chat_11th_message_inside_window_is_429(auth_client):
    """The bucket is 10 messages per minute; #11 must be refused.

    Messages take the canned path (no API configured), so the limiter -- not
    an AI call -- is what this test exercises.
    """
    for _ in range(10):
        r = _post_json(auth_client, "/api/chat", {"message": "سلام"})
        assert r.status_code == 200
    r = _post_json(auth_client, "/api/chat", {"message": "یازدهم"})
    assert r.status_code == 429
    assert r.get_json()["status"] == "error"


# ===== lock 4: the active key must not leave for a chosen URL =====
# T1.2 (issue #8, PR #25) landed the destination guard (`_key_destination_error`,
# app.py:1000) long ago, but this lock slept on under a stale xfail marker:
# it XPASSed with exit 0, so CI could never notice the defence regressing --
# audit finding TDC-01 (fail-open regression control). WEBCLI-01 (PR #23)
# hardened the same contract server-side; the marker is gone and the lock
# is live: removing or weakening the guard turns this test red. Team QA
# still owns the CI-level "XPASS = failure" policy on top.

def test_active_key_never_sent_to_attacker_url(auth_client, app_ctx, monkeypatch):
    _, cfg, _ = app_ctx
    cfg.data["api"].update(url="https://ok.example/v1", key="sk-active-secret",
                           model="model-ok")
    cfg.save()

    seen = {}

    def fake_post(url, headers=None, json=None, **kw):
        seen["url"] = url
        seen["auth"] = (headers or {}).get("Authorization")
        return _FakeResponse({"choices": [{"message": {"content": "ok"}}]})

    monkeypatch.setattr(web_app.requests, "post", fake_post)
    # No api_key in the payload: the route falls back to the active key, so
    # this is exactly the exfil scenario WEBCLI-01/TDC-01 describe.
    r = _post_json(auth_client, "/api/test-model",
                   {"api_url": "http://attacker.example/v1"})
    # The answer itself is pinned, not just the spy: a deleted/renamed route
    # (404) or a broken auth gate must fail loudly instead of passing
    # vacuously through an empty `seen` (the hole the project-map flagged).
    assert r.status_code == 200
    assert r.get_json()["ok"] is False  # the destination guard refused
    assert seen == {}  # nothing -- URL nor Authorization -- left the process


# ===== coverage: the five routes that had no test at all =====

def test_save_depth_roundtrip_persists(auth_client):
    assert _post_json(auth_client, "/api/save-depth",
                      {"depth": "quick"}).get_json()["ok"] is True
    assert Config().data["build_depth"] == "quick"


def test_save_depth_rejects_unknown_value(auth_client):
    r = _post_json(auth_client, "/api/save-depth", {"depth": "mega"})
    assert "error" in r.get_json()


def test_stats_returns_counters_dict(auth_client):
    r = auth_client.get("/api/stats")
    assert r.status_code == 200
    assert isinstance(r.get_json(), dict)


def test_fetch_models_lists_sorted_nonempty_ids(auth_client, monkeypatch):
    seen = {}

    def fake_get(url, headers=None, **kw):
        seen["url"] = url
        seen["auth"] = (headers or {}).get("Authorization")
        return _FakeResponse({"data": [{"id": "model-b"}, {"id": ""},
                                       {"id": "model-a"}]})

    monkeypatch.setattr(web_app, "_host_resolves_public", lambda host: True)
    monkeypatch.setattr(web_app.requests, "get", fake_get)
    r = _post_json(auth_client, "/api/fetch-models",
                   {"api_url": "https://prov.example/v1", "api_key": "sk-x"})
    assert r.get_json()["models"] == ["model-a", "model-b"]
    assert seen["url"] == "https://prov.example/v1/models"
    assert seen["auth"] == "Bearer sk-x"


def test_fetch_models_requires_url_and_key(auth_client):
    r = _post_json(auth_client, "/api/fetch-models", {"api_url": "https://x/v1"})
    assert "error" in r.get_json()
    assert r.get_json()["models"] == []


def test_remove_model_roundtrip(auth_client, app_ctx):
    _, cfg, _ = app_ctx
    cfg.add_model("m1", "https://1.example/v1", "sk-1")
    cfg.add_model("m2", "https://2.example/v1", "sk-2")
    cfg.save()
    assert _post_json(auth_client, "/api/remove-model",
                      {"index": 0}).get_json()["ok"] is True
    assert [m["name"] for m in Config().data.get("models", [])] == ["m2"]


def test_remove_model_rejects_non_numeric_index(auth_client):
    r = _post_json(auth_client, "/api/remove-model", {"index": "zero"})
    assert "error" in r.get_json()


def test_save_username_roundtrip(auth_client):
    r = _post_json(auth_client, "/api/save-username",
                   {"password": "testpass123", "new_username": "mohi"})
    assert r.get_json()["ok"] is True
    assert Config().data["username"] == "mohi"


def test_save_username_wrong_password_rejected(auth_client):
    r = _post_json(auth_client, "/api/save-username",
                   {"password": "not-the-password", "new_username": "mohi"})
    assert "error" in r.get_json()


def test_previously_uncovered_routes_reject_anonymous(client):
    """401 before anything else: none of the five ever answered an anonymous
    caller, and now that is pinned too."""
    calls = [("post", "/api/save-depth", {"depth": "quick"}),
             ("get", "/api/stats", None),
             ("post", "/api/fetch-models",
              {"api_url": "https://x/v1", "api_key": "k"}),
             ("post", "/api/remove-model", {"index": 0}),
             ("post", "/api/save-username",
              {"password": "x", "new_username": "y"})]
    for method, path, payload in calls:
        r = getattr(client, method)(path, json=payload)
        assert r.status_code == 401, path
