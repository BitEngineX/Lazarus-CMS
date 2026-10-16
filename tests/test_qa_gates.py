"""QA gate: the global xfail ban (audit finding TDC-01, [S06]).

TDC-01 proved a security regression lock can be fail-open: the API-key
exfiltration test in test_web_security.py slept under a non-strict xfail
marker, XPASSed with exit 0, and CI would have stayed green even if the
app.py destination guard regressed. This file makes that failure mode
impossible to reintroduce, on two layers:

  1. xfail_strict=true in pyproject -- any XPASS is a suite failure, so
     a marker that outlives its fix can never silently soften a lock;
  2. zero xfail markers anywhere in tests/ or src/ -- a regression lock
     must be a plain test, and "temporarily disabled" is not a state CI
     may express: fix the code or delete the test, never mark it.

Removing or editing this file requires QA (external team 4) sign-off.
"""
import re
from pathlib import Path

# The suite's shared pyproject parser (stdlib tomllib on 3.11+, tomli
# backport below) -- same pattern test_web_security.py uses for fixtures.
from test_web import _load_pyproject

_ROOT = Path(__file__).resolve().parents[1]
# Matches both API shapes: `pytest.mark.xfail(...)` and `pytest.xfail(...)`.
_XFAIL_USAGE = re.compile(r"pytest\s*\.\s*(?:mark\s*\.\s*)?xfail\b")


def test_pyproject_declares_xfail_strict():
    """The XPASS=failure policy is enforced by config, not convention.

    This is the CI half of TDC-01's remediation: `pytest -q` in ci.yml
    reads this ini option, so an unexpected pass fails the suite (and the
    gate) instead of exiting 0 behind a stale marker.
    """
    data = _load_pyproject().loads(
        (_ROOT / "pyproject.toml").read_text("utf-8"))
    ini = data["tool"]["pytest"]["ini_options"]
    assert ini.get("xfail_strict") is True, (
        "pyproject lost xfail_strict=true -- the XPASS=failure policy "
        "(TDC-01) is off and stale markers would pass silently again")


def test_no_xfail_markers_remain_in_the_repo():
    """Zero xfail usage in tests/ and src/ -- locks are plain tests.

    The audit probe for TDC-01 (targeted run reporting "1 xpassed" with
    exit 0) can only come back if a marker reappears somewhere; this guard
    turns that event into a red suite at collection time instead of a
    green one. The file itself is excluded so this docstring is not an
    offender.
    """
    offenders = []
    for base in ("tests", "src"):
        for path in sorted((_ROOT / base).rglob("*.py")):
            if path.name == Path(__file__).name:
                continue
            if _XFAIL_USAGE.search(path.read_text("utf-8")):
                offenders.append(str(path.relative_to(_ROOT)))
    assert offenders == [], (
        "xfail usage found -- a marked-away test is a lie CI tells; fix "
        "the code or delete the test, never mark it: %s" % offenders)
