"""
Builder/runner hygiene regressions (T7.12, Issue #19).

Six small honesty fixes, each pinned here:
- a repair path naming a missing module raised StopIteration, which sails
  past every `except AIError` net; now it says what broke;
- a budget spent before the first call read as "no design context";
- the CLI built from an unconfirmed proposal after a warning it then ignored;
- the self-test littered its own package with scratch output;
- the Arabic-script share formula existed twice and could drift;
- a model-graded score wore no label saying so.

All offline; the CLI test never reaches build_blueprint.
"""
import json

import pytest

from lazarus.engine import blueprint_engine as bp
from lazarus.engine import blueprint_runner as runner
from lazarus.engine import proposal_engine as pe
from lazarus.engine import test_runner as tr


# ── 1. StopIteration vs a named error ──────────────────────────────────

def test_rebuild_of_an_unknown_module_says_so():
    data = bp.blank_blueprint()          # architecture preset: modules []

    with pytest.raises(bp.AIError, match="unknown module"):
        bp._rebuild(data, "api:ghost", "reasons")


def test_apply_rebuild_of_an_unknown_module_is_a_usable_reply_failure():
    data = bp.blank_blueprint()

    # KeyError lands in _run_units' unusable-reply net; StopIteration would
    # have escaped it entirely.
    with pytest.raises(KeyError, match="unknown module"):
        bp._apply_rebuild(data, "api:ghost", {})


# ── 2. the budget-zero message ─────────────────────────────────────────

def test_a_spent_budget_does_not_read_as_a_missing_context(tmp_path):
    msgs = []

    with pytest.raises(bp.AIError, match="budget"):
        bp.build_blueprint({}, path=str(tmp_path / "bp.json"),
                           max_calls=0, progress=msgs.append)
    assert not any("keeps failing" in m for m in msgs)


# ── 3. the runner refuses an unconfirmed proposal ──────────────────────

def _proposal_file(tmp_path, confirmed):
    path = tmp_path / "proposal.json"
    path.write_text(json.dumps({
        "user_description": "a shop",
        "user_confirmed": confirmed,
        "confirmed": confirmed,
    }), encoding="utf-8")
    return str(path)


def _run_cli(monkeypatch, argv):
    monkeypatch.setattr("sys.argv", ["blueprint_runner", *argv])
    runner.main()


def test_the_runner_refuses_an_unconfirmed_proposal(monkeypatch, tmp_path):
    proposal = _proposal_file(tmp_path, confirmed=False)

    with pytest.raises(SystemExit) as exc:
        _run_cli(monkeypatch, ["--proposal", proposal,
                               "--out", str(tmp_path / "bp.json")])
    assert "--yes-unconfirmed" in str(exc.value)


def test_the_runner_builds_an_unconfirmed_proposal_only_when_asked(
        monkeypatch, tmp_path):
    proposal = _proposal_file(tmp_path, confirmed=False)
    monkeypatch.setattr(runner, "build_blueprint",
                        lambda *a, **k: bp.blank_blueprint())

    _run_cli(monkeypatch, ["--proposal", proposal,
                           "--out", str(tmp_path / "bp.json"),
                           "--yes-unconfirmed"])


# ── 4/5. the harness's own hygiene ─────────────────────────────────────

def test_the_selftest_output_lives_outside_the_package():
    import lazarus.engine
    package_dir = str(list(lazarus.engine.__path__)[0])
    assert not tr.OUTPUT_DIR.startswith(package_dir), (
        "the self-test writes scratch files into the installed package"
    )


def test_the_script_share_formula_is_single_sourced():
    src = open(tr.__file__, encoding="utf-8").read()
    assert "def _script_share" not in src, "the drift-prone copy is back"
    # and the one surviving copy still behaves
    assert pe._script_ratio("سلام") == 1.0
    assert pe._script_ratio("hello") == 0.0
    assert pe._script_ratio("") == 0.0


# ── 6. the AI-DEPENDENT label ──────────────────────────────────────────

def test_the_score_check_admits_it_is_model_graded():
    src = open(tr.__file__, encoding="utf-8").read()
    assert "AI-DEPENDENT" in src, "the model-graded score lost its label"
