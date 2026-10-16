"""
CMP-UI-001 -- the UI contract promised a primitives package that never existed.

The audit's repro: the compiled program tells every component and page to
import its base components from `frontend/src/ui/`, the bootstrap writes only
`tokens.css` and `contract.md` (Markdown), and zero `.jsx/.js` files are ever
emitted for the 28 primitives the contract names. A generated site that
follows its own rules cannot build: every `import { Button } from
'../ui/Button'` points at a hole.

The fix keeps three guarantees:

1. the primitives package is REAL and engine-authored -- deterministic
   sources shipped by the profile, written to disk before the first
   instruction runs (no model call, no nondeterminism, resume-safe);
2. the dependency is recorded -- every frontend instruction that reads the
   frozen design reads `const:ui_primitives` too, and a manifest.json is the
   machine-readable twin of contract.md;
3. import resolution is a mandatory gate -- the frontend checkpoint scans
   every .jsx for `../ui/Name` imports and fails the build on a primitive
   the package does not ship, exactly like the Python ghost-module gate.
"""
import json

import pytest

from conftest import StubModel
from lazarus.engine import compiler_engine, profiles
from lazarus.engine.isa import check_protection
from lazarus.engine.profiles.flask_react_sqlite import (
    UI_DIR,
    UI_INDEX_FILE,
    UI_MANIFEST_FILE,
    BASE_COMPONENTS,
)
from lazarus.modules import executor, projects
from lazarus.modules.executor import _missing_ui_imports


# ─────────────────────────── 1. the package is real ────────────────────────


def test_the_profile_ships_every_base_component_as_a_real_file():
    """All 28 primitives exist as sources, plus barrel and manifest."""
    sources = profiles.get(profiles.DEFAULT).ui_primitive_sources()
    for name in sorted(BASE_COMPONENTS):
        path = f"{UI_DIR}/{name}.jsx"
        assert path in sources, f"{name} is named by the contract but not shipped"
        assert "export" in sources[path], f"{path} has no export"
    assert UI_INDEX_FILE in sources
    assert UI_MANIFEST_FILE in sources


def test_the_package_is_engine_authored_and_deterministic():
    """Two calls, identical bytes -- no model, no clock, no dict-order drift."""
    profile = profiles.get(profiles.DEFAULT)
    assert profile.ui_primitive_sources() == profile.ui_primitive_sources()


def test_the_manifest_is_the_machine_readable_twin_of_the_contract():
    """manifest.json parses and names every primitive with its file."""
    sources = profiles.get(profiles.DEFAULT).ui_primitive_sources()
    manifest = json.loads(sources[UI_MANIFEST_FILE])
    shipped = {c["name"] for c in manifest["components"]}
    assert shipped == set(BASE_COMPONENTS)
    for c in manifest["components"]:
        assert c["file"] == f"src/ui/{c['name']}.jsx"


# ──────────────────── 2. the dependency is recorded ────────────────────────


def test_frontend_instructions_read_the_primitives_fact(reference):
    """Every draft that writes a screen (.jsx) reads const:ui_primitives."""
    blueprint, program = reference
    for inst in program["instructions"]:
        target = next((w[3:] for w in inst.get("writes") or []
                       if w.startswith("fs:")), "")
        if inst.get("section") == "bootstrap":
            continue  # main.jsx scaffolding does not import primitives
        # only the screen-building opcodes compose the primitives -- the
        # release router table, api modules and seeds do not import them
        if inst.get("op") not in ("EMIT_PAGE", "EMIT_COMPONENT",
                                  "EMIT_ADMIN_PAGE", "EMIT_ADMIN_SHELL"):
            continue
        reads = inst.get("reads") or []
        assert "const:ui_primitives" in reads, (
            f"{inst['label']} builds on the ui package but does not "
            f"declare the dependency: {reads}")


def test_the_compiler_writes_the_primitives_fact_once(reference):
    """One writer for the const -- the protection rule needs exactly one."""
    _, program = reference
    writers = [i["addr"] for i in program["instructions"]
               if "const:ui_primitives" in (i.get("writes") or [])]
    assert len(writers) == 1


# ──────────────── 3. the executor materializes the package ─────────────────


class FakeConfig:
    def __init__(self, base):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": "k", "model": "m"}}


@pytest.fixture
def project(tmp_path):
    return projects.get(FakeConfig(tmp_path), "ui package").activate()


@pytest.fixture
def blueprint(reference):
    return reference[0]


@pytest.fixture
def program(reference):
    return reference[1]


def test_a_standard_run_writes_the_real_primitives(project, blueprint, program):
    """After a run, frontend/src/ui holds every primitive -- on disk."""
    import copy
    ex = executor.Executor(project, ask=StubModel(program),
                           blueprint=blueprint,
                           program=copy.deepcopy(program))
    ex.run()
    for name in sorted(BASE_COMPONENTS):
        assert (project.src / "frontend" / "src" / "ui" / f"{name}.jsx").is_file(), \
            f"{name}.jsx was never written"
    assert (project.src / "frontend" / "src" / "ui" / "manifest.json").is_file()
    assert (project.src / "frontend" / "src" / "ui" / "index.js").is_file()


def test_materializing_twice_is_a_no_op(project, blueprint, program):
    """Resume-safe: an existing package is not rewritten or duplicated."""
    import copy
    ex = executor.Executor(project, ask=StubModel(program),
                           blueprint=blueprint,
                           program=copy.deepcopy(program))
    ex.run()
    button = project.src / "frontend" / "src" / "ui" / "Button.jsx"
    stamp = button.read_text(encoding="utf-8")
    ex2 = executor.Executor(project, ask=StubModel(program),
                            blueprint=blueprint,
                            program=copy.deepcopy(program))
    ex2._materialize_ui_package()
    assert button.read_text(encoding="utf-8") == stamp


# ───────────────── 4. import resolution is a mandatory gate ────────────────


@pytest.fixture
def ed(tmp_path):
    from lazarus.engine.editor import Editor
    editor = Editor(str(tmp_path / "proj"))
    profile = profiles.get(profiles.DEFAULT)
    for path, source in profile.ui_primitive_sources().items():
        editor.create(path, source)
    return editor


def test_a_page_importing_shipped_primitives_resolves(ed):
    page = ("import { Button } from '../ui/Button';\n"
            "import { Card } from '../ui/Card';\n"
            "export default function Home() { return null; }\n")
    assert _missing_ui_imports("frontend/src/pages/Home.jsx", page, ed) == []


def test_a_ghost_primitive_is_flagged(ed):
    page = ("import { NotAComponent } from '../ui/NotAComponent';\n"
            "export default function Home() { return null; }\n")
    missing = _missing_ui_imports("frontend/src/pages/Home.jsx", page, ed)
    assert any("NotAComponent" in m for m in missing)


def test_a_ghost_primitive_fails_the_frontend_checkpoint(ed):
    """The gate is wired into the checkpoint: the instruction is FAILED."""
    from lazarus.engine.editor import Editor
    editor = Editor(str(ed.root))
    page = ("import { Ghost } from '../ui/Ghost';\n"
            "export default function X() { return null; }\n")
    editor.create("frontend/src/pages/X.jsx", page)
    ex = executor.Executor.__new__(executor.Executor)
    ex.editor = editor
    ex.program = {"instructions": [], "target": {"profile": "flask_react_sqlite"}}
    ex.job = None
    ex._log = lambda *a, **k: None
    ex.profile = profiles.get(profiles.DEFAULT)
    instruction = {"addr": 1, "op": "EMIT_PAGE", "section": "frontend",
                   "label": "frontend.page.x", "file": "frontend/src/pages/X.jsx",
                   "status": "done", "writes": ["fs:frontend/src/pages/X.jsx"]}
    ex._ui_import_gate([instruction])
    assert instruction["status"] == "failed"
    assert "Ghost" in instruction["note"]


def test_a_custom_component_import_is_not_this_gate_s_business(ed):
    """Custom components live in src/components and are planned by the
    compiler -- the ui gate only refuses holes in the ui package."""
    ed.create("frontend/src/components/PriceTag.jsx", "export default () => null\n")
    page = ("import PriceTag from '../components/PriceTag';\n"
            "export default function X() { return <PriceTag />; }\n")
    assert _missing_ui_imports("frontend/src/pages/X.jsx", page, ed) == []


# ─────────────── 5. the package is frozen after bootstrap ──────────────────


def test_no_instruction_may_write_into_the_ui_package(reference):
    """A second pass claiming Button.jsx is a protection violation -- the
    primitives are engine-authored, the model may not rewrite them."""
    _, program = reference
    rogue = {
        "addr": max(i["addr"] for i in program["instructions"]) + 1,
        "op": "EMIT_COMPONENT", "section": "frontend",
        "label": "frontend.component.rewrite", "file": f"{UI_DIR}/Button.jsx",
        "status": "pending",
        "writes": [f"fs:{UI_DIR}/Button.jsx"], "reads": [],
    }
    problems = check_protection(program["instructions"] + [rogue])
    assert any("Button.jsx" in p for p in problems), problems
