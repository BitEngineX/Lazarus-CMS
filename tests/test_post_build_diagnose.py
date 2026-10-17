"""
Post-build diagnosis: the build examines its own output and files what it
finds where the repair pass reads it.

The pieces existed -- `runtime.import_check`, the todo ledger,
`Repair.from_todo` -- but nothing ran them together on a finished tree, and
the frontend had no check at all: the owner received a project whose backend
did not import and whose "frontend" was one API document, and program.json
said `done` all the same.

Pinned here:

* `diagnose.diagnose` boots the generated backend, checks the frontend, and
  writes one open todo entry per hard finding into program.json -- the same
  ledger `Repair.from_todo` already acts on;
* a healthy tree diagnoses clean and files nothing;
* every finding names a file the project really has, so repair can act on
  it instead of skipping it.
"""
import json

import pytest

from lazarus.modules import diagnose, projects, toolchain


class FakeProject:
    def __init__(self, base):
        self.src = base / "src"
        self.name = "the shop"
        self.program_path = base / "engine" / "program.json"
        self.blueprint_path = base / "engine" / "blueprint.json"
        self.proposal_path = base / "engine" / "proposal.json"


HEALTHY_BACKEND = {
    "backend/__init__.py": "",
    "backend/app.py": "def create_app():\n    return object()\n",
}

BROKEN_BACKEND = {
    "backend/__init__.py": "",
    "backend/app.py": "import module_that_does_not_exist_xyz\n",
}


def make_project(tmp_path, files, blueprint=True):
    project = FakeProject(tmp_path)
    for relative, text in files.items():
        path = project.src / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")
    project.program_path.parent.mkdir(parents=True, exist_ok=True)
    project.program_path.write_text(json.dumps(
        {"target": {"profile": "flask-react-sqlite"},
         "instructions": [], "todo": []}), "utf-8")
    if blueprint:
        project.blueprint_path.write_text(json.dumps(
            {"ui": {"screens": [{"name": "Home", "route": "/",
                                 "purpose": "landing"}]},
             "api": {"endpoints": []}}), "utf-8")
    return project


def test_a_broken_backend_is_caught_and_filed(tmp_path):
    project = make_project(tmp_path, BROKEN_BACKEND)

    report = diagnose.diagnose(project)

    assert report["ok"] is False
    assert report["backend"]["ok"] is False
    stored = projects.read_json(project.program_path)
    entries = [t for t in stored["todo"]
               if t.get("check") == "backend-imports"]
    assert entries, "the finding must be filed where repair reads it"
    assert entries[0]["status"] == "open"
    where = entries[0]["findings"][0]["where"]
    assert "backend/app.py" in where, \
        f"the finding must name a real file, got {where!r}"


def test_a_healthy_tree_diagnoses_clean_and_files_nothing(tmp_path):
    project = make_project(tmp_path, HEALTHY_BACKEND)
    toolchain.ensure_frontend_pages(project)

    report = diagnose.diagnose(project)

    assert report["ok"] is True
    assert report["backend"]["ok"] is True
    assert report["frontend"]["ok"] is True
    stored = projects.read_json(project.program_path)
    assert not [t for t in stored.get("todo", [])
                if t.get("status") == "open"]


def test_a_missing_frontend_is_filed(tmp_path):
    project = make_project(tmp_path, HEALTHY_BACKEND)

    report = diagnose.diagnose(project)

    assert report["ok"] is False
    assert report["frontend"]["ok"] is False
    stored = projects.read_json(project.program_path)
    checks = [t["check"] for t in stored["todo"]
              if t.get("status") == "open"]
    assert "frontend-pages" in checks


def test_diagnosis_never_files_the_same_finding_twice(tmp_path):
    project = make_project(tmp_path, BROKEN_BACKEND)

    diagnose.diagnose(project)
    diagnose.diagnose(project)

    stored = projects.read_json(project.program_path)
    entries = [t for t in stored["todo"]
               if t.get("check") == "backend-imports"]
    assert len(entries) == 1, "re-running the doctor must not stack entries"


def test_the_backend_check_can_be_skipped_for_a_standalone_frontend_look(
        tmp_path):
    """The build pipeline already gates imports; the wiring passes a flag."""
    project = make_project(tmp_path, BROKEN_BACKEND)

    report = diagnose.diagnose(project, backend=False)

    assert report["backend"] == {}
    assert report["ok"] is False  # the frontend is still missing
    assert report["frontend"]["ok"] is False
