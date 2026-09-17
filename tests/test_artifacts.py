"""
Artifact placement: what the engine writes, and where.

`engine/paths.py` draws one line and states the reason for it -- templates ship
inside the package and are only ever read, artifacts are written outside it --
because a pip installed `site-packages` is read-only and because two projects
must not share one file. That rule is easy to state and easy to break by
accident, since breaking it looks like nothing at all: the write fails, the
`OSError` is swallowed, and the file the user was promised is simply absent.

So the rule gets a test.
"""
import json
import os

import pytest

from lazarus.engine import paths, proposal_engine


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    """A throwaway workspace, so nothing here touches the real ~/.lazarus."""
    monkeypatch.setattr(paths, "_workspace", str(tmp_path))
    return tmp_path


def test_the_markdown_lands_beside_the_json(workspace):
    """
    Each project passes its own path, so the readable copy has to follow it
    there. The bug this replaces sent every project's markdown to one fixed
    file inside the package, where the last build silently overwrote the rest.
    """
    target = workspace / "projects" / "a-shop" / "proposal.json"
    proposal_engine.save_proposal(proposal_engine.blank_proposal(), str(target))

    assert target.is_file()
    assert (target.parent / "proposal.md").is_file()


def test_two_projects_do_not_share_one_markdown_file(workspace):
    first = workspace / "one" / "proposal.json"
    second = workspace / "two" / "proposal.json"

    a = proposal_engine.blank_proposal()
    a["project_brief"] = {"project_name": "First Shop"}
    b = proposal_engine.blank_proposal()
    b["project_brief"] = {"project_name": "Second Shop"}

    proposal_engine.save_proposal(a, str(first))
    proposal_engine.save_proposal(b, str(second))

    assert "First Shop" in (first.parent / "proposal.md").read_text("utf-8")
    assert "Second Shop" in (second.parent / "proposal.md").read_text("utf-8")


def test_nothing_is_written_into_the_package(workspace):
    """
    The check that would have caught the original bug: after a save, the
    package directory holds exactly what it held before.
    """
    package = paths.PACKAGE_DIR
    before = {p for p in _walk(package)}

    proposal_engine.save_proposal(proposal_engine.blank_proposal(),
                                  str(workspace / "p" / "proposal.json"))

    assert {p for p in _walk(package)} == before


def test_markdown_can_be_declined(workspace):
    target = workspace / "quiet" / "proposal.json"
    proposal_engine.save_proposal(proposal_engine.blank_proposal(), str(target),
                                  markdown=False)

    assert target.is_file()
    assert not (target.parent / "proposal.md").exists()


def test_the_default_paths_point_at_the_workspace():
    """
    Module level defaults are bound at import time from `paths.artifact`, so
    what is asserted here is that they were bound from it at all -- a default
    built from `__file__` would sit inside the package and be read-only.
    """
    for default in (proposal_engine.PROPOSAL_PATH,
                    proposal_engine.MARKDOWN_PATH):
        assert not default.startswith(paths.PACKAGE_DIR), default

    assert proposal_engine.BLANK_PATH.startswith(paths.PACKAGE_DIR)


def test_a_read_only_destination_does_not_take_the_proposal_down(workspace,
                                                                 monkeypatch):
    """
    The markdown is a convenience; the JSON is the artifact. If rendering the
    first fails, saving the second must still have happened.
    """
    def refuse(*_args, **_kw):
        raise OSError("read-only file system")

    monkeypatch.setattr(proposal_engine, "render_markdown", refuse)
    target = workspace / "locked" / "proposal.json"
    proposal_engine.save_proposal(proposal_engine.blank_proposal(), str(target))

    assert json.loads(target.read_text("utf-8"))["schema_version"] == 2


def _walk(root):
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            if not name.endswith((".pyc", ".pyo")):
                yield os.path.join(dirpath, name)


def test_a_corrupt_proposal_is_backed_up_not_silently_replaced(workspace):
    """
    The proposal holds answers, confirmed flags and a paid audit; loading a
    corrupt one used to fall back to blank with no trace, and the next save
    overwrote the document. Like `config.py`: keep the bytes readable beside
    the file, then start from blank.
    """
    target = workspace / "p" / "proposal.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("{this is not json", encoding="utf-8")

    data = proposal_engine.load_proposal(str(target))

    assert data["schema_version"] == 2          # the blank fallback
    backup = workspace / "p" / "proposal.json.broken"
    assert backup.is_file()
    assert backup.read_text("utf-8") == "{this is not json"
