"""
Regression tests for CORE-PERSIST-004: valid JSON, invalid shape.

`config.json == []` used to reach `_migrate()` and die on the first
`.get` -- taking app startup down with it, because create_app builds a
Config immediately. In memory, a hand-edited facts record
(`{"bad": "not-a-record"}`) TypeError'd every consumer that indexed it.
These tests pin the new contract: shape gates before any `.get`, and a
recoverable quarantine/fallback instead of a crash.
"""
import json

import pytest

from lazarus.core import config as core_config
from lazarus.core import memory as core_memory


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    return tmp_path / ".lazarus"


# ══════════════════════════════════════════════════════════════════════
#  config: the root shape gate
# ══════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize("payload", ["[]", "null", '"a string"', "3"])
def test_a_root_that_is_not_an_object_boots_as_first_run(home, payload):
    cfg_file = home / "config.json"
    home.mkdir(parents=True, exist_ok=True)
    cfg_file.write_text(payload, "utf-8")

    cfg = core_config.Config()          # used to raise AttributeError

    assert isinstance(cfg.data, dict)
    assert cfg.data["is_first_run"] is True
    # The alien bytes are quarantined, not silently destroyed: recoverable.
    broken = home / "config.json.broken"
    assert broken.exists()
    assert broken.read_text("utf-8") == payload


def test_a_sensitive_container_with_the_wrong_type_is_normalized(home):
    home.mkdir(parents=True, exist_ok=True)
    (home / "config.json").write_text(json.dumps({
        "username": "usr_abc",
        "password_hash": "sha256$1$ab$cd",
        "api": "not a dict",
        "models": "not a list",
        "fast_mode": {"stage_budgets": "not a dict"},
        "trust_proxy": "yes please",
    }), "utf-8")

    cfg = core_config.Config()

    assert isinstance(cfg.data["api"], dict)
    assert set(cfg.data["api"]) >= {"url", "key", "model"}
    assert cfg.data["models"] == []
    assert isinstance(cfg.data["fast_mode"]["stage_budgets"], dict)
    assert cfg.data["trust_proxy"] is True


def test_models_keeps_only_well_formed_entries(home):
    home.mkdir(parents=True, exist_ok=True)
    (home / "config.json").write_text(json.dumps({
        "models": [{"name": "a", "url": "u", "key": "k"}, "junk", 7],
    }), "utf-8")

    cfg = core_config.Config()
    assert cfg.data["models"] == [{"name": "a", "url": "u", "key": "k"}]


# ══════════════════════════════════════════════════════════════════════
#  memory: the facts record gate
# ══════════════════════════════════════════════════════════════════════


def test_a_malformed_fact_record_no_longer_typeerrors(home):
    memory = core_memory.Memory()
    memory.facts_file.write_text(
        json.dumps({"bad": "not-a-record", "good": {"value": 42}}), "utf-8")

    assert memory.get_all_facts() == {"good": 42}   # used to TypeError
    assert memory.get_fact("bad") is None
    assert memory.get_fact("good") == 42


def test_a_facts_root_that_is_not_an_object_is_empty(home):
    memory = core_memory.Memory()
    memory.facts_file.write_text("[]", "utf-8")
    assert memory.get_all_facts() == {}


def test_the_next_save_persists_the_cleaned_record_set(home):
    memory = core_memory.Memory()
    memory.facts_file.write_text(
        json.dumps({"bad": "not-a-record"}), "utf-8")

    memory.save_fact("tone", "formal")

    facts = json.loads(memory.facts_file.read_text("utf-8"))
    assert facts == {"tone": {"value": "formal", "time": facts["tone"]["time"]}}
