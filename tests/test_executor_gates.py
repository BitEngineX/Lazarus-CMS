"""
The import/decorator gates, held to the NameError classes they exist for.

The zone-3 review proved with executable probes that the gates shipped with
three blind spots and one false positive, all in the exact bug class they
were built to catch:

  * plain `import backend.x.y` was never scanned (only `from X import Y`),
  * a *root* file (no directory) derived an empty package root and skipped
    the absolute-import gate entirely,
  * `from package import submodule` was called "missing" when it worked,
  * a name bound only *inside a function* (`app = Flask(...)` in a factory)
    satisfied the decorator gate, dying at the first real import.

Each test here reproduces one probe, against the real functions, with a real
`Editor` tree, at zero API calls.
"""
import pytest

from lazarus.engine.editor import Editor
from lazarus.modules.executor import (
    _missing_local_imports,
    _missing_local_names,
    _undefined_decorators,
    _undefined_module_names,
)


@pytest.fixture
def ed(tmp_path):
    """A tiny but real project tree: backend package with one service."""
    editor = Editor(str(tmp_path / "proj"))
    editor.create("backend/__init__.py", "")
    editor.create("backend/services/__init__.py", "")
    editor.create("backend/services/blog_service.py",
                  "class BlogService:\n    pass\n")
    return editor


PKG = "backend"


# ─────────────────────── patch 1: plain dotted imports ──────────────────────


def test_a_plain_dotted_import_of_a_ghost_module_is_caught(ed):
    content = "import backend.services.ghost\n\n\ndef handler():\n    return ghost_helper()\n"
    assert _missing_local_imports(
        "backend/app.py", content, ed, PKG) == ["backend/services/ghost"]


def test_a_plain_import_of_a_real_module_passes(ed):
    content = "import backend.services.blog_service\n\n\nrun = blog_service.BlogService\n"
    assert _missing_local_imports("backend/app.py", content, ed, PKG) == []


def test_a_third_party_plain_import_is_not_our_business(ed):
    content = "import sqlalchemy.orm\nimport os\n"
    assert _missing_local_imports("backend/app.py", content, ed, PKG) == []


# ─────────────────────── patch 2: root files ────────────────────────────────


def test_a_root_file_gets_the_absolute_import_gate(ed):
    """
    `serve.py` sits at the project root, so the old derivation (`dirname` of
    its directory) produced an empty package root that matched nothing --
    the gate existed and a whole class of files never touched it.
    """
    content = "from backend.ghost import serve_it\n\nserve_it()\n"
    assert _missing_local_imports(
        "serve.py", content, ed, PKG) == ["backend/ghost"]


def test_a_root_file_with_a_real_import_passes(ed):
    content = "from backend.services.blog_service import BlogService\n"
    assert _missing_local_imports("serve.py", content, ed, PKG) == []


def test_a_root_file_is_also_checked_for_undefined_names(ed):
    """The name-graph gate had the same root-file blind spot."""
    content = "from backend.services.blog_service import Ghost\n"
    assert _missing_local_names(
        "serve.py", content, ed, PKG) == ["Ghost (from backend.services.blog_service)"]


# ─────────────────────── patch 3: submodule imports ─────────────────────────


def test_from_package_import_submodule_is_not_a_false_positive(ed):
    """
    `from backend import services` binds the *submodule*, and it works.
    Failing it meant a checkpoint halted a build on code that imported fine.
    """
    content = "from backend import services\n\nprint(services)\n"
    assert _missing_local_names(
        "backend/app.py", content, ed, PKG) == []


def test_from_package_import_a_ghost_name_is_still_caught(ed):
    content = "from backend import ghost\n"
    assert _missing_local_names(
        "backend/app.py", content, ed, PKG) == ["ghost (from backend)"]


def test_a_name_missing_from_a_real_module_is_still_caught(ed):
    content = "from backend.services.blog_service import NotThere\n"
    assert _missing_local_names(
        "backend/app.py", content, ed, PKG) == [
            "NotThere (from backend.services.blog_service)"]


# ─────────────────────── patch 4: decorator binds ───────────────────────────


FACTORY_APP = '''
def create_app():
    app = Flask(__name__)
    return app


@app.route("/")
def index():
    return "hi"
'''


def test_a_decorator_root_bound_only_inside_a_function_is_flagged():
    assert _undefined_decorators(".py", FACTORY_APP) == ["app"]


def test_a_decorator_root_bound_at_module_level_passes():
    code = ("import flask\n\n"
            "app = flask.Flask(__name__)\n\n\n"
            "@app.route(\"/\")\n"
            "def index():\n    return \"hi\"\n")
    assert _undefined_decorators(".py", code) == []


def test_a_global_declaration_binds_at_module_level():
    """
    `global app` inside an init function is a real module-scope binding and
    the code runs -- flagging it would be a new false positive.
    """
    code = ("_app = None\n\n\n"
            "def init():\n"
            "    global app\n"
            "    app = object()\n\n\n"
            "@app.route(\"/\")\n"
            "def index():\n    return \"hi\"\n")
    assert _undefined_decorators(".py", code) == []


def test_a_star_import_still_keeps_the_gate_quiet():
    code = "from helpers import *\n\n\n@app.route(\"/\")\ndef index():\n    return 1\n"
    assert _undefined_decorators(".py", code) == []


# ─────────────────────── the class B gate: module-level loads ───────────────


def test_a_module_level_ghost_assignment_is_caught():
    """The probe: `bp = admin_blueprint` passed every gate, died at import."""
    code = "bp = admin_blueprint\n"
    assert _undefined_module_names(".py", code) == [
        "admin_blueprint (undefined at module level)"]


def test_a_module_level_use_of_a_real_import_passes():
    code = "from flask import Flask\n\napp = Flask(__name__)\nBLUEPRINTS = [app]\n"
    assert _undefined_module_names(".py", code) == []


def test_builtins_and_dunder_globals_are_not_flagged():
    code = "print(__name__)\nprint(__file__)\nTOTAL = len([1, 2])\n"
    assert _undefined_module_names(".py", code) == []


def test_names_inside_function_bodies_are_not_this_gate_s_business():
    """A function body runs at call time, not import time."""
    code = "def handler():\n    return ghost_local\n"
    assert _undefined_module_names(".py", code) == []


def test_a_conditional_module_level_import_counts_as_bound():
    """Both branches of a module-level `try/except` run at import time; the
    bind is real whichever one the interpreter takes."""
    code = ("try:\n"
            "    import ujson as json\n"
            "except ImportError:\n"
            "    import json\n\n"
            "payload = json.dumps({})\n")
    assert _undefined_module_names(".py", code) == []
