"""
Regression tests for PB-05: schema-corrupt but parseable artifacts.

`load_proposal({"project_proposal": []})` and
`load_blueprint({"progress": []})` used to die with AttributeError --
taking the CLI's --report/--validate-only, the resume path and the CMS
down with a file a hand edit or a bad restore could produce. The new
contract: a structural gate BEFORE any .get/.setdefault, a forensic
`.broken` copy for container-level corruption, and self-healing
normalisation for wrong-typed scalars inside a sane container.
"""
import json

from lazarus.engine import blueprint_store as bstore
from lazarus.engine import proposal_engine as pe


def test_a_proposal_container_with_the_wrong_shape_quarantines(tmp_path):
    path = tmp_path / "proposal.json"
    path.write_text(json.dumps({"project_proposal": []}), "utf-8")

    data = pe.load_proposal(str(path))      # used to raise AttributeError

    blank = pe.blank_proposal()
    assert data["project_proposal"] == blank["project_proposal"]
    broken = tmp_path / "proposal.json.broken"
    assert broken.exists(), "the corrupt bytes must stay recoverable"
    assert json.loads(broken.read_text("utf-8")) == {"project_proposal": []}


def test_a_blueprint_progress_with_the_wrong_shape_quarantines(tmp_path):
    path = tmp_path / "blueprint.json"
    path.write_text(json.dumps({"progress": []}), "utf-8")

    data = bstore.load_blueprint(str(path))  # used to raise AttributeError

    blank = bstore.blank_blueprint()
    assert data["progress"] == blank["progress"]
    broken = tmp_path / "blueprint.json.broken"
    assert broken.exists()
    assert json.loads(broken.read_text("utf-8")) == {"progress": []}


def test_wrong_typed_progress_scalars_self_heal(tmp_path):
    path = tmp_path / "blueprint.json"
    path.write_text(json.dumps({
        "progress": {"completed": "context", "failed": [], "calls_used": "7"},
    }), "utf-8")

    data = bstore.load_blueprint(str(path))

    assert data["progress"]["completed"] == []
    assert data["progress"]["failed"] == {}
    assert data["progress"]["calls_used"] == 7   # string, but int-able


def test_an_unparsable_calls_used_falls_back_to_zero(tmp_path):
    path = tmp_path / "blueprint.json"
    path.write_text(json.dumps({
        "progress": {"completed": [], "failed": {}, "calls_used": {"x": 1}},
    }), "utf-8")

    data = bstore.load_blueprint(str(path))
    assert data["progress"]["calls_used"] == 0


def test_a_healthy_checkpoint_loads_untouched(tmp_path):
    path = tmp_path / "blueprint.json"
    path.write_text(json.dumps({
        "progress": {"completed": ["context"], "failed": {}, "calls_used": 3},
        "design_context": {"project_name": "Same"},
    }), "utf-8")

    data = bstore.load_blueprint(str(path))
    assert data["progress"]["completed"] == ["context"]
    assert data["progress"]["calls_used"] == 3
    assert data["design_context"] == {"project_name": "Same"}
    assert not (tmp_path / "blueprint.json.broken").exists()
