"""
The Lazarus engine: description -> proposal -> blueprint -> program.

Four stages, each a pure step on the one before:

  intake            a conversation that turns a vague request into a brief
  proposal_engine   the brief into ~58 structured answers
  blueprint_engine  those answers into an object model with method contracts
  compiler_engine   the blueprint into an ordered program of instructions

Only the first three call the API. `compiler_engine` is deterministic and
entirely offline: the same blueprint always compiles to byte-identical output,
which is what makes the compiler testable without spending quota.

Inside the CMS, call `use_config(config)` once before anything else so the
engine talks to the endpoint configured in the admin panel:

    from lazarus.engine import use_config
    use_config(config)

Submodules are imported lazily. Importing the engine costs nothing until a
stage is actually used, so the web app starts at the same speed as before.
"""

from __future__ import annotations

from .lib import (
    AIError,
    configure,
    credentials,
    describe_endpoint,
    has_key,
    use_config,
)
from .paths import set_workspace, workspace

__all__ = [
    "AIError",
    "configure",
    "credentials",
    "describe_endpoint",
    "has_key",
    "use_config",
    "set_workspace",
    "workspace",
]
