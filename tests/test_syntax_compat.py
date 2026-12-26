"""Syntax-compatibility gate: Python 3.10 must always be able to import the package.

TDC-07 (post-audit finding): one f-string in ``quickbuild._page`` kept a
backslash inside its *expression* part (``{' dir=\\"rtl\\"' ...}``). Python 3.12
relaxed that via PEP 701, so the 3.12 leg stayed green, but on Python 3.10 the
whole suite died at collection with ``SyntaxError: f-string expression part
cannot include a backslash`` -- the 3.10 CI leg was permanently red and could
not protect anything.

The real detector for this bug class is the 3.10 CI leg itself (it fails at
collection). This module adds defence-in-depth for 3.12-only environments,
where the modern parser silently accepts the pattern: we re-scan every
``src/`` and ``tests/`` source file with :mod:`tokenize` and reject any
f-string expression that contains a backslash. On Python < 3.12 tokenize does
not expose f-string internals, so the scan is skipped there -- the running
interpreter itself is the detector on those versions.
"""

from __future__ import annotations

import io
import sys
import tokenize
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCAN_DIRS = ("src", "tests")

# Only 3.12+ tokenizers emit FSTRING_START / FSTRING_MIDDLE / FSTRING_END and
# tokenize expression parts as ordinary tokens. 3.10/3.11 cannot see inside an
# f-string, and their *compiler* rejects the pattern outright at import time,
# so skipping the scan there loses no protection.
_FSTRING_AWARE = sys.version_info >= (3, 12)
pytestmark = pytest.mark.skipif(
    not _FSTRING_AWARE,
    reason="tokenize has no f-string internals before 3.12; that host rejects "
    "the pattern at compile time anyway",
)


def _fstring_backslash_lines(source: str) -> list[int]:
    """Line numbers of f-string expression parts containing a backslash.

    While inside an f-string (between FSTRING_START and FSTRING_END), track
    ``{...}`` depth; a STRING token at depth >= 1 whose text contains a
    backslash is exactly what Python < 3.12 refuses to compile.
    """
    bad: list[int] = []
    depth = 0
    in_fstring = 0
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source).readline)
        for tok in tokens:
            if tok.type == tokenize.FSTRING_START:
                in_fstring += 1
            elif tok.type == tokenize.FSTRING_END:
                in_fstring -= 1
                depth = 0
            elif in_fstring > 0:
                if tok.string == "{":
                    depth += 1
                elif tok.string == "}":
                    depth = max(0, depth - 1)
                elif (
                    depth > 0
                    and tok.type == tokenize.STRING
                    and "\\" in tok.string
                ):
                    bad.append(tok.start[0])
    except (tokenize.TokenError, IndentationError):
        pass  # real syntax errors are caught by import/compile elsewhere
    return bad


def test_no_backslash_inside_fstring_expressions() -> None:
    """Regression lock for TDC-07: no f-string expression may hold a backslash.

    A backslash there is a hard SyntaxError on the supported 3.10 floor, so one
    occurrence is enough to silently kill the entire 3.10 leg at collection.
    """
    violations: list[str] = []
    for scan_dir in SCAN_DIRS:
        for py_file in sorted((REPO_ROOT / scan_dir).rglob("*.py")):
            source = py_file.read_text(encoding="utf-8")
            for lineno in _fstring_backslash_lines(source):
                rel = py_file.relative_to(REPO_ROOT)
                violations.append(f"{rel}:{lineno}")
    assert not violations, (
        "f-string expression parts must not contain backslashes "
        f"(SyntaxError on Python 3.10, the supported floor): {violations}"
    )


def test_quickbuild_page_renders_identical_html_for_rtl_and_ltr(monkeypatch) -> None:
    """The dir-attribute hoist must keep the emitted document byte-identical.

    Guards the actual TDC-07 edit site: ``_page`` used to inline
    ``{' dir=\\"rtl\\"' if ctx['rtl'] else ''}`` inside the f-string; the fix
    computes ``dir_attr`` beforehand. Both branches of the conditional must
    still produce the expected document prefix. The body builder is patched
    out so the probe exercises exactly the ``_page`` skeleton, not templates.
    """
    from lazarus.modules import quickbuild as qb

    monkeypatch.setitem(qb._BODIES, "probe", lambda ctx, entry: "<main>x</main>")

    ltr_ctx = {"language": "en", "rtl": False, "site_name": "Compat Probe"}
    rtl_ctx = {"language": "en", "rtl": True, "site_name": "Compat Probe"}
    entry = {"template": "probe", "slug": "p", "title": "P"}

    ltr_doc = qb._page(ltr_ctx, [entry], entry)
    rtl_doc = qb._page(rtl_ctx, [entry], entry)

    assert "<html lang=\"en\"" in ltr_doc
    assert " dir=\"rtl\"" not in ltr_doc
    assert "<html lang=\"en\" dir=\"rtl\">" in rtl_doc
    # Both documents share the same skeleton (head, header, main, footer).
    # The inline script carries localized UI strings, so only the markup
    # before it is compared.
    ltr_markup = ltr_doc.replace("<html lang=\"en\"", "<html").split("<script>")[0]
    rtl_markup = rtl_doc.replace("<html lang=\"en\" dir=\"rtl\"", "<html").split("<script>")[0]
    assert ltr_markup == rtl_markup
