"""CLI-WIPE: the factory-reset contract.

`lazarus wipe` must be able to erase every trace of a Lazarus install so
that a reinstall starts virgin:

* the whole `~/.lazarus/` state directory -- config.json (which carries
  the session secret_key, the provider API keys, the password hash and
  the credential epoch), memory/ (conversations, facts), output/ (built
  sites), engine/ and projects/ (build state), guard.json +
  guard-global.json (rate-limit state), plus every .lock/.broken/.tmp
  sibling;
* the engine workspace when LAZARUS_WORKSPACE points outside that
  directory;
* with --deep, the artifacts a built site carries inside itself:
  `.lazarus/` (editor journal, repair state), `.lazarus-publish.json`,
  `.lazarus-serve.json`, `.lazarus-serve.log`.

The Flask session cookie is signed with config.json's secret_key, so
wiping that file is what kills every old browser cookie: a reinstalled
Lazarus mints a fresh key and every previous cookie fails its signature
(the WEBCLI-05 revocation, one level stronger -- the key itself is gone).

These tests run against a fake HOME; nothing here touches a real
`~/.lazarus`. The targets wipe refuses are exactly the ones that would
be a catastrophe: the filesystem root, the home directory itself and
any ancestor of it.
"""
import json
import sys
from pathlib import Path

import pytest

from lazarus.core import wipe


@pytest.fixture
def fake_home(tmp_path, monkeypatch):
    """A fake HOME seeded with every kind of state Lazarus writes."""
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    base = tmp_path / ".lazarus"
    (base / "memory").mkdir(parents=True)
    (base / "config.json").write_text(json.dumps({
        "username": "usr_oldadmin",
        "secret_key": "a" * 64,
        "api": {"url": "https://api.example", "key": "sk-secret"},
        "credential_epoch": 3,
    }), encoding="utf-8")
    (base / "config.json.broken").write_text("{}", encoding="utf-8")
    (base / "config.json.lock").write_text("", encoding="utf-8")
    (base / "guard.json").write_text("{}", encoding="utf-8")
    (base / "guard-global.json").write_text("{}", encoding="utf-8")
    (base / "memory" / "conversations.json").write_text("[]", encoding="utf-8")
    (base / "memory" / "facts.json").write_text("{}", encoding="utf-8")
    (base / "output" / "mysite").mkdir(parents=True)
    (base / "output" / "mysite" / "index.html").write_text("<h1>hi</h1>",
                                                          encoding="utf-8")
    (base / "engine").mkdir()
    (base / "engine" / "program.json").write_text("{}", encoding="utf-8")
    (base / "projects" / "mysite" / "engine").mkdir(parents=True)
    (base / "projects" / "mysite" / "project.json").write_text("{}",
                                                               encoding="utf-8")
    return tmp_path


# ── the safety guard ─────────────────────────────────────────────────

def test_unsafe_target_guard(fake_home):
    assert wipe._is_unsafe(Path("/"))
    assert wipe._is_unsafe(fake_home)          # the home directory itself
    assert wipe._is_unsafe(fake_home / "sub" / "..")
    assert wipe._is_unsafe(fake_home / ".lazarus") is None


# ── plan / dry-run ────────────────────────────────────────────────────

def test_dry_run_lists_plan_and_deletes_nothing(fake_home, capsys):
    base = fake_home / ".lazarus"
    code = wipe.run(dry_run=True, assume_yes=True)
    out = capsys.readouterr().out
    assert code == 0
    assert base.exists() and (base / "config.json").exists()
    assert "dry-run" in out.lower()
    assert "config.json" in out        # the plan names what would go


# ── confirmation ──────────────────────────────────────────────────────

def test_wipe_needs_explicit_confirmation(fake_home, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda *a: "no")
    assert wipe.run() == 1
    assert (fake_home / ".lazarus").exists()


def test_wipe_accepts_typed_confirmation(fake_home, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda *a: "WIPE")
    assert wipe.run() == 0
    assert not (fake_home / ".lazarus").exists()


# ── the actual wipe ───────────────────────────────────────────────────

def test_wipe_removes_every_trace(fake_home):
    assert wipe.run(assume_yes=True) == 0
    assert not (fake_home / ".lazarus").exists()


def test_reinstall_starts_virgin_and_old_cookies_die(fake_home):
    from lazarus.core.config import Config
    old = json.loads(
        (fake_home / ".lazarus" / "config.json").read_text("utf-8"))
    assert wipe.run(assume_yes=True) == 0
    fresh = Config()                   # the reinstalled Lazarus, first boot
    assert fresh.data["is_first_run"] is True
    assert fresh.data["secret_key"] != old["secret_key"]
    assert fresh.data["api"]["key"] == ""     # provider keys are gone


def test_wipe_also_kills_an_override_workspace(fake_home, tmp_path,
                                               monkeypatch):
    elsewhere = tmp_path / "elsewhere" / "engine"
    elsewhere.mkdir(parents=True)
    (elsewhere / "program.json").write_text("{}", encoding="utf-8")
    monkeypatch.setenv("LAZARUS_WORKSPACE", str(elsewhere))
    assert wipe.run(assume_yes=True) == 0
    assert not elsewhere.exists()
    assert not (fake_home / ".lazarus").exists()


def test_wipe_refuses_to_delete_the_world(fake_home, monkeypatch, capsys):
    monkeypatch.setattr(wipe, "lazarus_home", lambda: Path("/"))
    code = wipe.run(assume_yes=True)
    out = capsys.readouterr().out
    assert code == 2
    assert "refus" in out.lower()
    assert (fake_home / ".lazarus").exists()   # nothing was touched


# ── --deep: artifacts a built site carries inside itself ──────────────

def test_deep_sweeps_built_site_artifacts(fake_home, tmp_path):
    site = tmp_path / "sites" / "myblog"
    (site / "src" / ".lazarus").mkdir(parents=True)
    (site / "src" / ".lazarus" / "editor_journal.json").write_text(
        "[]", encoding="utf-8")
    (site / "src" / ".lazarus" / "repair_state.json").write_text(
        "{}", encoding="utf-8")
    (site / "src" / ".lazarus-publish.json").write_text("{}", encoding="utf-8")
    (site / "src" / ".lazarus-serve.json").write_text("{}", encoding="utf-8")
    (site / "src" / ".lazarus-serve.log").write_text("", encoding="utf-8")
    (site / "src" / "backend").mkdir()
    (site / "src" / "backend" / "app.py").write_text("print('keep')",
                                                     encoding="utf-8")
    (site / "node_modules" / "pkg").mkdir(parents=True)
    (site / "keep.txt").write_text("keep", encoding="utf-8")

    assert wipe.run(assume_yes=True, deep_roots=[str(site)]) == 0

    assert not (site / "src" / ".lazarus").exists()
    assert not (site / "src" / ".lazarus-publish.json").exists()
    assert not (site / "src" / ".lazarus-serve.json").exists()
    assert not (site / "src" / ".lazarus-serve.log").exists()
    assert (site / "src" / "backend" / "app.py").exists()
    assert (site / "keep.txt").exists()
    assert (site / "node_modules" / "pkg").exists()


# ── --uninstall: one command, zero traces ─────────────────────────────

def test_uninstall_runs_pip_after_wiping(fake_home, monkeypatch):
    seen = {}

    class FakeProc:
        returncode = 0

    def fake_run(cmd, check=False):
        seen["cmd"] = cmd
        return FakeProc()

    monkeypatch.setattr(wipe.subprocess, "run", fake_run)
    assert wipe.run(assume_yes=True, uninstall=True) == 0
    assert seen["cmd"] == [sys.executable, "-m", "pip", "uninstall",
                           "-y", "lazarus-cms"]
    assert not (fake_home / ".lazarus").exists()


# ── CLI wiring: new subcommand, old flags untouched ──────────────────

def test_cli_parses_wipe_and_legacy_flags():
    from lazarus.__main__ import _build_parser
    parser = _build_parser()
    legacy = parser.parse_args(["--host", "0.0.0.0", "--port", "6000"])
    assert legacy.command is None          # the serve path, unchanged
    w = parser.parse_args(["wipe", "--yes"])
    assert w.command == "wipe" and w.yes and not w.dry_run
    deep = parser.parse_args(["--port", "5001", "wipe", "--dry-run",
                              "--deep", "/tmp/a", "/tmp/b"])
    assert deep.command == "wipe" and deep.dry_run
    assert deep.deep == ["/tmp/a", "/tmp/b"]


def test_cli_main_dispatches_to_wipe(fake_home, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["lazarus", "wipe", "--yes"])
    from lazarus.__main__ import main
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 0
    assert not (fake_home / ".lazarus").exists()
