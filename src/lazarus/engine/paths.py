"""
Where the engine reads templates from, and where it writes artifacts to.

Standalone, the engine kept everything beside its own source: the blank
templates, the filled proposal, the compiled program. That works for a script
run out of a checkout and breaks the moment the package is pip installed,
because `site-packages` is normally read only -- and because two projects
would then share one blueprint.

So the two kinds of file are separated:

  * templates  -- shipped inside the package, only ever read
  * artifacts  -- written under a workspace directory outside the package

The workspace follows the CMS convention already set by `core.config`
(`~/.lazarus/`), so a user who knows where their config lives also knows
where their build state lives.
"""

from __future__ import annotations

import os

PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))

# Read-only templates that ship with the package.
TEMPLATE_DIR = os.path.join(PACKAGE_DIR, "json")


def _default_workspace() -> str:
    override = os.environ.get("LAZARUS_WORKSPACE")
    if override:
        return os.path.abspath(os.path.expanduser(override))
    return os.path.join(os.path.expanduser("~"), ".lazarus", "engine")


_workspace = _default_workspace()


def workspace() -> str:
    """The directory the engine writes into."""
    return _workspace


def set_workspace(path: str) -> None:
    """
    Point the engine at a different workspace.

    Used to give each project its own build state, and by the tests to keep
    their artifacts out of the real one.
    """
    global _workspace
    _workspace = os.path.abspath(os.path.expanduser(path))


def artifact(*parts: str) -> str:
    """
    A path inside the workspace. The directory is *not* created here.

    The engine's one writer, `proposal_engine._atomic_write` (which
    `compiler_engine` and `blueprint_engine` import from there), already
    creates its parent directory, so doing it here too would mean merely
    importing the engine creates directories -- which would make
    `set_workspace` in a test leave litter in the real workspace.

    Note that modules bind their default paths from this at import time. That
    is fine for the defaults, which exist for the standalone CLI; a caller
    that changes the workspace afterwards is expected to pass explicit paths,
    which is what the CMS does anyway since it keeps one workspace per project.
    """
    return os.path.join(_workspace, *parts)


def template(name: str) -> str:
    """A path to a shipped template."""
    return os.path.join(TEMPLATE_DIR, name)
