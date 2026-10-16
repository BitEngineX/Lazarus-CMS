"""
CORE-PERSIST-003 regression: the config's recovery artifacts are secrets too.

Audit probe (docs/audit/subreports/01-core-persistence.md): with the stock
umask 022, a syntactically broken config was quarantined to
`config.json.broken` with `write_text` -- 0644 on disk -- carrying whatever
the live config held: the provider API key, the session secret_key, the
password hash. The temp half of the finding (a fixed `.json.tmp` written
world-readable before its chmod) was closed by CORE-PERSIST-002's
`atomic_write_text`; this pins the other half: the quarantine backup, and
every weak artifact an older version may have left behind.

Everything in ~/.lazarus that can carry config secrets must be 0700 (the
directory) / 0600 (the files) on creation and after startup migration --
independent of the process umask.
"""
import json
import os
import stat

import pytest

from lazarus.core.config import Config

pytestmark = pytest.mark.skipif(
    os.name != "posix", reason="POSIX permission bits")

SECRET_KEY = "sk-demo-quarantine-secret"


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    old = os.umask(0o022)  # the audit's reproduction umask
    yield tmp_path
    os.umask(old)


def mode_of(path):
    return stat.S_IMODE(os.stat(path).st_mode)


def _seed_config_with_secret(home):
    """A completed setup whose live config holds an API key."""
    config = Config()
    config.data["api"]["key"] = SECRET_KEY
    config.save()
    return config


def test_quarantine_backup_is_0600_under_hostile_umask(home):
    """The .broken copy can carry the secret, so it must carry the policy."""
    _seed_config_with_secret(home)
    live = home / ".lazarus" / "config.json"
    live.chmod(0o644)
    # The audit's breakage: a truncation. The quarantined bytes are the
    # pre-breakage document -- the API key still inside them.
    text = live.read_text("utf-8")
    live.write_text(text[:len(text) // 2], "utf-8")

    config = Config()                              # quarantines on load
    broken = home / ".lazarus" / "config.json.broken"
    assert broken.exists(), "the broken bytes must be quarantined"
    assert SECRET_KEY in broken.read_text("utf-8"), \
        "the backup holds the truncated document with its secrets"
    assert mode_of(broken) == 0o600, \
        f"quarantine backup must be 0600, got {oct(mode_of(broken))}"
    assert config.data["is_first_run"], "recovery comes back as first run"


def test_preexisting_weak_broken_file_is_migrated(home):
    """A 0644 .broken left by an older version is hardened at startup."""
    base = home / ".lazarus"
    base.mkdir(parents=True, exist_ok=True)
    broken = base / "config.json.broken"
    broken.write_text("{old corrupt secret", "utf-8")
    broken.chmod(0o644)

    Config()

    assert mode_of(broken) == 0o600


def test_preexisting_weak_config_and_tmp_are_migrated(home):
    """A 0644 live config and a stray 0644 temp are hardened at startup."""
    base = home / ".lazarus"
    base.mkdir(parents=True, exist_ok=True)
    live = base / "config.json"
    live.write_text(json.dumps({
        "username": "ali",
        "password_hash": "pbkdf2_sha256$260000$ab$cd",
        "secret_key": "s" * 64,
        "is_first_run": False,
    }), "utf-8")
    live.chmod(0o644)
    stray = base / "config.json.tmp"
    stray.write_text("{half written", "utf-8")
    stray.chmod(0o644)

    Config()

    assert mode_of(live) == 0o600
    assert mode_of(stray) == 0o600


def test_base_dir_is_0700_when_config_creates_it_first(home):
    """The shared ~/.lazarus dir gets the private mode even when Config,
    not Memory, is the first thing to create it in a process."""
    config = _seed_config_with_secret(home)
    assert mode_of(config.base_dir) == 0o700
