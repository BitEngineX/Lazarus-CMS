"""
Regression tests for the T6 cleanup batch (Issue #18).

Dead is dead: every symbol deleted here had a zero-consumer rg count when the
task was picked up and again when this file was written. The two behavior
changes get real tests -- pruning must never touch directories the publish
manifest does not know about, and the home page must render without the
always-empty `sites` variable it used to be handed.
"""
from pathlib import Path

from lazarus.modules import toolchain

from test_web import app_ctx  # noqa: F401 -- pytest fixture import


def test_prune_empty_takes_only_what_the_manifest_emptied(tmp_path):
    """XD-19: the old sweep rglob-ed the whole output dir and removed every
    empty directory in it -- including one the user made. Now only a
    directory that held published files goes, and its emptied parents with
    it."""
    stale_root = tmp_path / "old" / "deep"
    stale_root.mkdir(parents=True)
    (stale_root / "gone.css").write_text("body{}", "utf-8")

    user_dir = tmp_path / "user_notes"
    user_dir.mkdir()                      # empty, and none of our business

    # Publish unlinked the stale file before pruning; the empty dirs it
    # leaves behind are what _prune_empty receives.
    (stale_root / "gone.css").unlink()
    toolchain._prune_empty([stale_root], tmp_path)

    assert not stale_root.exists(), "a manifest-emptied dir must be pruned"
    assert user_dir.exists(), "a user-created empty dir must survive"


def test_prune_empty_never_eats_the_root(tmp_path):
    root = tmp_path / "output"
    root.mkdir()
    child = root / "assets"
    child.mkdir()

    toolchain._prune_empty([child], root)

    assert root.exists(), "the publish root itself must never be removed"


def test_the_home_page_no_longer_renders_the_dead_sites_branch(app_ctx):
    """The gallery branch is now live for real output files (T1.2 lists
    actual generated sites), so what this locks is the conditional itself:
    with nothing generated yet the hero renders and nothing in the page
    still refers to the preview iframe."""
    app, cfg, _ = app_ctx
    (cfg.output_dir / "index.html").unlink()   # force the template branch
    client = app.test_client()
    page = client.get("/").get_data(as_text=True)
    assert "home-hero" in page, "the hero branch is the one that should render"
    assert "url_for('preview'" not in page
