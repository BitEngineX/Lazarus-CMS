"""
WEBCLI-07 — a deployment gets to name its own origins, HTTPS included.

`start_output_app` answered `http://localhost:<port>/` no matter where
the server actually listens, and `admin_frame_origins` allowed only
localhost spellings even for `host="0.0.0.0"` -- a remote browser read
"localhost" as its own machine, and an HTTPS reverse proxy's origin
never matched the frame-ancestors list. An operator whose preview
link silently pointed at the wrong machine was pushed toward exposing
the raw HTTP port instead (compounding WEBCLI-02).

The contract pinned here:

* two deployment config keys -- `public_admin_origin` and
  `public_output_origin` -- are canonical and HTTPS-aware: when set,
  the admin app links the output site at exactly that origin and the
  output CSP names exactly that admin origin as its one ancestor;
* both keys validate as real origins (scheme + host); junk degrades to
  the automatic behavior instead of shipping garbage into a CSP;
* with nothing configured, today's automatic localhost/LAN behavior is
  untouched.
"""
import pytest

from lazarus.core.config import Config


@pytest.fixture
def app_ctx(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    cfg = Config()
    cfg.complete_setup("ali", "testpass123")
    from lazarus.web.app import create_app
    app = create_app()
    app.config.update(TESTING=True)
    return app, cfg


def test_configured_public_output_origin_wins(app_ctx):
    """The URL the admin plane links is the one the operator named."""
    app, cfg = app_ctx
    cfg.data["public_output_origin"] = "https://sites.example.com"
    cfg.save()
    from lazarus.web.app import start_output_app
    url = start_output_app(cfg, host="0.0.0.0", admin_port=5000)
    assert url == "https://sites.example.com", url


def test_configured_public_admin_origin_is_the_frame_ancestor(app_ctx):
    """The output CSP trusts the origin the browser really sees."""
    app, cfg = app_ctx
    cfg.data["public_admin_origin"] = "https://cms.example.com"
    cfg.save()
    from lazarus.web.app import admin_frame_origins, start_output_app
    origins = admin_frame_origins("0.0.0.0", 5000,
                                  cfg.data["public_admin_origin"])
    assert origins == ["https://cms.example.com"], origins
    # And the boot wiring passes the config value through:
    seen = {}
    from lazarus.web import app as webapp

    original = webapp.create_output_app

    def spy(output_dir, frame_ancestors=None):
        seen["ancestors"] = frame_ancestors
        return original(output_dir, frame_ancestors=frame_ancestors)

    monkey = pytest.MonkeyPatch()
    monkey.setattr(webapp, "create_output_app", spy)
    try:
        start_output_app(cfg, host="0.0.0.0", admin_port=5000)
    finally:
        monkey.undo()
    assert seen["ancestors"] == ["https://cms.example.com"], seen


def test_junk_origin_degrades_to_automatic(app_ctx):
    """An unparseable origin is ignored, not shipped into the CSP."""
    app, cfg = app_ctx
    cfg.data["public_output_origin"] = "not a url at all"
    cfg.data["public_admin_origin"] = "ftp://weird"
    cfg.save()
    from lazarus.web.app import (_canonical_origin, admin_frame_origins,
                                 start_output_app)
    url = start_output_app(cfg, host="127.0.0.1", admin_port=5000)
    assert url.startswith("http://localhost:"), url
    # The flow between config and helper is the validator: this is exactly
    # what start_output_app passes.
    origins = admin_frame_origins(
        "127.0.0.1", 5000, _canonical_origin(cfg.data["public_admin_origin"]))
    assert origins == ["http://localhost:5000", "http://127.0.0.1:5000"], origins


def test_default_automatic_behavior_unchanged(app_ctx):
    """No config keys: today's localhost/LAN heuristics stand."""
    app, cfg = app_ctx
    from lazarus.web.app import admin_frame_origins
    loopback = admin_frame_origins("127.0.0.1", 5000)
    assert loopback == ["http://localhost:5000", "http://127.0.0.1:5000"]
    lan = admin_frame_origins("192.168.1.10", 5000)
    assert "http://192.168.1.10:5000" in lan
