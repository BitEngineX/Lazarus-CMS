"""
Target profiles.

A profile answers "what does this design look like in *this* stack" - file
paths, type mappings and the standing rules a generator must follow. The
compiler talks to exactly one at a time and never reaches around it, so
adding a second stack later is a new module here rather than a rewrite.
"""

from __future__ import annotations

from . import flask_react_sqlite
from . import quick as flask_react_sqlite_quick

PROFILES = {
    flask_react_sqlite.NAME: flask_react_sqlite,
    flask_react_sqlite_quick.NAME: flask_react_sqlite_quick,
}

DEFAULT = flask_react_sqlite.NAME

# Re-exported so modules can read the protected set without reaching
# into one profile's module by hand.
LAUNCHER_FILE = flask_react_sqlite.LAUNCHER_FILE
PROTECTED_FILES = flask_react_sqlite.PROTECTED_FILES


def available() -> list[str]:
    """Every profile name, sorted - for argparse choices and error messages."""
    return sorted(PROFILES)


def get(name: str = DEFAULT):
    """The profile module by name, or a clear error naming what does exist."""
    try:
        return PROFILES[name]
    except KeyError:
        known = ", ".join(sorted(PROFILES))
        raise KeyError(f"unknown profile {name!r}; available: {known}") from None
