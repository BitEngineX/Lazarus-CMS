"""WEBCLI-02 regression: https earns Secure cookies + HSTS; wide binds opt in.

Audit probe (docs/audit/subreports/05-web-cli-security.md): a real login over
plain HTTP answered `cookie_secure=False` -- the signed session cookie could
travel unencrypted to anyone on the wire -- while the CLI officially
documented `--host 0.0.0.0` with nothing but a reassurance. The contract now:
on https (direct, or X-Forwarded-Proto through a trusted proxy) the session
cookie carries Secure and responses carry HSTS; a non-loopback bind is
refused at boot unless --expose-insecure acknowledges the risk for that run.
"""
import re
import subprocess
import sys

from lazarus.__main__ import _bind_gate

from test_web import _login, app_ctx  # noqa: F401

_CSRF = re.compile(r'name="csrf_token" value="([^"]+)"')


def _csrf_from(page_html):
    found = _CSRF.search(page_html)
    assert found, "login page rendered without a csrf_token field"
    return found.group(1)


# ===== transport-level hardening on https =====

def test_https_login_earns_secure_cookie_and_hsts(app_ctx):
    app, _, _ = app_ctx
    client = app.test_client()
    base = "https://admin.tests"
    page = client.get(f"{base}/admin/login")
    r = client.post(f"{base}/admin/login", data={
        "username": "ali", "password": "testpass123",
        "csrf_token": _csrf_from(page.get_data(as_text=True))})
    assert r.status_code == 302
    set_cookie = r.headers.get("Set-Cookie", "")
    assert "Secure" in set_cookie, set_cookie
    assert "HttpOnly" in set_cookie and "SameSite=Lax" in set_cookie
    assert "Strict-Transport-Security" in r.headers


def test_plain_http_login_stays_without_secure_or_hsts(app_ctx):
    """Loopback dev over http keeps working: a Secure cookie would be dropped
    by the browser there, and HSTS on http is meaningless. The existing
    HttpOnly/SameSite hardening is untouched."""
    app, _, _ = app_ctx
    r = _login(app.test_client())
    assert r.status_code == 302
    set_cookie = r.headers.get("Set-Cookie", "")
    assert "Secure" not in set_cookie, set_cookie
    assert "Strict-Transport-Security" not in r.headers
    assert "HttpOnly" in set_cookie and "SameSite=Lax" in set_cookie


def test_trusted_proxy_forwarded_https_earns_hardening(app_ctx):
    """Behind a trusted TLS-terminating proxy, X-Forwarded-Proto: https is
    the wire truth: the GET that mints the session already hardens."""
    _, cfg, _ = app_ctx
    cfg.data["trust_proxy"] = True
    cfg.save()
    app, _, _ = app_ctx
    r = app.test_client().get("http://admin.tests/admin/login",
                              headers={"X-Forwarded-Proto": "https"})
    assert "Secure" in r.headers.get("Set-Cookie", "")
    assert "Strict-Transport-Security" in r.headers


def test_forwarded_https_header_alone_hardens_nothing(app_ctx):
    """Without trust_proxy, a client-supplied X-Forwarded-Proto is just a
    string: no Secure, no HSTS (spoofing must not flip the policy)."""
    app, _, _ = app_ctx
    r = app.test_client().get("http://admin.tests/admin/login",
                              headers={"X-Forwarded-Proto": "https"})
    assert "Secure" not in r.headers.get("Set-Cookie", "")
    assert "Strict-Transport-Security" not in r.headers


def test_trusted_proxy_forwarded_http_stays_plain(app_ctx):
    """A proxy that did NOT terminate TLS must not grant hardening either."""
    _, cfg, _ = app_ctx
    cfg.data["trust_proxy"] = True
    cfg.save()
    app, _, _ = app_ctx
    r = app.test_client().get("http://admin.tests/admin/login",
                              headers={"X-Forwarded-Proto": "http"})
    assert "Secure" not in r.headers.get("Set-Cookie", "")
    assert "Strict-Transport-Security" not in r.headers


# ===== the CLI bind gate =====

def test_bind_gate_allows_only_loopback_without_opt_in():
    assert _bind_gate("127.0.0.1", False)
    assert _bind_gate("localhost", False)
    assert _bind_gate("::1", False)
    assert not _bind_gate("0.0.0.0", False)
    assert not _bind_gate("192.168.1.10", False)
    assert _bind_gate("0.0.0.0", True)
    assert _bind_gate("192.168.1.10", True)


def test_cli_refuses_wide_bind_without_opt_in():
    """The documented `lazarus --host 0.0.0.0` of the audit era must now
    exit 2 with the refusal, before anything binds."""
    r = subprocess.run(
        [sys.executable, "-m", "lazarus", "--host", "0.0.0.0", "--port", "5999"],
        capture_output=True, text=True, timeout=60)
    assert r.returncode == 2, r.stdout + r.stderr
    assert "Refusing to bind" in r.stdout
    assert "--expose-insecure" in r.stdout
