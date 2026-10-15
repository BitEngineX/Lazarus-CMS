"""
The quick-mode profile: the standard stack, minus everything slow.

Fast Mode builds the same Flask + SQLite site with server-side rendering
from the wheel templates -- identical file mappings, identical ISA contract
-- but skips the two network-bound steps that make a standard build take
hours: the virtualenv/pip install and the npm/vite toolchain. Agent C's
`toolchain.build()` quick path reads `NO_VENV` off this module and runs the
site with the interpreter it already has.

Everything except `NAME`, `NO_VENV` and `describe()` is re-exported from
`flask_react_sqlite`, so the compiler, assembler and repair surfaces see
exactly the contract they see for the standard profile. A second stack one
day means a second base profile here, not a fork of the engine.
"""

from __future__ import annotations

from . import flask_react_sqlite as _base

# Re-export the full mapping surface (constants, file-name helpers, Step /
# Remap) so every consumer sees the same contract as the standard profile.
for _name in dir(_base):
    if _name.startswith("_") or _name in ("NAME", "describe"):
        continue
    globals()[_name] = getattr(_base, _name)

# The stack identity. Distinct NAME so a compiled program records which mode
# built it; the underlying stack tokens stay identical to the base profile.
NAME = "flask_react_sqlite_quick"

# Consumed by toolchain.build() (Agent C, card FC): build without creating
# a virtualenv and without invoking npm/vite -- system python + flask/sqlite
# from the lazarus-cms dependency set + server-side rendered templates.
NO_VENV = True


def describe() -> dict:
    """The profile as it is recorded in a compiled program."""
    info = _base.describe()
    info["profile"] = NAME
    info["mode"] = "quick"
    info["no_venv"] = True
    return info
