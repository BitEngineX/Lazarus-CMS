"""
Extraction tests: a model reply becomes exactly one file.

These replace `test_tools.py`, which tested the same lesson against the demo's
three hardcoded types (`extract_html`, `extract_css`, `extract_js`). The engine
writes fifty-eight files across eight extensions, so the question is no longer
"is this HTML" but "where does a `.py` file start and where does it end". The
failure mode is unchanged and still the reason this is tested at all: whatever
comes back is written to disk verbatim, so a sentence of English above the
first `import` is a syntax error sixty calls before anyone notices.
"""
import pytest

from lazarus.modules.executor import check_file, extract_code

PY = "import os\n\n\ndef main():\n    return True\n"
JSX = "import React from 'react'\n\nexport default function App(){return null}\n"


# ===== fences =====

def test_fenced_python():
    reply = f"Here you go:\n```python\n{PY}```\nHope that helps!"
    code = extract_code(reply, "backend/app.py")
    assert code.startswith("import os")
    assert "Here you go" not in code
    assert "Hope that helps" not in code


def test_unclosed_fence_still_yields_the_file():
    """A reply cut off at the token limit never closes its fence."""
    assert extract_code(f"```python\n{PY}", "app.py").startswith("import os")


def test_largest_block_wins_over_a_quoted_snippet():
    """Models quote a two-line example before writing the real file."""
    reply = ("First, note the import style:\n```python\nimport os\n```\n"
             f"Now the file:\n```python\n{PY}```")
    code = extract_code(reply, "backend/app.py")
    assert "def main" in code


def test_language_tag_picks_the_right_block():
    """A shell snippet beside the file must not be mistaken for the file."""
    reply = ("Run this first:\n```bash\npip install flask flask-cors "
             "flask-sqlalchemy python-dotenv gunicorn\n```\n"
             f"```python\n{PY}```")
    assert extract_code(reply, "backend/app.py").startswith("import os")


# ===== no fence: the extension decides =====

@pytest.mark.parametrize("target,body,first", [
    ("backend/app.py", PY, "import os"),
    ("frontend/src/App.jsx", JSX, "import React"),
    ("frontend/package.json", '{\n  "name": "app"\n}\n', "{"),
    ("frontend/index.html", "<!doctype html>\n<html></html>\n", "<!doctype"),
    ("frontend/src/index.css", ":root { --a: 1px; }\n", ":root"),
])
def test_prose_above_the_file_is_dropped(target, body, first):
    assert extract_code(f"Sure! Here is the file.\n\n{body}",
                        target).startswith(first)


def test_persian_prose_above_the_file_is_dropped():
    assert extract_code(f"این فایل مدل کاربر است:\n\n{PY}",
                        "backend/models/user.py").startswith("import os")


def test_a_comment_is_a_file_and_not_prose():
    """`# ...` opens a real Python file. Cutting it would lose a line."""
    reply = "# user model\nimport os\n"
    assert extract_code(reply, "backend/models/user.py").startswith("# user model")


# ===== trailing prose: the parser decides =====

def test_trailing_prose_is_trimmed_until_python_parses():
    reply = PY + "\nThat completes the application factory.\n"
    code = extract_code(reply, "backend/app.py")
    assert "That completes" not in code
    assert code.rstrip().endswith("return True")


def test_trailing_prose_is_trimmed_until_json_parses():
    reply = '{\n  "name": "app"\n}\nLet me know if you need scripts added.\n'
    code = extract_code(reply, "frontend/package.json")
    import json
    assert json.loads(code)["name"] == "app"


def test_an_unparseable_file_is_returned_rather_than_shredded():
    """
    Trimming stops when it stops helping.

    Walking lines off a file that has a syntax error in the middle would keep
    going until nothing was left; `check_file` is what rejects it, and it can
    only name the error if the text survives to reach it.
    """
    broken = "def main(:\n    pass\n"
    assert extract_code(broken, "app.py").strip() == broken.strip()


# ===== junk =====

@pytest.mark.parametrize("reply", ["", None, "   \n  \n"])
def test_empty_replies_yield_nothing(reply):
    assert extract_code(reply, "app.py") == ""


def test_a_refusal_is_caught_by_the_check_not_the_extractor():
    """
    The extractor keeps text it cannot classify; the check rejects it.

    Splitting it this way is deliberate. An extractor that returned "" for
    anything unrecognised would silently discard files whose opening line is
    merely unusual, and the build would report a missing file with no reason.
    """
    reply = "I cannot help with that request."
    fatal, _ = check_file({}, extract_code(reply, "app.py"), "app.py")
    assert fatal and "does not parse" in fatal[0]


# ===== check_file =====

def test_missing_assertions_are_suspect_not_fatal():
    """One missing substring must not throw away a file that parses."""
    instruction = {"test": {"kind": "static",
                            "assertions": ["create_app", "CORS"]}}
    fatal, soft = check_file(instruction, PY, "backend/app.py")
    assert fatal == []
    assert soft and "create_app" in soft[0] and "CORS" in soft[0]


def test_satisfied_assertions_are_clean():
    code = "def create_app():\n    CORS(app)\n"
    instruction = {"test": {"kind": "static",
                            "assertions": ["create_app", "CORS"]}}
    assert check_file(instruction, code, "backend/app.py") == ([], [])


def test_an_empty_reply_is_fatal():
    fatal, soft = check_file({}, "", "backend/app.py")
    assert fatal == ["the reply contained no file"]


def test_a_file_with_no_parser_is_judged_on_assertions_alone():
    """`.jsx` has no parser here, so a JSX file is never called broken."""
    instruction = {"test": {"kind": "static", "assertions": ["export default"]}}
    fatal, soft = check_file(instruction, JSX, "frontend/src/App.jsx")
    assert (fatal, soft) == ([], [])
