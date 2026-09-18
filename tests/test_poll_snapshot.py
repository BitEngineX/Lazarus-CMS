"""
T8.1: the poll loop's session snapshot.

`snapshot_state` must answer exactly what `Session(cfg()).state` answers,
serve it from memory while nothing that decides it has moved on disk, and
pick up every write the moment it lands -- a stage's `_settle`, a settings
save, a project switch. These tests hold that contract file by file.
"""
import pytest

from lazarus.modules import projects
from lazarus.modules import session as chat_session


class FakeConfig:
    """Enough of `core.config.Config` for `projects` + the snapshot."""

    def __init__(self, base):
        self.base_dir = base
        self.output_dir = base / "output"
        self.config_file = base / "config.json"
        self.data = {}


@pytest.fixture(autouse=True)
def _clean_caches():
    """The snapshot caches are process-wide; every test starts cold."""
    chat_session._state_cache.clear()
    chat_session._pointer_memo.clear()
    yield
    chat_session._state_cache.clear()
    chat_session._pointer_memo.clear()


@pytest.fixture
def config(tmp_path):
    return FakeConfig(tmp_path)


def _session(config, project=None):
    return chat_session.Session(config, project)


def test_snapshot_matches_session_across_every_state(config):
    project = projects.get(config, "alpha shop")
    projects.set_current(config, project)
    sess = _session(config, project)
    for state in ("idle", "proposal_review", "blueprint_review",
                  "program_review", "built", "live", "archived"):
        sess.data["state"] = state
        sess.save()
        assert chat_session.snapshot_state(config) == state
        assert chat_session.snapshot_state(config) == _session(config).state


def test_a_fresh_write_is_visible_to_the_next_poll(config):
    """
    The invalidation guard: every writer this project has replaces the file,
    so the identity flips and the very next snapshot re-reads. A snapshot
    taken before the write must not be served after it.
    """
    project = projects.get(config, "alpha shop")
    projects.set_current(config, project)
    assert chat_session.snapshot_state(config) == "idle"
    projects.write_json(project.session_path,
                        {"state": "built", "language": "Persian"})
    assert chat_session.snapshot_state(config) == "built"
    assert chat_session.snapshot_state(config) == _session(config).state


def test_a_project_switch_is_visible_immediately(config):
    first = projects.get(config, "alpha shop")
    projects.write_json(first.session_path, {"state": "built"})
    second = projects.get(config, "beta shop")
    projects.write_json(second.session_path, {"state": "live"})

    projects.set_current(config, first)
    assert chat_session.snapshot_state(config) == "built"

    projects.set_current(config, second)
    assert chat_session.snapshot_state(config) == "live"
    assert chat_session.snapshot_state(config) == _session(config).state


def test_a_cache_hit_reads_nothing(config, monkeypatch):
    """
    The hot path of a poll: two stats, zero file reads. Once populated, a
    snapshot must answer without `read_json` or the pointer text ever being
    touched -- that is the ~450 reads the poll loop used to spend.
    """
    project = projects.get(config, "alpha shop")
    projects.set_current(config, project)
    sess = _session(config, project)
    sess.data["state"] = "program_review"
    sess.save()

    first = chat_session.snapshot_state(config)
    assert first == "program_review"

    def _no_reads(*_a, **_kw):
        raise AssertionError("a cache hit must not read the disk")

    monkeypatch.setattr(projects, "read_json", _no_reads)
    monkeypatch.setattr(type(project.session_path), "read_text",
                        _no_reads, raising=False)
    assert chat_session.snapshot_state(config) == "program_review"


def test_a_project_without_manifest_is_idle(config):
    project = projects.get(config, "alpha shop")
    projects.set_current(config, project)
    (project.root / "project.json").unlink()
    assert chat_session.snapshot_state(config) == "idle"
    assert chat_session.snapshot_state(config) == _session(config).state


def test_a_corrupt_session_file_is_idle(config):
    project = projects.get(config, "alpha shop")
    projects.set_current(config, project)
    project.session_path.write_text("not json at all{", encoding="utf-8")
    assert chat_session.snapshot_state(config) == "idle"
    assert chat_session.snapshot_state(config) == _session(config).state


def test_no_pointer_at_all_is_idle(config):
    assert chat_session.snapshot_state(config) == "idle"
    assert chat_session.snapshot_state(config) == _session(config).state
