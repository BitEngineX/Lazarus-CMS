"""
Lazarus Engine - the instruction set architecture.

`blueprint_engine` produces a description of a program. This module defines the
machine that can execute one. It is pure specification: no API calls, no file
generation, no policy about any particular technology stack. It answers three
questions and nothing else - what an address is, what an opcode is, and what
makes an instruction legal.

The design follows the levels-of-abstraction idea in Tanenbaum's *Structured
Computer Organization*. The blueprint is level 0 (ROM), this file is level 1
(the ISA), `compiler_engine` schedules for it at level 2, and the website the
instructions build is level 3.

The single most important rule here is borrowed from load/store architectures
in Patterson & Hennessy: an instruction touches memory ONLY through its declared
`reads` and `writes`. Nothing is implicit. That is what makes the dependency
graph derivable rather than hand-written - if a compiler had to guess what an
instruction depended on, the schedule would be a guess too.

Memory is split into four segments, each with a protection rule:

    rom:    the blueprint. Read-only, always, by anyone.
    const:  frozen ground truth - the target profile, design tokens, the
            component contract. Written once by one designated owner, then
            never again.
    ram:    the symbol table. What has been built so far, what it exported.
    fs:     the generated project. Write-once; a second pass at the same file
            must be an explicit EXTEND of the first.

The `const:` rule is not bookkeeping. It is the mechanism that stops a language
model rewriting the design system on its way past - by the time any UI
instruction runs, the tokens it must obey are in a segment it has no write
permission for, and `check_protection` refuses to emit a program where that is
not true.
"""

from __future__ import annotations

import re
from typing import NamedTuple


class ISAError(Exception):
    """An instruction, address or program violates the architecture."""


# ══════════════════════════════════════════════════════════════════════
#  Memory
# ══════════════════════════════════════════════════════════════════════

SEGMENTS = ("rom", "const", "ram", "fs")

# Written by nobody: the blueprint is an input, and an instruction that could
# edit its own specification could quietly redefine what "done" means.
READ_ONLY = ("rom",)

# Populated by the compiler before execution starts, so no instruction owns
# them either. `const:profile` is known at compile time - it is the whole
# reason the compiler can remap types deterministically.
PRELOADED = ("const:profile",)

# Frozen after their one designated writer runs. The value is the only opcode
# allowed to write that address, and it may do so exactly once.
CONST_OWNER = {
    "const:tokens": "EMIT_TOKENS",
    "const:ui_contract": "EMIT_UI_CONTRACT",
    # CMP-UI-001: the real primitives package ships with the engine; the
    # contract instruction is the one writer that anchors its dependency.
    "const:ui_primitives": "EMIT_UI_CONTRACT",
}

# CMP-UI-001: the ui primitives package is engine-authored bootstrap output
# (profile.ui_primitive_sources writes it before the first instruction runs).
# No instruction may write into it -- the one historical exception is the
# contract document itself, written by EMIT_UI_CONTRACT during bootstrap.
UI_PACKAGE_PREFIX = "frontend/src/ui/"
UI_CONTRACT_WRITER_OP = "EMIT_UI_CONTRACT"

_ADDRESS_RE = re.compile(r"^(rom|const|ram|fs):([A-Za-z0-9_][A-Za-z0-9_./-]*)$")


class Address(NamedTuple):
    segment: str
    path: str

    def __str__(self) -> str:
        return f"{self.segment}:{self.path}"


def parse_address(text: object) -> Address:
    """
    Split `rom:class.Category` into its segment and path.

    Raises rather than returning None: an unparseable address is a compiler
    bug, and letting it through as a silent no-match would produce a program
    with a missing dependency edge - which is worse than not compiling.
    """
    if not isinstance(text, str):
        raise ISAError(f"address must be a string, got {type(text).__name__}")
    match = _ADDRESS_RE.match(text.strip())
    if not match:
        raise ISAError(f"malformed address: {text!r}")
    segment, path = match.group(1), match.group(2)
    if ".." in path:
        raise ISAError(f"address may not traverse upwards: {text!r}")
    if segment == "fs":
        if path.startswith("/"):
            raise ISAError(f"fs address must be project-relative: {text!r}")
        # ISA-PATH-004: one file, one spelling. The regex alone accepted
        # `fs:backend//app.py` and `fs:backend/./app.py` as legal addresses
        # while the Editor canonicalized both onto `backend/app.py` -- two
        # addresses to the protection rules, one file on disk, and the
        # collision surfaced late as "already exists". Only the canonical
        # spelling parses; anything else fails the program at compile time.
        if ("//" in path or "/./" in path or path.startswith("./")
                or path.endswith("/.") or path.endswith("/")):
            raise ISAError(f"fs address is not canonical (single slashes, "
                           f"no '.' segments, no trailing slash): {text!r}")
    return Address(segment, path)


def segment_of(text: str) -> str:
    return parse_address(text).segment


def is_writable(text: str) -> bool:
    """False for anything no instruction may ever write."""
    address = parse_address(text)
    return address.segment not in READ_ONLY and str(address) not in PRELOADED


# ══════════════════════════════════════════════════════════════════════
#  Opcodes
# ══════════════════════════════════════════════════════════════════════

# Schedule order. A section is a coarse barrier: nothing in `backend` is
# scheduled before everything in `data`, because a repository that imports a
# model the model file does not have yet is the single most common way these
# generations fall apart. Within a section the topological sort decides.
SECTIONS = ("bootstrap", "data", "backend", "frontend", "admin", "release")

# What an instruction produces, which decides how it is verified.
#   file     writes one fs: path; a model can be asked to produce it
#   memory   records a fact in ram:/const:; no file of its own
#   check    runs a quality gate and files TODOs
#   barrier  produces nothing; refuses to pass until the section is green
EFFECTS = ("file", "memory", "check", "barrier")


class Op(NamedTuple):
    name: str
    section: str | None      # None: the compiler assigns it
    effect: str
    summary: str
    tokens: int              # rough output budget, used to decide splitting


def _op(name, section, effect, summary, tokens=1200) -> Op:
    return Op(name, section, effect, summary, tokens)


OPCODES: dict[str, Op] = {op.name: op for op in (
    # ── bootstrap ─────────────────────────────────────────────────────
    _op("INIT_REPO", "bootstrap", "file",
        "repository layout, .gitignore, README", 900),
    _op("INIT_BACKEND", "bootstrap", "file",
        "backend application factory and configuration", 1400),
    _op("INIT_DB", "bootstrap", "file",
        "database engine, session and declarative base", 1000),
    _op("INIT_FRONTEND", "bootstrap", "file",
        "frontend scaffold, build config, dev proxy", 1200),
    _op("EMIT_TOKENS", "bootstrap", "file",
        "design tokens - the single source of visual truth", 1600),
    _op("EMIT_UI_CONTRACT", "bootstrap", "file",
        "the prop contract every base component must honour", 1800),

    # ── data ──────────────────────────────────────────────────────────
    _op("EMIT_SCHEMA", "data", "file",
        "physical schema for one table", 1000),
    _op("EMIT_MIGRATION", "data", "file",
        "one ordered migration", 900),
    _op("EMIT_MODEL", "data", "file",
        "the persistence model for one entity class", 1200),
    _op("EMIT_SEED", "data", "file",
        "seed data for a first run", 1000),

    # ── backend ───────────────────────────────────────────────────────
    _op("EMIT_REPOSITORY", "backend", "file",
        "one repository class", 1600),
    _op("EMIT_SERVICE", "backend", "file",
        "one service class carrying the business rules", 2200),
    _op("EMIT_DTO", "backend", "file",
        "one serializer / data transfer object", 1200),
    _op("EMIT_UTIL", "backend", "file",
        "one shared helper, value object or enum module", 1200),
    _op("EMIT_ROUTE", "backend", "file",
        "the HTTP routes of one module", 2400),
    _op("EMIT_MIDDLEWARE", "backend", "file",
        "authentication, error handling, CORS policy", 1600),
    _op("REGISTER_ROUTE", "backend", "file",
        "wire every route module into the application", 900),

    # ── frontend ──────────────────────────────────────────────────────
    _op("EMIT_API_CLIENT", "frontend", "file",
        "the typed client for one backend module", 1400),
    _op("EMIT_COMPONENT", "frontend", "file",
        "one presentational component", 1600),
    _op("EMIT_PAGE", "frontend", "file",
        "one routed page", 2400),

    # ── release ───────────────────────────────────────────────────────
    # The router belongs here rather than with the pages: it has to name the
    # admin routes too, and admin is scheduled after frontend. A router written
    # in the frontend section would either be missing half the site or would
    # drag the whole admin section forward in front of the pages it depends on.
    _op("EMIT_ROUTER", "release", "file",
        "the route table", 1200),
    # Tests belong in `release` for the same reason, and for one more: a test
    # is the only instruction whose subject is the finished tree rather than a
    # single class. Written earlier it would assert against services and routes
    # that do not exist yet. A generated project shipping with no tests at all
    # is the gap this closes -- Lazarus has 197 of its own and handed over
    # projects with zero.
    _op("EMIT_TEST", "release", "file",
        "pytest tests for one backend module", 2400),

    # ── admin ─────────────────────────────────────────────────────────
    _op("EMIT_ADMIN_SHELL", "admin", "file",
        "admin layout, navigation and auth guard", 2000),
    _op("EMIT_ADMIN_PAGE", "admin", "file",
        "the full CRUD screen for one entity", 2600),

    # ── assigned by the compiler ──────────────────────────────────────
    _op("EXTEND", None, "file",
        "continue a file an earlier instruction started", 2000),
    _op("VERIFY", None, "check",
        "one quality gate; failing it files a TODO", 800),
    _op("CHECKPOINT", None, "barrier",
        "stop until everything before this is green", 0),
)}

# Opcodes whose output is a file a model must write. Everything else either
# records a fact or inspects one.
EMITTERS = tuple(sorted(
    name for name, op in OPCODES.items()
    if op.effect == "file" and name != "EXTEND"
))

# Past this many estimated output tokens a single reply is unlikely to arrive
# whole, so the compiler splits the instruction into an EMIT/EXTEND chain.
SPLIT_THRESHOLD = 2000


# ══════════════════════════════════════════════════════════════════════
#  Quality gates
# ══════════════════════════════════════════════════════════════════════

# The catalogue VERIFY draws from. Each entry is a question the generated
# project must answer yes to; a no becomes a TODO rather than a silent pass,
# which is the whole point of having the gates at all.
CHECKS: dict[str, str] = {
    "schema_parity":
        "every table in the blueprint exists in the database with the "
        "columns, keys and indexes the blueprint specifies",
    "contract_conformance":
        "every generated method matches its blueprint contract: same inputs, "
        "same return, same exceptions",
    "wiring_backend":
        "every endpoint in the blueprint is reachable, and every route module "
        "is registered on the application",
    "wiring_frontend":
        "every page has a route, and every API client call hits an endpoint "
        "that exists",
    "gui_integrity":
        "no file outside the design system defines its own colours, spacing "
        "or typography, and the token and component contracts are unchanged",
    "admin_coverage":
        "every entity the system can write has a working admin screen that "
        "can list, create, edit and delete it",
    "usecase_executable":
        "every step of every use case main flow maps to code that exists",
    "import_sanity":
        "no import anywhere refers to a file that was never generated",
}

TEST_KINDS = ("static", "wiring", "contract", "manual")


# ══════════════════════════════════════════════════════════════════════
#  Instruction validation
# ══════════════════════════════════════════════════════════════════════

# `data.model.Category` - a lowercase section, a lowercase kind, then whatever
# the blueprint calls the thing. The last part keeps its original case on
# purpose: a label is read by a person comparing the program against the design,
# and lowercasing `Category` to `category` would make two different classes look
# alike in a list of two hundred lines.
_LABEL_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[A-Za-z0-9_][A-Za-z0-9_.-]*)+$")

REQUIRED_FIELDS = ("addr", "op", "label", "section", "operands", "reads",
                   "writes", "depends_on", "prompt_plan", "test",
                   "est_tokens", "status")


def validate_instruction(inst: object) -> list[str]:
    """
    Every way one instruction can be malformed, as a list of English problems.

    Returns problems instead of raising so a caller can report all of them at
    once. An empty list means the instruction is legal on its own terms; it
    says nothing about whether the surrounding program is - that is
    `check_protection`'s job.
    """
    problems: list[str] = []
    if not isinstance(inst, dict):
        return [f"instruction must be an object, got {type(inst).__name__}"]

    for field in REQUIRED_FIELDS:
        if field not in inst:
            problems.append(f"missing field {field!r}")
    if problems:
        return problems

    name = inst["op"]
    op = OPCODES.get(name)
    if op is None:
        return [f"unknown opcode {name!r}"]

    if not isinstance(inst["addr"], int) or isinstance(inst["addr"], bool) \
            or inst["addr"] < 0:
        problems.append(f"addr must be a non-negative integer, got {inst['addr']!r}")

    if not isinstance(inst["label"], str) or not _LABEL_RE.match(inst["label"]):
        problems.append(f"label {inst['label']!r} is not of the form "
                        f"'section.kind.Name'")

    if inst["section"] not in SECTIONS:
        problems.append(f"section {inst['section']!r} is not one of {SECTIONS}")
    elif op.section is not None and inst["section"] != op.section:
        problems.append(f"{name} belongs to section {op.section!r}, "
                        f"not {inst['section']!r}")

    if not isinstance(inst["operands"], dict):
        problems.append("operands must be an object")

    for field in ("reads", "writes"):
        values = inst[field]
        if not isinstance(values, list):
            problems.append(f"{field} must be a list")
            continue
        # ISA-VAL-008: every element must be an address STRING before it is
        # deduplicated, sorted or parsed -- set()/sorted() on a mixed list
        # raised TypeError and took the whole validator down, turning "all
        # the problems, as a list" into a crash on hostile input.
        strays = [v for v in values if not isinstance(v, str)]
        if strays:
            problems.append(
                f"{field} must contain only address strings, got "
                + ", ".join(repr(v) for v in strays))
            continue
        if len(set(values)) != len(values):
            problems.append(f"{field} repeats an address")
        if values != sorted(values):
            # Sorted addresses are what makes two compilations of the same
            # blueprint byte-identical.
            problems.append(f"{field} is not sorted")
        for value in values:
            try:
                parse_address(value)
            except ISAError as exc:
                problems.append(str(exc))

    for value in (inst["writes"] if isinstance(inst["writes"], list) else []):
        try:
            if not is_writable(value):
                problems.append(f"{name} writes {value}, which is read-only")
        except ISAError:
            continue  # already reported above
        owner = CONST_OWNER.get(value)
        if owner and owner != name:
            problems.append(f"only {owner} may write {value}, not {name}")

    if op.effect == "file":
        files = [v for v in inst["writes"] if str(v).startswith("fs:")]
        if len(files) != 1:
            problems.append(f"{name} must write exactly one file, writes {len(files)}")
    elif op.effect == "barrier":
        # A barrier produces no artefact, but it does have to leave a trace, or
        # nothing downstream could depend on it. One mark in RAM saying the
        # section passed is the whole of it - that mark is what every
        # instruction in the next section reads, which is what makes the
        # section boundary a real edge in the graph instead of a convention the
        # scheduler is trusted to remember.
        if inst["writes"] != [f"ram:checkpoint.{inst['section']}"]:
            problems.append(f"{name} must write exactly "
                            f"ram:checkpoint.{inst['section']} and nothing else")

    if not isinstance(inst["depends_on"], list) or \
            any(not isinstance(d, int) or isinstance(d, bool) for d in inst["depends_on"]):
        problems.append("depends_on must be a list of instruction addresses")
    elif inst["depends_on"] != sorted(inst["depends_on"]):
        problems.append("depends_on is not sorted")

    # ISA-VAL-008: the cost estimate is a boundary input too -- a bool is an
    # int subclass, so it needs its own guard, and a negative estimate is a
    # lie in the cost report, not an edge case to trust.
    cost = inst["est_tokens"]
    if isinstance(cost, bool) or not isinstance(cost, int) or cost < 0:
        problems.append(
            f"est_tokens must be a non-negative integer, got {cost!r}")

    problems.extend(_validate_prompt_plan(inst, op))
    problems.extend(_validate_test(inst.get("test")))

    if inst["status"] not in ("pending", "running", "done", "failed", "skipped"):
        problems.append(f"unknown status {inst['status']!r}")

    if name == "VERIFY":
        check = (inst["operands"] or {}).get("check")
        if check not in CHECKS:
            problems.append(f"VERIFY names unknown check {check!r}")
    if name == "EXTEND":
        if not isinstance((inst["operands"] or {}).get("continues"), int):
            problems.append("EXTEND must name the address it continues")

    return problems


def _validate_prompt_plan(inst: dict, op: Op) -> list[str]:
    """
    A prompt plan is a recipe, not a prompt.

    The rendering happens at execution time and is mechanical, so everything
    that decides *what the model is told* has to be settled here, where it can
    be inspected and diffed. A plan missing its goal would render to a prompt
    with no instruction in it.
    """
    problems: list[str] = []
    plan = inst.get("prompt_plan")
    if not isinstance(plan, dict):
        return ["prompt_plan must be an object"]

    goal = plan.get("goal")
    if not isinstance(goal, str) or not goal.strip():
        problems.append("prompt_plan.goal is empty")

    sections = plan.get("sections")
    if not isinstance(sections, list) or not sections:
        problems.append("prompt_plan.sections is empty")
    else:
        for entry in sections:
            if not isinstance(entry, str) or not entry.strip():
                problems.append("prompt_plan.sections holds an empty entry")

    for field in ("must_include", "forbid"):
        if not isinstance(plan.get(field, []), list):
            problems.append(f"prompt_plan.{field} must be a list")

    # The memory rule: a model that cannot see the parent class cannot honour
    # the inheritance, so an instruction that reads one must also put it in the
    # prompt. Barriers and checks read nothing they need to quote.
    if op.effect == "file":
        quoted = {str(s) for s in (sections if isinstance(sections, list) else [])}
        for address in inst.get("reads", []):
            if str(address).startswith("rom:") and address not in quoted:
                problems.append(f"{address} is read but never reaches the prompt")

    return problems


def _validate_test(test: object) -> list[str]:
    if not isinstance(test, dict):
        return ["test must be an object"]
    kind = test.get("kind")
    if kind not in TEST_KINDS:
        return [f"test.kind {kind!r} is not one of {TEST_KINDS}"]
    assertions = test.get("assertions", [])
    if not isinstance(assertions, list):
        return ["test.assertions must be a list"]
    if kind != "manual" and not assertions:
        return [f"a {kind} test with no assertions verifies nothing"]
    return []


# ══════════════════════════════════════════════════════════════════════
#  Whole-program protection
# ══════════════════════════════════════════════════════════════════════


def check_protection(instructions: list[dict]) -> list[str]:
    """
    The rules no single instruction can violate on its own.

    This is where the promise about the GUI is actually kept. An individual
    instruction looks innocent; the damage is done by the second one to touch
    the same file, or by a page that quietly claims ownership of the design
    tokens. Both are visible only from above, so both are checked here, before
    a program is ever written to disk.
    """
    problems: list[str] = []
    file_writers: dict[str, int] = {}
    const_writers: dict[str, int] = {}
    by_addr: dict[int, dict] = {}

    for inst in instructions:
        addr = inst.get("addr")
        if addr in by_addr:
            problems.append(f"two instructions share address {addr}")
        by_addr[addr] = inst

    for inst in instructions:
        name = inst.get("op")
        addr = inst.get("addr")
        for target in inst.get("writes", []):
            try:
                segment = segment_of(target)
            except ISAError:
                continue

            if segment == "fs":
                if name == "EXTEND":
                    continue  # legal by construction; the chain is checked below
                if (target.startswith("fs:" + UI_PACKAGE_PREFIX)
                        and name != UI_CONTRACT_WRITER_OP):
                    problems.append(
                        f"{addr} ({name}) writes {target} inside the frozen "
                        f"ui package - the primitives are engine-authored "
                        f"and no instruction may rewrite them")
                if target in file_writers:
                    problems.append(
                        f"{target} is written twice, at {file_writers[target]} "
                        f"and {addr} - a second pass must be an EXTEND")
                file_writers[target] = addr

            elif segment == "const":
                if target in const_writers:
                    problems.append(
                        f"{target} is frozen after {const_writers[target]} but "
                        f"{addr} writes it again")
                const_writers[target] = addr

    for inst in instructions:
        if inst.get("op") != "EXTEND":
            continue
        addr = inst.get("addr")
        parent = (inst.get("operands") or {}).get("continues")
        base = by_addr.get(parent)
        if base is None:
            problems.append(f"{addr} extends {parent}, which does not exist")
            continue
        if parent >= addr:
            problems.append(f"{addr} extends {parent}, which comes later")
        mine = {w for w in inst.get("writes", []) if str(w).startswith("fs:")}
        theirs = {w for w in base.get("writes", []) if str(w).startswith("fs:")}
        if mine != theirs:
            problems.append(f"{addr} extends {parent} but writes a different file")

    # Every UI instruction has to be able to see the frozen contracts, or it
    # will invent its own. Reading them is the price of writing a screen.
    for inst in instructions:
        if inst.get("op") not in ("EMIT_PAGE", "EMIT_COMPONENT",
                                  "EMIT_ADMIN_PAGE", "EMIT_ADMIN_SHELL"):
            continue
        reads = set(inst.get("reads", []))
        for frozen in CONST_OWNER:
            if frozen not in reads:
                problems.append(f"{inst.get('addr')} builds UI without reading {frozen}")

    return problems


def check_order(instructions: list[dict]) -> list[str]:
    """
    No instruction may run before something it depends on.

    Cheap to check and worth checking: the entire value of the compiler is the
    claim that following the list in order works, and a schedule that quietly
    violates its own graph would break that claim at execution time, one
    expensive API call at a time.
    """
    problems: list[str] = []
    seen: set[int] = set()
    produced: set[str] = set(PRELOADED)

    for inst in instructions:
        addr = inst.get("addr")
        for need in inst.get("depends_on", []):
            if need not in seen:
                problems.append(f"{addr} runs before {need}, which it depends on")
        for source in inst.get("reads", []):
            text = str(source)
            if text.startswith("rom:") or text in PRELOADED:
                continue  # available before the first instruction runs
            if text not in produced:
                problems.append(f"{addr} reads {text} before anything writes it")
        seen.add(addr)
        produced.update(str(w) for w in inst.get("writes", []))

    return problems


def validate_program(instructions: list[dict]) -> list[str]:
    """Every check in this module, over a whole instruction list."""
    problems: list[str] = []
    for inst in instructions:
        for problem in validate_instruction(inst):
            problems.append(f"[{inst.get('addr', '?')}] {problem}")
    problems.extend(check_protection(instructions))
    problems.extend(check_order(instructions))
    return problems


def describe(name: str) -> str:
    """One line about an opcode, for the disassembler and error messages."""
    op = OPCODES.get(name)
    return f"{name}: {op.summary}" if op else f"{name}: unknown opcode"
