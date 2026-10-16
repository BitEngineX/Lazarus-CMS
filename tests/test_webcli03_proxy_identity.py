"""
WEBCLI-03 — the throttle identity is the socket peer, unless a trusted
proxy vouches for the header.

With `trust_proxy` on, `client_ip` took the FIRST X-Forwarded-For entry
from any connection -- a direct attacker included. Twelve failed logins
with twelve spoofed XFF values were twelve fresh identities to the
guards: no 429 ever arrived, and every spoofed identity wrote its own
state to the guard file.

The contract pinned here:

* XFF is honoured only when the socket peer is a configured trusted
  proxy (loopback by default) -- a direct connection is its own identity
  no matter what the header claims;
* inside a trusted proxy's header, the RIGHTMOST entry wins -- the value
  the proxy itself appended -- so a client-supplied leftmost entry in an
  appending-proxy deployment cannot rotate the identity either;
* a global failed-login ceiling, independent of any identity, caps the
  identity-farming attack: past it, even a brand-new peer gets 429.
"""
import pytest

from lazarus.core.config import Config

BAD = {"username": "ali", "password": "wrong-password"}
ATTACKER = "203.0.113.7"          # TEST-NET-3: a direct, untrusted peer


@pytest.fixture
def app_ctx(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    cfg = Config()
    cfg.complete_setup("ali", "testpass123")
    from lazarus.web.app import create_app
    app = create_app()
    app.config.update(TESTING=True)
    return app, cfg


def _enable_trust_proxy(app_ctx):
    _, cfg = app_ctx
    cfg.data["trust_proxy"] = True
    cfg.save()


def _csrf_of(c):
    import re
    page = c.get("/admin/login").get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)


def _failed_logins(c, n, xff_pattern=None, remote_addr=None):
    """`n` failed logins with a valid CSRF; optional XFF and peer address."""
    token = _csrf_of(c)
    out = []
    for i in range(n):
        headers = {}
        if xff_pattern:
            headers["X-Forwarded-For"] = xff_pattern(i)
        out.append(c.post("/admin/login", data={**BAD, "csrf_token": token},
                          headers=headers,
                          environ_base=({"REMOTE_ADDR": remote_addr}
                                        if remote_addr else None)).status_code)
    return out


def test_direct_connection_cannot_rotate_its_identity(app_ctx):
    """A direct attacker's XFF must not buy fresh throttle identities."""
    _enable_trust_proxy(app_ctx)
    app, _ = app_ctx
    c = app.test_client()
    codes = _failed_logins(c, 12, xff_pattern=lambda i: f"10.0.{i}.1",
                           remote_addr=ATTACKER)
    assert 429 in codes, \
        f"per-peer limit must hold against spoofed XFF: {codes}"


def test_chat_from_untrusted_peer_cannot_rotate_identity(app_ctx):
    """The chat bucket keys on the real peer too, XFF or not."""
    _enable_trust_proxy(app_ctx)
    app, _ = app_ctx
    c = app.test_client()
    assert c.post("/admin/login", data={
        "username": "ali", "password": "testpass123",
        "csrf_token": _csrf_of(c)}).status_code == 302
    import re
    page = c.get("/admin").get_data(as_text=True)
    csrf = re.search(r'name="csrf-token" content="([^"]+)"', page).group(1)
    codes = []
    for i in range(11):
        r = c.post("/api/chat", json={"message": f"پیام {i}"},
                   headers={"X-Forwarded-For": f"10.9.{i}.9",
                            "X-CSRF-Token": csrf},
                   environ_base={"REMOTE_ADDR": "203.0.113.8"})
        codes.append(r.status_code)
    assert codes[-1] == 429, \
        f"the 11th chat must hit the bucket regardless of XFF: {codes}"


def test_trusted_proxy_appending_wins_rightmost(app_ctx):
    """Even behind a proxy that appends (not overwrites) XFF, the client
    cannot rotate the identity: the proxy's own rightmost entry decides."""
    _enable_trust_proxy(app_ctx)
    app, _ = app_ctx
    c = app.test_client()
    codes = _failed_logins(
        c, 9, xff_pattern=lambda i: f"10.1.{i}.1, 198.51.100.9",
        remote_addr="127.0.0.1")
    assert codes[-1] == 429, \
        f"the constant rightmost entry must accumulate: {codes}"


def test_legit_proxy_xff_is_still_honoured(app_ctx):
    """The fix must not blind the guards behind a real trusted proxy."""
    _enable_trust_proxy(app_ctx)
    app, _ = app_ctx
    c = app.test_client()
    codes = _failed_logins(c, 9, xff_pattern=lambda i: "198.51.100.5",
                           remote_addr="127.0.0.1")
    assert codes[-1] == 429


def test_global_failed_login_ceiling_stops_identity_farming(app_ctx):
    """Past the global ceiling, even a brand-new peer is refused."""
    _enable_trust_proxy(app_ctx)
    app, _ = app_ctx
    c = app.test_client()
    # One failure per distinct real peer: every per-peer counter stays at 1.
    codes = [
        c.post("/admin/login", data={**BAD, "csrf_token": _csrf_of(c)},
               headers={"X-Forwarded-For": f"10.7.0.{i}"},
               environ_base={"REMOTE_ADDR": f"203.0.113.{i + 10}"}).status_code
        for i in range(33)
    ]
    assert codes[-1] == 429, \
        "the global ceiling must answer a farmed identity with 429"
