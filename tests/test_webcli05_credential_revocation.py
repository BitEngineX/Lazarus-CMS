"""
WEBCLI-05 — changing a credential must revoke the sessions it leaked.

Changing the password (or the username) used to touch only the stored
hash: a cookie copied before the change kept reading every API route
after it. The user who rotates a password because they suspect a
compromise was cutting the attacker's session off with nothing.

The contract pinned here:

* every session carries the credential epoch it was minted under; a
  request whose session stamps an older epoch is dead on arrival;
* changing the password or the username bumps the epoch and rotates the
  session key material (secret_key), so even a copied cookie dies
  cryptographically, not just logically;
* the client that performed the change survives, re-minted: new cookie,
  new CSRF token, both returned so the page can adopt them;
* the epoch is server-side state in the config file, so it survives a
  restart -- the revocation is not just in-memory.
"""
import re

import pytest

from lazarus.core.config import Config

_META = re.compile(r'name="csrf-token" content="([^"]+)"')
_FORM = re.compile(r'name="csrf_token" value="([^"]+)"')


@pytest.fixture
def app_ctx(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    cfg = Config()
    cfg.complete_setup("ali", "testpass123")
    from lazarus.web.app import create_app
    app = create_app()
    app.config.update(TESTING=True)
    return app, cfg


def _login(c):
    page = c.get("/admin/login").get_data(as_text=True)
    token = _FORM.search(page).group(1)
    r = c.post("/admin/login", data={
        "username": "ali", "password": "testpass123",
        "csrf_token": token})
    assert r.status_code == 302, f"login failed: {r.status_code}"


def _page_csrf(c):
    """The token the rendered page would use for its next fetch."""
    page = c.get("/admin").get_data(as_text=True)
    return _META.search(page).group(1)


def _post_json(c, path, payload, csrf):
    return c.post(path, json=payload, headers={"X-CSRF-Token": csrf})


def _clone(app, c):
    """A second browser holding a copy of the first one's session cookie."""
    c2 = app.test_client()
    cookie = c.get_cookie("session")
    assert cookie is not None, "no session cookie to steal"
    c2.set_cookie(cookie.key, cookie.value)
    return c2


def test_stolen_cookie_dies_with_a_password_change(app_ctx):
    app, _ = app_ctx
    victim = app.test_client()
    _login(victim)
    victim.get("/admin")                    # mint the CSRF into the session
    csrf = _page_csrf(victim)
    thief = _clone(app, victim)

    r = _post_json(victim, "/api/save-password",
                   {"old_password": "testpass123", "new_password": "n3w-secret"},
                   csrf)
    assert r.status_code == 200 and r.get_json().get("ok")

    assert thief.get("/api/stats").status_code == 401, \
        "a copied cookie must die with the credential change"
    assert thief.get("/admin").status_code == 302


def test_stolen_cookie_dies_with_a_username_change(app_ctx):
    app, _ = app_ctx
    victim = app.test_client()
    _login(victim)
    victim.get("/admin")
    csrf = _page_csrf(victim)
    thief = _clone(app, victim)

    r = _post_json(victim, "/api/save-username",
                   {"password": "testpass123", "new_username": "newname"},
                   csrf)
    assert r.status_code == 200 and r.get_json().get("ok")

    assert thief.get("/api/stats").status_code == 401


def test_the_changing_client_survives_the_rotation(app_ctx):
    """Revocation targets every OTHER session, not the one that asked."""
    app, _ = app_ctx
    c = app.test_client()
    _login(c)
    c.get("/admin")
    csrf = _page_csrf(c)
    r = _post_json(c, "/api/save-password",
                   {"old_password": "testpass123", "new_password": "n3w-secret"},
                   csrf)
    assert r.status_code == 200
    assert c.get("/api/stats").status_code == 200, \
        "the session that changed the password stays signed in"


def test_rotation_issues_a_fresh_csrf_token(app_ctx):
    """The old token dies with the old session; the new one is returned."""
    app, _ = app_ctx
    c = app.test_client()
    _login(c)
    c.get("/admin")
    old_csrf = _page_csrf(c)
    r = _post_json(c, "/api/save-password",
                   {"old_password": "testpass123", "new_password": "n3w-secret"},
                   old_csrf)
    body = r.get_json()
    assert body.get("ok")
    new_csrf = body.get("csrf_token")
    assert new_csrf and new_csrf != old_csrf, \
        "rotation must hand the page a fresh CSRF token"

    # The old token no longer authenticates anything.
    replay = _post_json(c, "/api/save-username",
                        {"password": "n3w-secret", "new_username": "x2"},
                        old_csrf)
    assert replay.status_code != 200
    # ...and the fresh one does.
    ok = _post_json(c, "/api/save-username",
                    {"password": "n3w-secret", "new_username": "second-name"},
                    new_csrf)
    assert ok.status_code == 200 and ok.get_json().get("ok")


def test_epoch_is_server_side_and_survives_a_restart(app_ctx):
    """The revocation counter lives in the config file, not in memory."""
    app, cfg = app_ctx
    before = cfg.credential_epoch()
    c = app.test_client()
    _login(c)
    c.get("/admin")
    r = _post_json(c, "/api/save-password",
                   {"old_password": "testpass123", "new_password": "n3w-secret"},
                   _page_csrf(c))
    assert r.status_code == 200
    assert Config().credential_epoch() == before + 1, \
        "a fresh config read must see the bumped epoch"
