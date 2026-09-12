"""
The stub model, shared by the executor and session tests.

`fake_ask` answers any instruction the compiler can produce with a file of the
right type that contains every substring that instruction's own `test.assertions`
asks for. That is the whole trick behind testing this offline: the compiler
already wrote down what each file must contain, so the check the executor runs
and the file the stub returns come from the same place, and eighty-one
instructions can be driven to `complete` without a single API call.

It is a stub and not a mock. It does not assert on what it was asked -- it reads
the target out of the system prompt the assembler really rendered, so a change
that broke that prompt would break these tests rather than pass them.
"""
import json
import os
import re

import pytest

# The assembler names the file in its system message; see `assembler._system`.
_TARGET = re.compile(r"You write that one file: (.+?)\.?\n")


def target_of(system: str) -> str:
    """The file an assembled system prompt is asking for, or "" for an audit."""
    found = _TARGET.search(system or "")
    return found.group(1) if found else ""


def assertions_for(program: dict, target: str) -> list[str]:
    """Every substring any instruction requires of one file."""
    wanted = []
    for instruction in program.get("instructions") or []:
        writes = instruction.get("writes") or []
        if f"fs:{target}" not in writes:
            continue
        wanted += ((instruction.get("test") or {}).get("assertions") or [])
    return wanted


def file_for(target: str, wanted) -> str:
    """
    A plausible file of `target`'s type containing every string in `wanted`.

    Each type opens with something `executor._STARTERS` recognises and carries
    the assertions in comments, so the file both parses and satisfies its
    checks. The two types with a real parser -- `.py` and `.json` -- have to be
    genuinely valid, not merely to look it.
    """
    ext = os.path.splitext(target)[1].lower()

    if ext == ".json":
        # Assertions become keys, so `"dev"` appears in the rendered file with
        # its quotes intact and the whole thing still parses.
        return json.dumps({w.strip('"'): "1" for w in wanted}, indent=2) + "\n"
    if ext in (".py", ".pyi"):
        noted = "".join(f"# {w}\n" for w in wanted)
        return f"# {target}\n{noted}\n\ndef _stub():\n    return True\n"
    if ext in (".js", ".jsx"):
        noted = "".join(f"// {w}\n" for w in wanted)
        return (f"// {target}\n{noted}\n"
                "export default function Stub(){return null}\n")
    if ext == ".html":
        noted = "".join(f"  <!-- {w} -->\n" for w in wanted)
        return f"<!doctype html>\n<html>\n<body>\n{noted}</body>\n</html>\n"
    if ext == ".css":
        return f"/* {target} */\n" + "".join(f"/* {w} */\n" for w in wanted)
    if ext == ".sql":
        return f"-- {target}\n" + "".join(f"-- {w}\n" for w in wanted)
    if ext == ".md":
        return f"# {target}\n\n" + "".join(f"- {w}\n" for w in wanted)
    # `.txt` is requirements.txt: one package per line, nothing else.
    return "".join(f"{w}\n" for w in wanted) or "Flask\n"


class StubModel:
    """
    A callable with `ask_ai`'s signature that counts what it was asked.

    `answers` overrides the generated file for one target, which is how a test
    arranges a specific failure -- a reply with no file in it, or one missing
    an assertion -- without touching the executor.
    """

    def __init__(self, program, answers=None):
        self.program = program
        self.answers = dict(answers or {})
        self.calls = 0
        self.audits = 0
        self.targets = []

    def __call__(self, prompt, system="", max_tokens=0, **_):
        self.calls += 1
        if "You produce no file" in system:
            self.audits += 1
            return '{"findings": []}'
        target = target_of(system)
        self.targets.append(target)
        if target in self.answers:
            reply = self.answers[target]
            return reply(self.targets.count(target)) if callable(reply) else reply
        return file_for(target, assertions_for(self.program, target))


@pytest.fixture(scope="session")
def reference():
    """
    The reference blueprint compiled to a program, once per test session.

    Compiling is offline and takes a tenth of a second, but it is the same
    eighty-one instructions every time, so paying for it once and deep-copying
    per test keeps the executor tests honest and quick.
    """
    from lazarus.engine import compiler_engine, reference_rom
    blueprint = reference_rom.blueprint()
    return blueprint, compiler_engine.compile_blueprint(blueprint)
