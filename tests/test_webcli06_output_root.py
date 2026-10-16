"""
WEBCLI-06 — the output root does not get to bypass the confinement helper.

The /preview and catch-all routes resolve paths through
`_safe_output_path`, but the root route checked `(output_dir /
"index.html").is_file()` -- and `is_file` follows symlinks. One symlink
in the output directory (the trust boundary T1.2 drew: model-written
content, nothing private) turned `GET /` into a reader for any file the
Lazarus process can open, config and API key included.

The contract pinned here:

* the root route goes through the same `_safe_output_path` containment
  as every named route -- a symlinked index pointing outside the output
  directory answers 404, not the outside file;
* a real index.html still serves -- the fix must not blind the normal
  path;
* depth behind the helper: `_serve` itself never follows a final
  symlink. The helper resolves first, so what reaches `_serve` is a real
  file; if a swap to a symlink lands in the resolve-to-read window
  anyway, the O_NOFOLLOW open refuses it instead of reading the target.
"""
import pytest

from lazarus.core.config import Config

OUTSIDE = "OUTSIDE-SECRET-CONTENT"


@pytest.fixture
def app_ctx(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    cfg = Config()
    cfg.complete_setup("ali", "testpass123")
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    from lazarus.web.app import create_output_app
    out_app = create_output_app(cfg.output_dir)
    out_app.config.update(TESTING=True)
    return cfg, out_app.test_client(), cfg.output_dir


def _outside_file(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text(OUTSIDE, "utf-8")
    return outside


def test_root_refuses_symlinked_index(app_ctx, tmp_path):
    _, client, output_dir = app_ctx
    outside = _outside_file(tmp_path)
    index = output_dir / "index.html"
    index.symlink_to(outside)

    r = client.get("/")
    body = r.get_data(as_text=True)
    assert OUTSIDE not in body, \
        "a symlinked root index must never serve the outside file"


def test_root_still_serves_a_real_index(app_ctx):
    """The normal path stays working: real index.html is served."""
    cfg, client, output_dir = app_ctx
    (output_dir / "index.html").write_text(
        "<!DOCTYPE html><html><body>REAL SITE</body></html>", "utf-8")
    r = client.get("/")
    assert r.status_code == 200
    assert "REAL SITE" in r.get_data(as_text=True)


def test_named_route_symlink_refused(app_ctx, tmp_path):
    """The named-route containment that already worked stays working."""
    _, client, output_dir = app_ctx
    outside = _outside_file(tmp_path)
    (output_dir / "style.css").symlink_to(outside)
    r = client.get("/preview/style.css")
    assert OUTSIDE not in r.get_data(as_text=True)


def test_serve_refuses_final_symlink_even_if_helper_is_bypassed(
        app_ctx, tmp_path, monkeypatch):
    """Depth: the reader itself never follows a final symlink."""
    _, _, output_dir = app_ctx
    outside = _outside_file(tmp_path)
    index = output_dir / "index.html"
    index.symlink_to(outside)

    import lazarus.web.app as webapp
    # Simulate the resolve-to-read race: the helper handed back a path that
    # has since become a symlink. The open must refuse, not follow.
    monkeypatch.setattr(webapp, "_safe_output_path",
                        lambda od, filename: index)
    out_app = webapp.create_output_app(output_dir)
    out_app.config.update(TESTING=True)
    resp = out_app.test_client().get("/")
    assert OUTSIDE not in resp.get_data(as_text=True), \
        "a final symlink must be refused at open time, not followed"
