"""
Lazarus Engine - the blueprint compiler.

Takes a design model and emits an ordered instruction program: one line per
API call, each line carrying everything the model needs to answer it. Nothing
here calls an API. The compiler is a pure function of (blueprint, profile), and
that is deliberate - it means the whole system can be built and tested with the
quota at zero, and it means two runs over the same blueprint produce byte-
identical programs, so a diff between two programs is a real design change and
never noise.

The pipeline is the one in the Dragon Book, with the names kept:

    1  load       the blueprint, validated. A model with dangling references
                  compiles to a program that generates code importing files
                  nobody will ever write, so it is refused.
    2  symbols    every node in the blueprint gets a symbolic address, and the
                  address resolves to a JSON Pointer. Levine's symbol table.
    3  selection  each node becomes one or more instructions, chosen by
                  stereotype and target profile.
    4  graph      an edge from every writer of an address to every reader of
                  it. Derived, never declared - that is why `reads` and
                  `writes` on an instruction have to be exhaustive.
    5  cycles     Tarjan. A strongly connected component cannot be ordered, so
                  it is broken at a recorded point and the members are given
                  forward declarations of each other.
    6  schedule   Knuth's Algorithm T, with ties broken on (section, label) so
                  the order is a function of the input and not of dict
                  iteration.
    7  split      any instruction whose reply would be too long for one call
                  becomes an EMIT followed by EXTENDs, so a weak model is never
                  asked for more than it can finish.
    8  emit       addresses assigned, dependencies filled in, whole program
                  validated against the ISA, written out.

Two things the compiler enforces that the blueprint does not:

Admin coverage. Every entity the system can write gets a full CRUD screen,
whether or not the design remembered to ask for one. A missing admin screen is
synthesized and recorded in `synthesized`, because the failure mode being
guarded against is a generator quietly skipping the least glamorous half of
the system.

Visual integrity. The design tokens and the component contract are written
early and then frozen, and every instruction that builds UI must read them and
cannot write them. `isa.check_protection` refuses to emit a program where that
is not true, so a screen physically cannot redefine the site's appearance.
"""

from __future__ import annotations

import json
import math
import os
import re

from . import isa
from . import paths
from . import profiles
from .blueprint_engine import load_blueprint, validate
from .lib import atomic_write

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BLANK_PATH = paths.template("program_blank.json")
WORKBENCH = paths.artifact("workbench")

COMPILER_VERSION = 1

# Segments in the order a prompt should present them: the frozen ground rules
# first, then what to build, then what already exists, then the files in play.
_SEGMENT_ORDER = {"const": 0, "rom": 1, "ram": 2, "fs": 3}

# Beyond this many parts an instruction is not split further. Four calls for
# one file is already the point at which the file is too ambitious.
MAX_PARTS = 4

# The validation block keeps at most this many issues; `issue_count` and
# `truncated` say when the list was cut.
_ISSUE_CAP = 200


class CompileError(Exception):
    """The blueprint cannot be turned into a program."""


# ══════════════════════════════════════════════════════════════════════
#  Storage
# ══════════════════════════════════════════════════════════════════════


def blank_program() -> dict:
    with open(BLANK_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_program(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or "instructions" not in data:
        raise CompileError(f"{path} is not a Lazarus program")
    return data


def save_program(data: dict, path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    atomic_write(path, json.dumps(data, indent=2, ensure_ascii=False))


# ══════════════════════════════════════════════════════════════════════
#  Symbol table
# ══════════════════════════════════════════════════════════════════════

_TOKEN_BAD = re.compile(r"[^A-Za-z0-9_.-]+")


def _token(value: object) -> str:
    """A blueprint id as an address path component."""
    text = _TOKEN_BAD.sub("_", str(value or "").strip()).strip("._-")
    return text or "unnamed"


def _pointer(*parts) -> str:
    return "/" + "/".join(str(p) for p in parts)


def build_symbols(bp: dict) -> dict[str, str]:
    """
    Every blueprint node, addressed symbolically and resolved to a pointer.

    The pointer is what makes the address useful to something other than this
    compiler: an executor can look up `rom:class.Category` without knowing how
    a blueprint is shaped. Collisions are an error rather than a last-write-
    wins, since two nodes sharing an address would silently merge.
    """
    symbols: dict[str, str] = {"rom:context": "/design_context",
                               "rom:architecture": "/architecture"}

    def put(address: str, pointer: str) -> None:
        if address in symbols and symbols[address] != pointer:
            raise CompileError(
                f"two blueprint nodes claim the address {address}: "
                f"{symbols[address]} and {pointer}")
        symbols[address] = pointer

    for index, module in enumerate(_modules(bp)):
        put(f"rom:module.{_token(module.get('id'))}",
            _pointer("architecture", "modules", index))

    for index, enum in enumerate(bp.get("enums") or []):
        put(f"rom:enum.{_token(enum.get('id') or enum.get('name'))}",
            _pointer("enums", index))

    for index, entry in enumerate(bp.get("classes") or []):
        class_id = _token(entry.get("id") or entry.get("name"))
        put(f"rom:class.{class_id}", _pointer("classes", index))
        for position, method in enumerate(entry.get("methods") or []):
            name = _token(method.get("name"))
            put(f"rom:method.{class_id}.{name}",
                _pointer("classes", index, "methods", position))

    for index, table in enumerate(_tables(bp)):
        put(f"rom:table.{_token(table.get('name'))}",
            _pointer("data_model", "tables", index))

    for index, screen in enumerate(_screens(bp)):
        put(f"rom:screen.{_token(screen.get('id') or screen.get('name'))}",
            _pointer("ui", "screens", index))

    for index, endpoint in enumerate(_endpoints(bp)):
        put(f"rom:endpoint.{_token(endpoint.get('id'))}",
            _pointer("api", "endpoints", index))

    for index, case in enumerate(bp.get("use_cases") or []):
        put(f"rom:usecase.{_token(case.get('id'))}", _pointer("use_cases", index))

    return symbols


# ══════════════════════════════════════════════════════════════════════
#  Blueprint accessors
# ══════════════════════════════════════════════════════════════════════


def _modules(bp: dict) -> list[dict]:
    return [m for m in ((bp.get("architecture") or {}).get("modules") or [])
            if isinstance(m, dict)]


def _tables(bp: dict) -> list[dict]:
    return [t for t in ((bp.get("data_model") or {}).get("tables") or [])
            if isinstance(t, dict)]


def _screens(bp: dict) -> list[dict]:
    return [s for s in ((bp.get("ui") or {}).get("screens") or [])
            if isinstance(s, dict)]


def _endpoints(bp: dict) -> list[dict]:
    return [e for e in ((bp.get("api") or {}).get("endpoints") or [])
            if isinstance(e, dict)]


def _classes(bp: dict) -> list[dict]:
    return [c for c in (bp.get("classes") or []) if isinstance(c, dict)]


def _class_id(entry: dict) -> str:
    return _token(entry.get("id") or entry.get("name"))


def _stereotype(entry: dict) -> str:
    return str(entry.get("stereotype") or "").strip().lower()


def _by_id(bp: dict) -> dict[str, dict]:
    return {_class_id(c): c for c in _classes(bp)}


def _table_for(bp: dict, class_id: str) -> dict | None:
    for table in _tables(bp):
        if _token(table.get("maps_to_class")) == class_id:
            return table
    return None


def _module_of(bp: dict, class_id: str) -> str:
    entry = _by_id(bp).get(class_id)
    return _token((entry or {}).get("module") or "core")


def _fk_order(tables: list[dict]) -> list[dict]:
    """
    Tables in the order foreign keys demand.

    Migration numbers come from this, and a numbered migration that creates a
    table before the one it references fails on the first run. Self-references
    are ignored and any remaining cycle is broken alphabetically, which is
    wrong in principle and fine in practice: SQLite defers nothing, so a true
    cycle needs a manual ALTER either way, and the gap is recorded.
    """
    names = {_token(t.get("name")): t for t in tables}
    needs: dict[str, set[str]] = {}
    for name, table in names.items():
        wanted = set()
        for key in table.get("foreign_keys") or []:
            target = _token(str((key or {}).get("references") or "").split(".")[0])
            if target in names and target != name:
                wanted.add(target)
        needs[name] = wanted

    ordered: list[dict] = []
    placed: set[str] = set()
    remaining = sorted(names)
    while remaining:
        ready = [n for n in remaining if needs[n] <= placed]
        if not ready:
            ready = [remaining[0]]  # cycle: break it deterministically
        for name in ready:
            ordered.append(names[name])
            placed.add(name)
        remaining = [n for n in remaining if n not in placed]
    return ordered


# ══════════════════════════════════════════════════════════════════════
#  Drafting instructions
# ══════════════════════════════════════════════════════════════════════

_ALWAYS_FORBID = (
    "do not create, rename or modify any other file",
    "do not reply with an explanation, a diff, or a partial file",
)


def _draft(op: str, label: str, section: str, *,
           file: str | None = None,
           operands: dict | None = None,
           reads=(), memory=(),
           goal: str = "", rules=(), must_include=(), forbid=(),
           assertions=(), test_kind: str = "static",
           items: int = 0) -> dict:
    """
    One instruction, before it has an address.

    `memory` is the set of ram: facts this instruction establishes; it is kept
    apart from `file` because when an instruction is later split into an
    EMIT/EXTEND chain the file is written by every part but the facts are only
    true once the last part lands.
    """
    writes = ([f"fs:{file}"] if file else [])
    return {
        "op": op,
        "label": label,
        "section": section,
        "operands": dict(operands or {}),
        "reads": sorted(set(reads)),
        "writes": writes,
        "memory": sorted(set(memory)),
        "prompt_plan": {
            "goal": goal.strip(),
            "sections": [],          # filled by _finish, from reads + rules
            "must_include": list(must_include),
            "forbid": list(forbid) + list(_ALWAYS_FORBID),
        },
        "test": {"kind": test_kind, "assertions": [a for a in assertions if a]},
        "est_tokens": 0,             # filled by _estimate
        "status": "pending",
        "_rules": list(rules),
        "_items": items,
        "_forward": [],
    }


def _sections_for(draft: dict) -> list[str]:
    """
    What goes into the prompt, in the order it should appear.

    Every rom: address the instruction reads has to be here - the ISA enforces
    it - because the API sees only this prompt. An instruction that reads a
    parent class but never quotes it produces a subclass that inherits from
    nothing.
    """
    ordered = sorted(draft["reads"],
                     key=lambda a: (_SEGMENT_ORDER.get(a.split(":", 1)[0], 9), a))
    return ordered + [f"rules.{name}" for name in draft["_rules"]]


def _estimate(draft: dict) -> int:
    """
    Roughly how many tokens the reply will be.

    Only accurate enough to answer one question - does this need splitting -
    and biased high on purpose. Under-estimating costs a truncated reply and a
    wasted call; over-estimating costs one extra, smaller call.

    `op.tokens` is the budget for a *typical* instance of that opcode, so the
    per-item term is the marginal cost above a typical count, not the whole
    cost. Without that, a two-method repository would be estimated at the same
    size as a ten-method one and split for no reason.
    """
    op = isa.OPCODES[draft["op"]]
    marginal, typical = _ITEM_COST.get(draft["op"], (0, 0))
    return max(200, op.tokens + marginal * (max(0, draft["_items"]) - typical))


# (marginal tokens per item, how many items a typical instance has).
# EMIT_ADMIN_PAGE has a typical of zero deliberately: its estimate then always
# clears the split threshold, so the list view and the form are always two
# calls. That is the screen generators skimp on, and asking for both halves in
# one reply is exactly how the second half becomes a placeholder.
_ITEM_COST: dict[str, tuple[int, int]] = {
    "EMIT_ROUTE": (380, 5),
    "EMIT_SERVICE": (300, 5),
    "EMIT_REPOSITORY": (220, 5),
    "EMIT_DTO": (90, 8),
    "EMIT_MODEL": (90, 8),
    "EMIT_SCHEMA": (60, 8),
    "EMIT_PAGE": (200, 4),
    "EMIT_COMPONENT": (120, 2),
    "EMIT_API_CLIENT": (140, 5),
    "EMIT_ADMIN_PAGE": (180, 0),
    "EMIT_UTIL": (120, 4),
}


# ══════════════════════════════════════════════════════════════════════
#  Selection
# ══════════════════════════════════════════════════════════════════════


class Notes:
    """Everything the compiler decided that a reader deserves to be told."""

    def __init__(self) -> None:
        self.overrides: list[dict] = []
        self.gaps: list[dict] = []
        self.synthesized: list[dict] = []
        self.cycles: list[dict] = []

    def override(self, where: str, was: str, now: str, why: str) -> None:
        entry = {"where": where, "was": was, "now": now, "why": why}
        if entry not in self.overrides:
            self.overrides.append(entry)

    def gap(self, where: str, what: str) -> None:
        entry = {"where": where, "what": what}
        if entry not in self.gaps:
            self.gaps.append(entry)

    def synthetic(self, what: str, why: str) -> None:
        self.synthesized.append({"what": what, "why": why})


def _select_bootstrap(bp: dict, profile, notes: Notes) -> list[dict]:
    drafts = []
    for step in profile.BOOTSTRAP:
        draft = _draft(
            step.op, step.label, "bootstrap",
            file=step.file,
            reads=["const:profile", "rom:context"] + list(step.reads),
            memory=[f"ram:file.{_token(step.file)}"],
            goal=step.goal,
            rules=step.rules,
            must_include=step.must_include,
            assertions=step.assertions,
            test_kind="static" if step.assertions else "manual",
        )
        draft["writes"].extend(step.writes_const)
        drafts.append(draft)
    return drafts


def _select_data(bp: dict, profile, notes: Notes) -> list[dict]:
    drafts: list[dict] = []
    ordered = _fk_order(_tables(bp))

    for number, table in enumerate(ordered, start=1):
        name = _token(table.get("name"))
        columns = [c for c in (table.get("columns") or []) if isinstance(c, dict)]

        for column in columns:
            remap = profile.remap_sql(column.get("sql_type"))
            if remap.changed:
                notes.override(f"{name}.{column.get('name')}",
                               remap.original, remap.mapped, remap.reason)

        referenced = sorted({
            _token(str((k or {}).get("references") or "").split(".")[0])
            for k in (table.get("foreign_keys") or [])
        } - {name, ""})
        known = {_token(t.get("name")) for t in ordered}

        drafts.append(_draft(
            "EMIT_SCHEMA", f"data.schema.{name}", "data",
            file=profile.migration_file(number, name),
            operands={"table": name, "migration": number},
            reads=["const:profile", f"rom:table.{name}"]
                  + [f"rom:table.{r}" for r in referenced if r in known]
                  + [f"ram:schema.{r}" for r in referenced if r in known],
            memory=[f"ram:schema.{name}"],
            goal=f"Write the SQLite DDL that creates the {name} table exactly "
                 f"as the blueprint specifies it.",
            rules=("global", "schema"),
            must_include=("every column, with the SQLite type this profile "
                          "maps it to",
                          "every unique constraint, index and foreign key",
                          "ON DELETE behaviour spelled out for each key"),
            assertions=[f"CREATE TABLE", name]
                       + [str(c.get("name")) for c in columns[:6]],
            items=len(columns),
        ))

    if ordered:
        drafts.append(_draft(
            "EMIT_MIGRATION", "data.migration.runner", "data",
            file=profile.migration_runner_file(),
            reads=["const:profile"]
                  + [f"ram:schema.{_token(t.get('name'))}" for t in ordered],
            memory=["ram:migrations"],
            goal="Write the migration runner that applies the numbered SQL "
                 "files in order, once each, inside a transaction.",
            rules=("global", "migration"),
            must_include=("a schema_migrations table recording what ran",
                          "a second run is a no-op",
                          "failure rolls back and reports which file failed"),
            assertions=["schema_migrations", "def "],
        ))

    for entry in sorted(_classes(bp), key=_class_id):
        if _stereotype(entry) != "entity":
            continue
        class_id = _class_id(entry)
        table = _table_for(bp, class_id)
        if table is None:
            notes.gap(class_id, "entity class has no table in the blueprint")
            continue
        table_name = _token(table.get("name"))
        parent = _token(entry.get("extends")) if entry.get("extends") else None
        targets = sorted({_token(r.get("target"))
                          for r in (entry.get("relationships") or [])
                          if isinstance(r, dict) and r.get("target")})
        known = {_class_id(c) for c in _classes(bp)
                 if _stereotype(c) == "entity" and _table_for(bp, _class_id(c))}
        targets = [t for t in targets if t in known and t != class_id]

        reads = ["const:profile", f"rom:class.{class_id}",
                 f"rom:table.{table_name}", f"ram:schema.{table_name}"]
        if parent and parent in {_class_id(c) for c in _classes(bp)}:
            # The inheritance rule: name the parent in the prompt, or the model
            # will be generated with no parent at all.
            reads += [f"rom:class.{parent}", f"ram:model.{parent}"]
        reads += [f"ram:model.{t}" for t in targets]

        drafts.append(_draft(
            "EMIT_MODEL", f"data.model.{class_id}", "data",
            file=profile.model_file(class_id),
            operands={"class": class_id, "table": table_name,
                      "extends": parent, "relates_to": targets},
            reads=reads,
            memory=[f"ram:model.{class_id}"],
            goal=f"Write the SQLAlchemy model for {class_id}, mapped to the "
                 f"{table_name} table.",
            rules=("global", "model"),
            must_include=("column names and nullability identical to the schema",
                          "relationships with back_populates on both sides"),
            assertions=[f"class {class_id}", "__tablename__", table_name],
            items=len(entry.get("attributes") or []),
        ))

    if ordered:
        drafts.append(_draft(
            "EMIT_SEED", "data.seed.initial", "data",
            file=profile.seed_file(),
            reads=["const:profile", "rom:context", "ram:migrations"]
                  + [f"rom:table.{_token(t.get('name'))}" for t in ordered],
            memory=["ram:seed"],
            goal="Write idempotent seed data that makes an empty install "
                 "usable: enough rows to exercise every list, empty state and "
                 "paging control, plus one admin account.",
            rules=("global", "seed"),
            must_include=("running it twice changes nothing the second time",
                          "an admin account whose password is read from the "
                          "environment, never hard-coded"),
            assertions=["def seed", "admin"],
        ))

    return drafts


def _handler_class(endpoint: dict) -> str:
    return _token(str(endpoint.get("handler") or "").split(".")[0])


def _calls_of(entry: dict) -> list[str]:
    """Class ids this class's methods call, in blueprint order, deduplicated."""
    seen: list[str] = []
    for method in entry.get("methods") or []:
        for call in (method or {}).get("calls") or []:
            target = _token(str(call).split(".")[0])
            if target and target not in seen:
                seen.append(target)
    return seen


def _select_backend(bp: dict, profile, notes: Notes) -> list[dict]:
    drafts: list[dict] = []
    by_id = _by_id(bp)
    entities = {cid for cid, c in by_id.items() if _stereotype(c) == "entity"}
    # Only entities that actually got a model file can be depended on. An
    # entity with no table produced no EMIT_MODEL, so reading ram:model for it
    # would be a dependency on an instruction that does not exist.
    modeled = {cid for cid in entities if _table_for(bp, cid)}

    drafts.append(_draft(
        "EMIT_MIDDLEWARE", "backend.middleware.errors", "backend",
        file=profile.middleware_file("errors"),
        reads=["const:profile", "rom:context"],
        memory=["ram:middleware.errors"],
        goal="Write the domain exception types and the single Flask error "
             "handler that turns each into a status code and a JSON body.",
        rules=("global", "middleware"),
        must_include=("NotFoundError, ValidationError, ConflictError, "
                      "PermissionError at minimum",
                      "one handler registered on the app, not per blueprint",
                      "a stable error body shape used by every response"),
        assertions=["NotFoundError", "ValidationError", "def "],
    ))
    drafts.append(_draft(
        "EMIT_MIDDLEWARE", "backend.middleware.auth", "backend",
        file=profile.middleware_file("auth"),
        reads=["const:profile", "rom:context", "ram:middleware.errors"],
        memory=["ram:middleware.auth"],
        goal="Write the authentication and authorisation decorators every "
             "protected route uses.",
        rules=("global", "middleware"),
        must_include=("require_auth and require_admin as separate decorators",
                      "401 when there is no identity, 403 when there is one "
                      "and it is not enough"),
        assertions=["require_auth", "require_admin", "401", "403"],
    ))

    enums = [e for e in (bp.get("enums") or []) if isinstance(e, dict)]
    if enums:
        drafts.append(_draft(
            "EMIT_UTIL", "backend.util.enums", "backend",
            file=profile.enums_file(),
            reads=["const:profile"] + sorted(
                f"rom:enum.{_token(e.get('id') or e.get('name'))}" for e in enums),
            memory=["ram:enums"],
            goal="Write every enumeration the design uses as a single module.",
            rules=("global", "util"),
            must_include=("each enum subclasses str and Enum so it serialises "
                          "without a custom encoder",),
            assertions=[_token(e.get("id") or e.get("name")) for e in enums[:6]],
            items=len(enums),
        ))

    def dependency_reads(entry: dict) -> tuple[list[str], list[str]]:
        """Addresses this class needs, split into hard reads and entity types."""
        hard: list[str] = []
        for target in _calls_of(entry):
            other = by_id.get(target)
            if other is None or target == _class_id(entry):
                continue
            kind = _stereotype(other)
            if kind == "repository":
                hard.append(f"ram:repository.{target}")
            elif kind == "service":
                hard.append(f"ram:service.{target}")
            elif kind == "dto":
                hard.append(f"ram:dto.{target}")
            elif kind in ("util", "value_object"):
                hard.append(f"ram:util.{target}")
        touched = sorted(({t for t in _calls_of(entry) if t in modeled}
                          | _entity_types(entry, entities)) & modeled)
        return sorted(set(hard)), touched

    for entry in sorted(_classes(bp), key=_class_id):
        kind = _stereotype(entry)
        class_id = _class_id(entry)
        methods = [m for m in (entry.get("methods") or []) if isinstance(m, dict)]
        hard, touched = dependency_reads(entry)
        parent = _token(entry.get("extends")) if entry.get("extends") else None

        base_reads = ["const:profile", f"rom:class.{class_id}",
                      "ram:middleware.errors"] + hard
        base_reads += [f"ram:model.{t}" for t in touched]
        base_reads += [f"rom:class.{t}" for t in touched]
        if parent and parent in by_id:
            base_reads += [f"rom:class.{parent}"]
            kind_of_parent = _stereotype(by_id[parent])
            slot = {"repository": "repository", "service": "service",
                    "dto": "dto", "entity": "model"}.get(kind_of_parent, "util")
            if kind_of_parent != "entity" or parent in modeled:
                base_reads += [f"ram:{slot}.{parent}"]

        if kind == "repository":
            drafts.append(_draft(
                "EMIT_REPOSITORY", f"backend.repository.{class_id}", "backend",
                file=profile.repository_file(class_id),
                operands={"class": class_id, "extends": parent},
                reads=base_reads,
                memory=[f"ram:repository.{class_id}"],
                goal=f"Write the {class_id} class: every query for its "
                     f"aggregate, and nothing else.",
                rules=("global", "repository"),
                must_include=("one method per contract, same names and "
                              "parameters",
                              "the session arrives through the constructor"),
                assertions=[f"class {class_id}"]
                           + [str(m.get("name")) for m in methods[:6]],
                items=len(methods),
            ))
        elif kind == "service":
            drafts.append(_draft(
                "EMIT_SERVICE", f"backend.services.{class_id}", "backend",
                file=profile.service_file(class_id),
                operands={"class": class_id, "extends": parent},
                reads=base_reads,
                memory=[f"ram:service.{class_id}"],
                goal=f"Write the {class_id} class: the business rules of its "
                     f"contracts, calling repositories for all persistence.",
                rules=("global", "service"),
                must_include=("every precondition checked before any write",
                              "the transaction committed here and nowhere else",
                              "no Flask import anywhere in the file"),
                assertions=[f"class {class_id}"]
                           + [str(m.get("name")) for m in methods[:6]],
                items=len(methods),
            ))
        elif kind == "dto":
            drafts.append(_draft(
                "EMIT_DTO", f"backend.schemas.{class_id}", "backend",
                file=profile.dto_file(class_id),
                operands={"class": class_id, "extends": parent},
                reads=base_reads,
                memory=[f"ram:dto.{class_id}"],
                goal=f"Write the {class_id} serializer: model to JSON-safe "
                     f"dict, and payload to validated fields.",
                rules=("global", "dto"),
                must_include=("no private or internal field ever leaves",),
                assertions=[f"class {class_id}", "to_dict"],
                items=len(entry.get("attributes") or []),
            ))
        elif kind in ("util", "value_object"):
            drafts.append(_draft(
                "EMIT_UTIL", f"backend.util.{class_id}", "backend",
                file=profile.util_file(class_id),
                operands={"class": class_id, "extends": parent},
                reads=base_reads,
                memory=[f"ram:util.{class_id}"],
                goal=f"Write {class_id}: pure helpers with no I/O and no "
                     f"framework imports.",
                rules=("global", "util"),
                assertions=[f"class {class_id}"] if kind == "value_object"
                           else [str(m.get("name")) for m in methods[:4]],
                items=len(methods),
            ))

    # Routes are grouped by the module owning the handler, not by class: two
    # controllers in one module belong in one Flask blueprint, and splitting
    # them produces two url_prefixes for one concern.
    grouped: dict[str, list[dict]] = {}
    for endpoint in _endpoints(bp):
        handler = _handler_class(endpoint)
        module = _module_of(bp, handler) if handler in by_id else "core"
        grouped.setdefault(module, []).append(endpoint)
        if handler and handler not in by_id:
            notes.gap(str(endpoint.get("id")),
                      f"handler {endpoint.get('handler')} names a class that "
                      f"does not exist")

    for module in sorted(grouped):
        endpoints = sorted(grouped[module], key=lambda e: _token(e.get("id")))
        reads = ["const:profile", "ram:middleware.auth", "ram:middleware.errors"]
        controllers = sorted({_handler_class(e) for e in endpoints} & set(by_id))
        for controller in controllers:
            reads.append(f"rom:class.{controller}")
            for target in _calls_of(by_id[controller]):
                other = by_id.get(target)
                if other is None:
                    continue
                slot = {"service": "service", "repository": "repository",
                        "dto": "dto", "entity": "model"}.get(_stereotype(other))
                if slot == "model" and target not in modeled:
                    continue
                if slot:
                    reads.append(f"ram:{slot}.{target}")
        reads += [f"rom:endpoint.{_token(e.get('id'))}" for e in endpoints]

        drafts.append(_draft(
            "EMIT_ROUTE", f"backend.route.{profile.slug(module)}", "backend",
            file=profile.route_file(module),
            operands={"module": module,
                      "endpoints": [_token(e.get("id")) for e in endpoints]},
            reads=reads,
            memory=[f"ram:route.{module}"],
            goal=f"Write the Flask blueprint for the {profile.slug(module)} "
                 f"module: one route per endpoint, thin, delegating to "
                 f"services.",
            rules=("global", "route"),
            must_include=("the exact path, method and status codes of each "
                          "endpoint contract",
                          "the auth decorator each endpoint's auth level names",
                          "no business logic and no database access"),
            assertions=[f"{profile.slug(module)}_bp"]
                       + [str(e.get("path")) for e in endpoints[:6]],
            items=len(endpoints),
        ))

    if grouped:
        drafts.append(_draft(
            "REGISTER_ROUTE", "backend.route.registry", "backend",
            file=profile.route_index_file(),
            operands={"modules": sorted(grouped)},
            reads=["const:profile"] + [f"ram:route.{m}" for m in sorted(grouped)],
            memory=["ram:app.routes"],
            goal="Write the route registry: import every blueprint and expose "
                 "register_blueprints(app).",
            rules=("global", "register"),
            must_include=("every module listed, with no others",),
            assertions=["register_blueprints"]
                       + [profile.slug(m) for m in sorted(grouped)[:8]],
        ))
    else:
        notes.gap("api", "the blueprint defines no endpoints, so the site has "
                         "no backend surface")

    return drafts


def _entity_types(entry: dict, entities: set[str]) -> set[str]:
    """Entity classes named in this class's method signatures and attributes."""
    found: set[str] = set()
    for method in entry.get("methods") or []:
        if not isinstance(method, dict):
            continue
        candidates = [((method.get("output") or {}).get("type"))]
        candidates += [i.get("type") for i in (method.get("inputs") or [])
                       if isinstance(i, dict)]
        for text in candidates:
            for word in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", str(text or "")):
                if word in entities:
                    found.add(word)
    for attribute in entry.get("attributes") or []:
        if isinstance(attribute, dict):
            for word in re.findall(r"[A-Za-z_][A-Za-z0-9_]*",
                                   str(attribute.get("type") or "")):
                if word in entities:
                    found.add(word)
    return found - {_class_id(entry)}


_CALL_RE = re.compile(r"^\s*(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+(\S+)",
                      re.IGNORECASE)


def _endpoint_index(bp: dict) -> dict[tuple[str, str], dict]:
    index = {}
    for endpoint in _endpoints(bp):
        key = (str(endpoint.get("method") or "GET").upper(),
               str(endpoint.get("path") or ""))
        index[key] = endpoint
    return index


def _screen_endpoints(bp: dict, screen: dict) -> tuple[list[dict], list[str]]:
    """
    The endpoints a screen's `calls` entries actually name, plus the raw
    calls that matched nothing.

    The second half is the audit trail: a call that names no endpoint used
    to be dropped silently here, and the page then invented an API route
    the backend never had -- the 404 the first live build died of. The
    caller reports the gap and hands the raw text to the page prompt
    instead of letting it vanish.
    """
    index = _endpoint_index(bp)
    found: list[dict] = []
    unmatched: list[str] = []
    for call in screen.get("calls") or []:
        text = str(call).strip()
        match = _CALL_RE.match(text)
        endpoint = (index.get((match.group(1).upper(), match.group(2)))
                    if match else None)
        if endpoint is not None and endpoint not in found:
            found.append(endpoint)
        elif endpoint is None and text:
            unmatched.append(text)
    return found, unmatched


def _is_admin(screen: dict) -> bool:
    text = f"{screen.get('id')} {screen.get('name')} {screen.get('route')} " \
           f"{screen.get('actor')}".lower()
    return "admin" in text


def _component_names(screen: dict) -> list[str]:
    """
    The components a screen names, whatever shape stage 8 wrote them in.

    The prompt asks for a list of strings, and usually gets one. But a model
    that has just spent five stages writing objects sometimes answers
    `[{"name": "PostCard", "role": "..."}]` instead, and the difference is
    invisible until a file called
    `NamePostCardRoleOnePostInTheIndexShowingTitle.jsx` appears in the build.
    Take the name when there is one, fall back to the text otherwise.
    """
    out: list[str] = []
    for item in screen.get("components") or []:
        if isinstance(item, dict):
            label = item.get("name") or item.get("component") or item.get("id")
        else:
            label = item
        label = str(label or "").strip()
        if label:
            out.append(label)
    return out


def _select_frontend(bp: dict, profile, notes: Notes) -> list[dict]:
    drafts: list[dict] = []
    by_id = _by_id(bp)
    # const:ui_primitives is the manifest of the engine-authored primitives
    # package (CMP-UI-001): every screen imports from it, so every screen
    # declares the dependency the way it declares tokens and contract.
    frozen = ["const:tokens", "const:ui_contract", "const:ui_primitives"]

    grouped: dict[str, list[dict]] = {}
    for endpoint in _endpoints(bp):
        handler = _handler_class(endpoint)
        module = _module_of(bp, handler) if handler in by_id else "core"
        grouped.setdefault(module, []).append(endpoint)

    for module in sorted(grouped):
        endpoints = sorted(grouped[module], key=lambda e: _token(e.get("id")))
        drafts.append(_draft(
            "EMIT_API_CLIENT", f"frontend.api.{module}", "frontend",
            file=profile.api_client_file(module),
            operands={"module": module},
            reads=["const:profile", f"ram:route.{module}"]
                  + [f"rom:endpoint.{_token(e.get('id'))}" for e in endpoints],
            memory=[f"ram:api.{module}"],
            goal=f"Write the browser client for the {module} module: one "
                 f"function per endpoint, over a single shared request helper.",
            rules=("global", "api_client"),
            must_include=("one shared request() that owns base URL, headers "
                          "and error handling",
                          "an ApiError carrying the parsed response body"),
            assertions=["request", "ApiError"]
                       + [str(e.get("path")) for e in endpoints[:5]],
            items=len(endpoints),
        ))

    # A component is anything the screens name that the frozen contract does
    # not already provide. Base components are not rebuilt - that is the whole
    # point of freezing the contract.
    wanted: dict[str, list[dict]] = {}
    for screen in _screens(bp):
        for name in _component_names(screen):
            clean = profile.pascal(name)
            if clean in profile.BASE_COMPONENTS:
                continue
            wanted.setdefault(clean, []).append(screen)

    entities = {cid for cid, c in by_id.items() if _stereotype(c) == "entity"}
    for name in sorted(wanted):
        users = wanted[name][:3]
        subject = next((e for e in sorted(entities) if e.lower() in name.lower()), None)
        reads = ["const:profile"] + frozen
        reads += [f"rom:screen.{_token(s.get('id') or s.get('name'))}" for s in users]
        if subject:
            reads.append(f"rom:class.{subject}")
        drafts.append(_draft(
            "EMIT_COMPONENT", f"frontend.component.{_token(name)}", "frontend",
            file=profile.component_file(name),
            operands={"component": name, "used_by": [
                _token(s.get("id") or s.get("name")) for s in wanted[name]]},
            reads=reads,
            memory=[f"ram:component.{_token(name)}"],
            goal=f"Write the {name} component: presentational, driven "
                 f"entirely by props.",
            rules=("global", "gui", "component"),
            must_include=("no data fetching and no router import",
                          "an explicit empty state"),
            assertions=[f"export function {name}", "props"],
            items=len(wanted[name]),
        ))

    for screen in sorted(_screens(bp),
                         key=lambda s: _token(s.get("id") or s.get("name"))):
        if _is_admin(screen):
            continue
        screen_id = _token(screen.get("id") or screen.get("name"))
        name = profile.pascal(screen.get("name") or screen_id)
        components = [profile.pascal(c) for c in _component_names(screen)]
        custom = [c for c in components if c not in profile.BASE_COMPONENTS]
        endpoints, unmatched = _screen_endpoints(bp, screen)
        if unmatched:
            notes.gap(f"screen.{screen_id}",
                      "call(s) matching no endpoint in the blueprint: "
                      + ", ".join(unmatched))
        modules = sorted({_module_of(bp, _handler_class(e)) for e in endpoints})

        reads = ["const:profile"] + frozen + [f"rom:screen.{screen_id}"]
        reads += [f"ram:component.{_token(c)}" for c in custom]
        reads += [f"ram:api.{m}" for m in modules if m in grouped]
        reads += [f"rom:endpoint.{_token(e.get('id'))}" for e in endpoints]

        drafts.append(_draft(
            "EMIT_PAGE", f"frontend.page.{screen_id}", "frontend",
            file=profile.page_file(name),
            operands={"screen": screen_id, "route": screen.get("route"),
                      "components": custom,
                      **({"unmatched_calls": unmatched} if unmatched else {})},
            reads=reads,
            memory=[f"ram:page.{screen_id}"],
            goal=f"Write the {name} page for route {screen.get('route')}.",
            rules=("global", "gui", "page"),
            must_include=("loading, error, empty and loaded rendered "
                          "explicitly - all four",
                          "data fetched through the api client, never fetch()"),
            assertions=[f"export function {name}", "loading", "error"],
            items=len(custom) + len(endpoints),
        ))

    return drafts


def _select_demo_page(bp: dict, profile, notes: Notes) -> list[dict]:
    """One complete static page for depth="demo".

    The whole demo is this one file: HTML + inline CSS + inline JS that
    calls every API endpoint the backend exposes, using same-origin
    relative URLs (the page is served by the Flask process itself).  No
    build step, no npm, no React -- the toolchain installs pip, runs the
    tests, starts serve.py and the page is live.
    """
    endpoints = sorted(_endpoints(bp), key=lambda e: _token(e.get("id")))
    paths = [str(e.get("path")) for e in endpoints if e.get("path")]
    drafts = [_draft(
        "EMIT_PAGE", "frontend.demo.index", "frontend",
        file="frontend/dist/index.html",
        operands={"endpoints": paths},
        reads=["const:profile", "const:tokens", "const:ui_contract"] + [
            f"rom:endpoint.{_token(e.get('id'))}" for e in endpoints],
        memory=["ram:page.demo"],
        goal=(
            "Write ONE complete, self-contained static HTML page that "
            "proves the backend works end to end. Everything -- CSS and "
            "JavaScript -- must be inline in this single file; no external "
            "files, no build step, no framework. The page is served by the "
            "same Flask process that serves the API, so every API call uses "
            "a same-origin relative URL. Fetch every endpoint below, render "
            "the JSON visibly on the page, and show each result in its own "
            "section. Make it look genuinely good: dark theme, system fonts, "
            "cards, loading states, and a visible error message when a "
            "request fails."
        ),
        rules=("global", "demo_page"),
        must_include=(
            "a <script> block using fetch() with relative URLs only -- "
            "never an absolute http:// URL, never localhost",
            "one section per API endpoint, each fetching its own URL",
            "a <style> block -- no inline style= attributes for layout",
            "loading and error states for every fetch",
        ),
        assertions=["<!DOCTYPE html", "fetch("] + paths[:6],
        items=len(endpoints),
    )]
    return drafts


def _select_admin(bp: dict, profile, notes: Notes) -> list[dict]:
    """
    The admin panel, whether the blueprint asked for one or not.

    Generators skip this part. Not because it is hard, but because nothing in
    a prompt insists on it, and the visible half of the site absorbs all the
    attention. So coverage is decided here, from the entity list, and a
    blueprint that forgot a screen gets one synthesized and recorded rather
    than quietly going without.
    """
    drafts: list[dict] = []
    by_id = _by_id(bp)
    # const:ui_primitives is the manifest of the engine-authored primitives
    # package (CMP-UI-001): every screen imports from it, so every screen
    # declares the dependency the way it declares tokens and contract.
    frozen = ["const:tokens", "const:ui_contract", "const:ui_primitives"]

    entities = [c for c in sorted(_classes(bp), key=_class_id)
                if _stereotype(c) == "entity" and _table_for(bp, _class_id(c))]
    if not entities:
        return drafts

    admin_screens = {}
    for screen in _screens(bp):
        if _is_admin(screen):
            admin_screens[_token(screen.get("id") or screen.get("name"))] = screen

    auth_modules = sorted({m for m in (
        _module_of(bp, _handler_class(e)) for e in _endpoints(bp)) if m})

    drafts.append(_draft(
        "EMIT_ADMIN_SHELL", "admin.shell.layout", "admin",
        file=f"{profile.FRONTEND}/src/admin/AdminShell.jsx",
        operands={"entities": [_class_id(e) for e in entities]},
        reads=["const:profile", "rom:context"] + frozen
              + [f"ram:api.{m}" for m in auth_modules[:1]],
        memory=["ram:admin.shell"],
        goal="Write the admin shell: layout, sidebar navigation covering every "
             "entity, the signed-in identity, sign-out, and the guard that "
             "redirects an unauthenticated visitor to the admin login.",
        rules=("global", "gui", "admin_page"),
        must_include=("a navigation entry for every entity listed",
                      "the guard renders nothing until the identity is known, "
                      "so the panel never flashes before redirecting"),
        assertions=["AdminShell", "nav"],
    ))

    claimed: set[str] = set()
    for entry in entities:
        class_id = _class_id(entry)
        table = _table_for(bp, class_id)
        table_name = _token(table.get("name"))

        related = [e for e in _endpoints(bp)
                   if class_id.lower() in
                   f"{e.get('handler')} {e.get('path')} {e.get('id')}".lower()]
        modules = sorted({_module_of(bp, _handler_class(e)) for e in related})
        verbs = {str(e.get("method") or "").upper() for e in related}
        missing = {"GET", "POST", "PUT", "DELETE"} - verbs
        if missing:
            notes.gap(f"admin.{class_id}",
                      f"no {', '.join(sorted(missing))} endpoint exists for "
                      f"{class_id}; the admin screen needs one")

        matching = [sid for sid, s in admin_screens.items()
                    if class_id.lower() in f"{sid} {s.get('name')}".lower()]
        claimed.update(matching)
        if not matching:
            notes.synthetic(f"admin screen for {class_id}",
                            "the blueprint defines no admin screen for this "
                            "entity, and every writable entity needs one")

        reads = ["const:profile", f"rom:class.{class_id}",
                 f"rom:table.{table_name}", "ram:admin.shell"] + frozen
        reads += [f"rom:screen.{sid}" for sid in matching]
        reads += [f"ram:api.{m}" for m in modules]
        reads += [f"rom:endpoint.{_token(e.get('id'))}" for e in related]

        drafts.append(_draft(
            "EMIT_ADMIN_PAGE", f"admin.page.{class_id}", "admin",
            file=profile.admin_page_file(class_id),
            operands={"entity": class_id, "table": table_name,
                      "synthesized": not matching},
            reads=reads,
            memory=[f"ram:admin.page.{class_id}"],
            goal=f"Write the complete {class_id} administration screen: list "
                 f"with paging, create, edit and delete, all working.",
            rules=("global", "gui", "admin_page"),
            must_include=("all four operations, none stubbed",
                          "a form field per editable attribute, with the "
                          "right input type and inline validation",
                          "delete confirms first, and the list refreshes "
                          "after every successful write",
                          "server validation errors shown against the field "
                          "that caused them"),
            assertions=[f"{class_id}Admin", "delete", "edit"],
            items=len(entry.get("attributes") or []),
        ))

    # An admin screen no entity claimed - the sign-in form, a dashboard, a
    # settings page. Frontend skipped these because they are admin; the loop
    # above skipped them because they are not one entity's CRUD. Without this
    # they fall through both and the router ends up pointing at a route with
    # no component behind it, which is the exact failure the guard depends on
    # not happening: it redirects to a sign-in page that was never built.
    for screen_id in sorted(set(admin_screens) - claimed):
        screen = admin_screens[screen_id]
        name = profile.pascal(screen.get("name") or screen_id)
        endpoints, unmatched = _screen_endpoints(bp, screen)
        if unmatched:
            notes.gap(f"admin.{screen_id}",
                      "call(s) matching no endpoint in the blueprint: "
                      + ", ".join(unmatched))
        modules = sorted({_module_of(bp, _handler_class(e)) for e in endpoints})
        custom = [profile.pascal(c) for c in _component_names(screen)
                  if profile.pascal(c) not in profile.BASE_COMPONENTS]
        # The sign-in screen cannot sit behind the guard that sends people to
        # it, so it is the one admin route rendered outside the shell.
        gateway = "login" in f"{screen_id} {screen.get('route')}".lower()

        reads = ["const:profile", f"rom:screen.{screen_id}"] + frozen
        reads += [] if gateway else ["ram:admin.shell"]
        reads += [f"ram:component.{_token(c)}" for c in custom]
        reads += [f"ram:api.{m}" for m in modules]
        reads += [f"rom:endpoint.{_token(e.get('id'))}" for e in endpoints]

        drafts.append(_draft(
            "EMIT_ADMIN_PAGE", f"admin.page.{screen_id}", "admin",
            file=f"{profile.FRONTEND}/src/admin/pages/{name}.jsx",
            operands={"screen": screen_id, "route": screen.get("route"),
                      "outside_guard": gateway, "components": custom,
                      **({"unmatched_calls": unmatched} if unmatched else {})},
            reads=reads,
            memory=[f"ram:admin.page.{screen_id}"],
            goal=f"Write the {name} admin screen for route "
                 f"{screen.get('route')}.",
            rules=("global", "gui", "admin_page"),
            must_include=(("this screen renders outside the admin shell, "
                           "because the guard redirects here",)
                          if gateway else
                          ("this screen renders inside the admin shell",))
                         + ("loading, error and submitted states rendered "
                            "explicitly",),
            assertions=[f"export function {name}"],
            items=len(custom) + len(endpoints),
        ))

    return drafts


def _select_release(bp: dict, profile, notes: Notes,
                    earlier: list[dict]) -> list[dict]:
    """The router, which needs every page, and the checks, which need everything."""
    drafts: list[dict] = []
    pages = sorted(a for d in earlier for a in d["memory"]
                   if a.startswith(("ram:page.", "ram:admin.page.")))
    if not pages:
        notes.gap("ui", "the blueprint defines no screens, so there is nothing "
                        "to route")
        return drafts

    screens = [f"rom:screen.{_token(s.get('id') or s.get('name'))}"
               for s in _screens(bp)]
    drafts.append(_draft(
        "EMIT_ROUTER", "release.router.table", "release",
        file=f"{profile.FRONTEND}/src/router.jsx",
        reads=["const:profile"] + screens + pages
              + (["ram:admin.shell"] if any(p.startswith("ram:admin.")
                                            for p in pages) else []),
        memory=["ram:router"],
        goal="Write the route table binding every page to its path, with the "
             "admin routes nested inside the admin shell behind the guard.",
        rules=("global", "router"),
        must_include=("every screen route from the blueprint, spelled exactly",
                      "the admin sign-in route outside the guard, so it stays "
                      "reachable when there is no session",
                      "a catch-all 404 and a root error boundary",
                      "lazy-loaded pages with a Suspense fallback"),
        assertions=["createBrowserRouter", "path"],
    ))
    drafts += _select_tests(bp, profile, notes, earlier)
    return drafts


def _select_tests(bp: dict, profile, notes: Notes,
                  earlier: list[dict]) -> list[dict]:
    """
    One pytest module per backend route module, plus a smoke test.

    Written in `release` because a test is the only instruction whose subject is
    the finished tree: it imports the app factory, drives real endpoints through
    a test client, and therefore cannot be written before the routes exist.

    The smoke test is separate from the per-module tests and deliberately dull.
    It asserts that `create_app()` returns something and that the app has
    routes -- which is the one assertion that would have failed loudly on every
    tree the last build shipped, where the package raised `NameError` before
    Flask ever saw it.
    """
    drafts: list[dict] = []
    modules = sorted({a.split("ram:route.", 1)[1]
                      for d in earlier for a in d["memory"]
                      if a.startswith("ram:route.")})
    if not modules:
        notes.gap("tests", "there are no route modules, so there is nothing to "
                           "write an endpoint test against")
        return drafts

    endpoints = ((bp.get("api") or {}).get("endpoints")) or []

    drafts.append(_draft(
        "EMIT_TEST", "release.test.smoke", "release",
        file=f"{profile.BACKEND}/tests/test_smoke.py",
        operands={"kind": "smoke"},
        reads=["const:profile", "ram:app.routes"],
        memory=["ram:test.smoke"],
        goal="Write the smoke test: the app factory builds an app, the app has "
             "routes registered, and an unknown path returns 404.",
        rules=("global", "test"),
        must_include=("a pytest fixture returning create_app() in testing mode",
                      "an assertion that at least one url rule is registered",
                      "no assertion about a specific business endpoint"),
        assertions=["create_app", "def test_", "client"],
    ))

    for module in modules:
        owned = [e for e in endpoints if e.get("module") == module]
        if not owned:
            continue
        stem = profile.slug(module)
        drafts.append(_draft(
            "EMIT_TEST", f"release.test.{stem}", "release",
            file=f"{profile.BACKEND}/tests/test_{stem}.py",
            operands={"module": module, "kind": "endpoints"},
            reads=["const:profile", f"ram:route.{module}", "ram:test.smoke"],
            memory=[f"ram:test.{stem}"],
            goal=f"Write pytest tests for the {module} endpoints: one test per "
                 f"endpoint, driving the real Flask test client.",
            rules=("global", "test"),
            must_include=("the exact path and method of each endpoint",
                          "the status code the endpoint contract declares",
                          "one test for the unauthenticated case on any "
                          "endpoint that declares an auth level",
                          "no network access and no sleeping"),
            assertions=["def test_", "client"]
                       + [str(e.get("path")) for e in owned[:4]],
            items=len(owned),
        ))
    return drafts


_SECTION_CHECKS = {
    "data": ("schema_parity",),
    "backend": ("contract_conformance", "wiring_backend"),
    "frontend": ("wiring_frontend", "gui_integrity"),
    "admin": ("admin_coverage",),
    "release": ("usecase_executable", "import_sanity"),
}


def _add_gates(drafts: list[dict]) -> list[dict]:
    """
    A VERIFY for each of the section's concerns, then a CHECKPOINT.

    The checkpoint writes one fact - that the section passed - and every
    instruction in the next section reads it. That is what makes the section
    boundary a real barrier in the dependency graph rather than a convention
    the scheduler is trusted to honour.
    """
    produced: dict[str, list[str]] = {}
    for draft in drafts:
        produced.setdefault(draft["section"], []).extend(draft["memory"])

    active = [s for s in isa.SECTIONS if s in produced]
    out: list[dict] = list(drafts)

    for section in active:
        facts = sorted(set(produced[section]))
        gate_reads = ["const:profile"] + facts

        for check in _SECTION_CHECKS.get(section, ()):
            out.append(_draft(
                "VERIFY", f"{section}.verify.{check}", section,
                operands={"check": check, "scope": section},
                reads=gate_reads,
                memory=[f"ram:verified.{check}"],
                goal=f"Check that {isa.CHECKS[check]}. Report only located, "
                     f"concrete problems; each one becomes a task.",
                rules=("verify",),
                assertions=[isa.CHECKS[check]],
                test_kind="wiring",
            ))

        out.append(_draft(
            "CHECKPOINT", f"{section}.checkpoint.done", section,
            operands={"section": section},
            reads=gate_reads + [f"ram:verified.{c}"
                                for c in _SECTION_CHECKS.get(section, ())],
            memory=[f"ram:checkpoint.{section}"],
            goal=f"Stop until every task raised in the {section} section is "
                 f"resolved. Nothing after this point may start first.",
            test_kind="manual",
        ))

    # Wire the barriers: each instruction depends on the previous section's
    # checkpoint. Done as a read so the graph carries it like any other edge,
    # rather than as a rule the scheduler has to be trusted to apply.
    order = {name: index for index, name in enumerate(active)}
    for draft in out:
        index = order.get(draft["section"], 0)
        if index == 0:
            continue
        draft["reads"] = sorted(set(draft["reads"])
                                | {f"ram:checkpoint.{active[index - 1]}"})
    return out


def _prune_reads(drafts: list[dict], notes: Notes) -> None:
    """
    Drop reads of facts nothing establishes, and say so.

    Every such read is a real hole in the design - an entity with no table, a
    handler naming a class that was never detailed - and the honest response is
    to record the hole and carry on, not to refuse the whole compilation. The
    alternative, leaving the read in place, would produce an instruction
    waiting forever on a call that is never made.
    """
    written = {a for d in drafts for a in list(d["writes"]) + list(d["memory"])}
    for draft in drafts:
        missing = {a for a in draft["reads"]
                   if a.startswith("ram:") and a not in written}
        if not missing:
            continue
        draft["reads"] = sorted(set(draft["reads"]) - missing)
        for address in sorted(missing):
            notes.gap(draft["label"],
                      f"needs {address}, which no instruction produces")
            # Tell the model not to import from the missing module: the
            # alternative — leaving the read in — would produce an
            # instruction waiting forever, and the model would guess the
            # import path and get it wrong. A direct note in the goal is
            # the most reliable way to reach the model.
            symbol = address.split(".")[-1]
            draft["goal"] = (draft.get("goal") or "") + (
                f"\n\n**Note:** {address} is not produced by this project.\n"
                f"Do NOT import from {symbol} or any module path.\n"
                f"Define the required functionality inline instead.")


# ══════════════════════════════════════════════════════════════════════
#  Graph, cycles, schedule
# ══════════════════════════════════════════════════════════════════════


def _writers(drafts: list[dict]) -> dict[str, int]:
    writers: dict[str, int] = {}
    for index, draft in enumerate(drafts):
        for address in list(draft["writes"]) + list(draft["memory"]):
            if address in writers:
                raise CompileError(
                    f"{address} is written by both {drafts[writers[address]]['label']} "
                    f"and {draft['label']}")
            writers[address] = index
    return writers


def _edges(drafts: list[dict], writers: dict[str, int]) -> dict[int, set[int]]:
    """From each instruction to the instructions that must precede it."""
    needs: dict[int, set[int]] = {i: set() for i in range(len(drafts))}
    for index, draft in enumerate(drafts):
        for address in draft["reads"]:
            if address.startswith("rom:") or address in isa.PRELOADED:
                continue
            source = writers.get(address)
            if source is None:
                raise CompileError(
                    f"{draft['label']} reads {address}, which nothing writes")
            if source != index:
                needs[index].add(source)
    return needs


def _components(needs: dict[int, set[int]]) -> list[list[int]]:
    """
    Tarjan's strongly connected components, iteratively.

    Iterative because a deep chain of models would blow the recursion limit on
    a large blueprint, and running out of stack while compiling is a poor way
    to learn that a design has forty classes.
    """
    index_of: dict[int, int] = {}
    low: dict[int, int] = {}
    on_stack: set[int] = set()
    stack: list[int] = []
    result: list[list[int]] = []
    counter = 0

    for root in sorted(needs):
        if root in index_of:
            continue
        work = [(root, iter(sorted(needs[root])))]
        index_of[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)

        while work:
            node, children = work[-1]
            advanced = False
            for child in children:
                if child not in index_of:
                    index_of[child] = low[child] = counter
                    counter += 1
                    stack.append(child)
                    on_stack.add(child)
                    work.append((child, iter(sorted(needs[child]))))
                    advanced = True
                    break
                if child in on_stack:
                    low[node] = min(low[node], index_of[child])
            if advanced:
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index_of[node]:
                group = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    group.append(member)
                    if member == node:
                        break
                result.append(sorted(group))
    return result


def _break_cycles(drafts: list[dict], needs: dict[int, set[int]],
                  writers: dict[str, int], notes: Notes) -> None:
    """
    Turn each cycle into forward declarations.

    Two services that call each other cannot both be written second. A compiler
    for a language with mutual recursion answers this with a forward
    declaration, and so does this one: one member is chosen as the entry point,
    the reads that pull it back into the cycle are removed so the schedule
    stays honest, and those addresses move into its prompt as "this exists,
    assume it, do not write it". The alternative - asking one model call to
    produce both files - is exactly the oversized reply this whole design
    exists to avoid.

    Only the entry point gives up its reads. Every other edge inside the
    component survives, so the members still come out in a sensible order
    instead of an arbitrary one. One pass can leave a smaller cycle behind
    when a component contains two loops that do not share a node, so this
    repeats until the graph is acyclic; each pass removes at least one edge,
    so it terminates.
    """
    for _ in range(len(drafts) + 1):
        components = [g for g in _components(needs) if len(g) > 1]
        if not components:
            return
        for group in components:
            members = sorted(group, key=lambda i: (drafts[i]["section"],
                                                   drafts[i]["label"]))
            entry = members[0]
            inside = set(group)
            cut = {a for a in drafts[entry]["reads"]
                   if writers.get(a) in inside and writers.get(a) != entry}
            if not cut:
                raise CompileError(
                    "a cycle exists that no read explains, which is a "
                    f"compiler bug: {[drafts[i]['label'] for i in members]}")
            drafts[entry]["reads"] = sorted(set(drafts[entry]["reads"]) - cut)
            drafts[entry]["_forward"] = sorted(set(drafts[entry]["_forward"]) | cut)
            needs[entry] -= {writers[a] for a in cut}
            notes.cycles.append({
                "members": [drafts[i]["label"] for i in members],
                "entry": drafts[entry]["label"],
                "forward_declared": sorted(cut),
                "resolution": "cut at the entry point; the addresses it gave "
                              "up are forward declared in its prompt",
            })
    raise CompileError("the dependency graph could not be made acyclic")


def _schedule(drafts: list[dict], needs: dict[int, set[int]]) -> list[int]:
    """
    Knuth's Algorithm T, with ties broken deterministically.

    The tie-break is what makes two compilations identical. Sorting on
    (section, label) rather than on discovery order means the schedule is a
    property of the blueprint, not of the order a dict happened to iterate.
    """
    order = {name: index for index, name in enumerate(isa.SECTIONS)}
    remaining = {i: set(deps) for i, deps in needs.items()}
    unblocks: dict[int, set[int]] = {i: set() for i in remaining}
    for index, deps in remaining.items():
        for dep in deps:
            unblocks[dep].add(index)

    def rank(index: int) -> tuple:
        draft = drafts[index]
        # Checkpoints last within their section; verifies just before them.
        tail = {"CHECKPOINT": 2, "VERIFY": 1}.get(draft["op"], 0)
        return (order.get(draft["section"], 9), tail, draft["label"], index)

    ready = sorted((i for i, deps in remaining.items() if not deps), key=rank)
    output: list[int] = []
    while ready:
        chosen = ready.pop(0)
        output.append(chosen)
        freed = []
        for follower in sorted(unblocks[chosen]):
            remaining[follower].discard(chosen)
            if not remaining[follower]:
                freed.append(follower)
        if freed:
            ready = sorted(ready + freed, key=rank)

    if len(output) != len(drafts):
        stuck = [drafts[i]["label"] for i in remaining if remaining[i]]
        raise CompileError("the dependency graph still has a cycle after "
                           f"breaking: {', '.join(sorted(stuck)[:6])}")
    return output


# ══════════════════════════════════════════════════════════════════════
#  Splitting
# ══════════════════════════════════════════════════════════════════════

_SPLIT_PLANS = {
    "EMIT_PAGE": (
        "the component skeleton, the data fetch, and the loading, error and "
        "empty states - the loaded view may be a single placeholder element",
        "replace the placeholder with the full loaded view, leaving everything "
        "already written exactly as it is",
    ),
    "EMIT_ADMIN_PAGE": (
        "the list view: table, columns, paging, row actions, and delete with "
        "its confirmation - the create and edit form may be a placeholder",
        "the create and edit form in full: every field, its input type, "
        "validation, submit handling and server error display",
    ),
    # An admin screen that is not one entity's CRUD -- sign-in, dashboard,
    # settings. Same opcode, but splitting it along list/form lines would ask
    # a sign-in page for a table with row actions and a delete confirmation.
    "EMIT_ADMIN_PAGE/plain": (
        "the component skeleton, the data it needs, and the loading, error and "
        "empty states - the main view may be a single placeholder element",
        "the main view in full, leaving everything already written exactly as "
        "it is",
    ),
    "EMIT_ADMIN_SHELL": (
        "the layout, navigation and identity display",
        "the authentication guard and the sign-out flow",
    ),
    "EMIT_SERVICE": (
        "the class, its constructor and the first half of its methods",
        "the remaining methods, appended to the class unchanged",
    ),
    "EMIT_REPOSITORY": (
        "the class, its constructor and the first half of its methods",
        "the remaining methods, appended to the class unchanged",
    ),
    "EMIT_ROUTE": (
        "the blueprint object and the first half of the routes",
        "the remaining routes, appended unchanged",
    ),
}


def _split(draft: dict) -> list[dict]:
    """
    An EMIT/EXTEND chain when one reply would be too long.

    A free model asked for a 4000-token file returns 2000 tokens and a
    truncated function. Splitting is cheaper than discovering that: the first
    call produces something complete-but-partial, and each EXTEND finishes a
    named part of it. The memory writes ride on the last part, because until
    then the file is real but the fact it establishes is not yet true.
    """
    estimate = _estimate(draft)
    draft["est_tokens"] = estimate
    # An opcode can split more than one way. EMIT_ADMIN_PAGE covers both an
    # entity's CRUD screen and the sign-in form; only the first has a list and
    # a form to cut between, and `entity` in the operands is what tells them
    # apart -- the CRUD builder sets it, the fallback builder does not.
    key = draft["op"]
    if key == "EMIT_ADMIN_PAGE" and not (draft.get("operands") or {}).get("entity"):
        key = "EMIT_ADMIN_PAGE/plain"
    plan = _SPLIT_PLANS.get(key)
    if not plan or estimate <= isa.SPLIT_THRESHOLD:
        return [draft]

    parts = min(MAX_PARTS, len(plan), math.ceil(estimate / isa.SPLIT_THRESHOLD))
    if parts < 2:
        return [draft]

    chain: list[dict] = []
    for number in range(parts):
        piece = json.loads(json.dumps(draft))
        piece["operands"].update({"part": number + 1, "parts": parts})
        piece["est_tokens"] = math.ceil(estimate / parts)
        piece["prompt_plan"]["goal"] = f"{draft['prompt_plan']['goal']} " \
                                       f"This call writes {plan[number]}."
        piece["memory"] = []
        if number == 0:
            piece["label"] = f"{draft['label']}.part1"
        else:
            piece["op"] = "EXTEND"
            piece["label"] = f"{draft['label']}.part{number + 1}"
            piece["prompt_plan"]["forbid"].append(
                "do not rewrite, reorder or reformat anything the previous "
                "call already produced")
            piece["_continues"] = f"{draft['label']}.part1"
        chain.append(piece)

    # Only the last part establishes the facts. Until then the file exists but
    # is half a file, and anything scheduled against it would be reading a
    # promise that has not been kept yet.
    chain[-1]["memory"] = list(draft["memory"])
    return chain


# ══════════════════════════════════════════════════════════════════════
#  Emission
# ══════════════════════════════════════════════════════════════════════


def _finish(drafts: list[dict]) -> list[dict]:
    """Assign addresses, derive dependencies, and drop the scratch fields."""
    address_of_label = {d["label"]: index for index, d in enumerate(drafts)}
    writer_of: dict[str, int] = {}
    for index, draft in enumerate(drafts):
        for address in list(draft["writes"]) + list(draft["memory"]):
            writer_of.setdefault(address, index)

    finished: list[dict] = []
    for index, draft in enumerate(drafts):
        writes = sorted(set(draft["writes"]) | set(draft["memory"]))
        depends = set()
        for address in draft["reads"]:
            if address.startswith("rom:") or address in isa.PRELOADED:
                continue
            source = writer_of.get(address)
            if source is not None and source != index:
                depends.add(source)

        operands = dict(draft["operands"])
        if draft.get("_continues"):
            parent = address_of_label[draft["_continues"]]
            operands["continues"] = parent
            depends.add(parent)

        plan = dict(draft["prompt_plan"])
        plan["sections"] = _sections_for(draft)
        if draft["_forward"]:
            # Only the addresses. Turning them into an instruction for the
            # model is the assembler's job, and it has the symbol table needed
            # to say `Post in backend/models/post.py` instead of `ram:model.Post`,
            # which is not a name any generated file could import.
            plan["forward_declared"] = sorted(draft["_forward"])

        finished.append({
            "addr": index,
            "op": draft["op"],
            "label": draft["label"],
            "section": draft["section"],
            "operands": operands,
            "reads": sorted(set(draft["reads"])),
            "writes": writes,
            "depends_on": sorted(depends),
            "prompt_plan": plan,
            "test": draft["test"],
            "est_tokens": draft["est_tokens"] or _estimate(draft),
            "status": "pending",
        })
    return finished


# CMP-INP-006: every container the compiler iterates. The structural gate
# walks exactly these, so a poisoned item is reported by JSON Pointer at the
# door instead of surfacing as an AttributeError sixty lines into building
# symbols -- where --lenient's promise ("the errors surface in the generated
# code, not here") turns into an internal traceback the runner cannot show.
_STRUCTURAL_CONTAINERS: tuple[tuple[str, ...], ...] = (
    ("enums",), ("classes",), ("use_cases",),
    ("data_model", "tables"), ("ui", "screens"), ("api", "endpoints"),
    ("architecture", "layers"), ("architecture", "modules"),
    ("design_context", "actors"), ("design_context", "capabilities"),
)


def _structural_gate(bp: dict) -> list[str]:
    """
    The shape check a compile cannot survive without (CMP-INP-006).

    Returns problems as JSON Pointers ("`/enums/0` must be an object, got
    str"). Validation judges a well-shaped design; this judges the shape
    itself, because the compiler's loops iterate these containers
    unconditionally and a string where a dict belongs is a crash, not a
    design opinion.
    """
    problems: list[str] = []
    for path in _STRUCTURAL_CONTAINERS:
        node: object = bp
        for part in path:
            node = node.get(part) if isinstance(node, dict) else None
        if node is None:
            continue
        pointer = "/" + "/".join(path)
        if not isinstance(node, list):
            problems.append(f"{pointer} must be a list, "
                            f"got {type(node).__name__}")
            continue
        for index, item in enumerate(node):
            if not isinstance(item, dict):
                problems.append(f"{pointer}/{index} must be an object, "
                                f"got {type(item).__name__}")
    return problems


def compile_blueprint(bp: dict, *, profile_name: str = profiles.DEFAULT,
                      strict: bool = True, depth: str = "standard",
                      blueprint_path: str | None = None) -> dict:
    """
    A blueprint, as an ordered program.

    `strict` refuses a blueprint whose own validation reports errors. That is
    the right default: a dangling handler or an unknown type becomes a prompt
    telling a model to import something nobody will ever write, and the failure
    surfaces thirty API calls later instead of here, for free.

    `depth` trims the program for a fast test build:

      - "standard" compiles every section -- bootstrap, data, backend,
        frontend, admin, release -- the full project;
      - "quick" compiles only the backend core (bootstrap, data, backend).
        No package.json is produced, so the toolchain skips npm entirely and
        publish becomes a no-op, and the program is roughly half the size:
        a usable API in minutes instead of an hour. The generated site serves
        the API only (no React frontend, no admin panel).
    """
    profile = profiles.get(profile_name)

    # CMP-INP-006: BEFORE validation, because the validator itself iterates
    # these containers and a string where a dict belongs would crash it.
    # Lenient forgives validation ERRORS -- never a shape the compiler's own
    # loops cannot iterate. The gate raises CompileError, the one diagnostic
    # the runner shows instead of a stack.
    structural = _structural_gate(bp)
    if structural:
        raise CompileError(
            "the blueprint is structurally malformed and cannot be compiled "
            "(lenient forgives validation errors, not broken shapes): "
            + "; ".join(structural[:5]))

    report = validate(bp)
    if strict and report.get("error_count"):
        first = [i["detail"] for i in report.get("issues", [])
                 if i.get("severity") != "warning"][:3]
        raise CompileError(
            f"the blueprint has {report['error_count']} unresolved errors and "
            f"cannot be compiled: " + "; ".join(first))

    symbols = build_symbols(bp)
    notes = Notes()

    drafts = _select_bootstrap(bp, profile, notes)
    drafts += _select_data(bp, profile, notes)
    drafts += _select_backend(bp, profile, notes)
    if depth == "standard":
        drafts += _select_frontend(bp, profile, notes)
        drafts += _select_admin(bp, profile, notes)
        drafts += _select_release(bp, profile, notes, drafts)
    elif depth == "demo":
        # Demo mode: the backend core plus ONE complete static page, no
        # React, no npm, no admin, no router -- a full-stack single page
        # the toolchain can prove working in minutes instead of an hour.
        # Keep the frozen tokens + UI contract (the UI validation requires
        # every page to read them); drop only the React machinery.
        _REACT = ("frontend/package.json", "frontend/index.html",
                  "frontend/vite.config.js", "frontend/src/main.jsx")
        drafts = [d for d in drafts
                          if not any(w.startswith("fs:" + f)
                                     for w in d.get("writes", [])
                                     for f in _REACT)]
        drafts += _select_demo_page(bp, profile, notes)
        drafts += _select_tests(bp, profile, notes, drafts)
    else:
        # Quick mode: skip the React frontend, the admin panel and the
        # release tooling.  Drop the bootstrap's frontend files too
        # (package.json, vite config, index.html) so the toolchain has
        # nothing to install -- no npm at all.
        drafts = [d for d in drafts
                          if not any(w.startswith("fs:frontend/")
                                     for w in d.get("writes", []))]
        # Keep the backend tests: they are the cheapest way to prove the
        # API works and the first thing the toolchain's repair loop acts
        # on when a test fails.
        drafts += _select_tests(bp, profile, notes, drafts)
    drafts = _add_gates(drafts)
    _prune_reads(drafts, notes)

    writers = _writers(drafts)
    needs = _edges(drafts, writers)
    _break_cycles(drafts, needs, writers, notes)
    ordered = [drafts[i] for i in _schedule(drafts, needs)]

    chained: list[dict] = []
    for draft in ordered:
        chained.extend(_split(draft))
    instructions = _finish(chained)

    # The stack the blueprint asked for is not the stack being built. Say so
    # here rather than leaving a reader to notice the mismatch themselves.
    declared = ((bp.get("design_context") or {}).get("stack") or {})
    for key, value in sorted(declared.items()):
        target = profile.STACK.get(key)
        if target and str(value).strip().lower() not in target.lower():
            notes.override(f"stack.{key}", str(value), target,
                           "the target profile decides the stack, not the "
                           "proposal")

    problems = isa.validate_program(instructions)
    context = bp.get("design_context") or {}
    # Distinct paths, not instructions: a split file is one file written by
    # three calls, and counting it three times would overstate the project.
    files = {w for i in instructions for w in i["writes"] if w.startswith("fs:")}

    program = blank_program()
    program["source"] = {
        "blueprint_path": blueprint_path,
        "project_name": context.get("project_name")
                        or (bp.get("source") or {}).get("project_name"),
        "compiler_version": COMPILER_VERSION,
        "depth": depth,
    }
    program["target"] = profile.describe()
    program["overrides"] = notes.overrides
    program["gaps"] = notes.gaps
    program["cycles"] = notes.cycles
    program["synthesized"] = notes.synthesized
    program["symbols"] = symbols
    program["instructions"] = instructions
    program["todo"] = [
        {"check": check, "section": section, "status": "open", "findings": []}
        for section in isa.SECTIONS
        for check in _SECTION_CHECKS.get(section, ())
        if any(i["section"] == section for i in instructions)
    ]
    program["stats"] = {
        "instructions": len(instructions),
        "files": len(files),
        "checks": sum(1 for i in instructions if i["op"] == "VERIFY"),
        "est_tokens": sum(i["est_tokens"] for i in instructions),
    }
    program["validation"] = {
        "status": "ok" if not problems else "failed",
        "issues": problems[:_ISSUE_CAP],
        "issue_count": len(problems),
        "truncated": len(problems) > _ISSUE_CAP,
    }
    if problems:
        # The full program rides along on the error, so a caller can save it
        # and read the validation block -- the truncated list included --
        # instead of learning about 200 of its 341 problems.
        error = CompileError(
            f"the compiler produced {len(problems)} illegal instructions, "
            f"which is a compiler bug: " + "; ".join(problems[:3]))
        error.program = program
        raise error
    return program


def compile_file(blueprint_path: str, out_path: str, *,
                 profile_name: str = profiles.DEFAULT,
                 strict: bool = True) -> dict:
    # load_blueprint falls back to a blank template when the path is missing,
    # which is right for a resumable build and wrong here: it would compile a
    # program for an empty design and report success.
    if not os.path.isfile(blueprint_path):
        raise CompileError(f"no blueprint at {blueprint_path}")
    program = compile_blueprint(load_blueprint(blueprint_path),
                                profile_name=profile_name, strict=strict,
                                blueprint_path=blueprint_path)
    save_program(program, out_path)
    return program


# ══════════════════════════════════════════════════════════════════════
#  Reading a program back
# ══════════════════════════════════════════════════════════════════════


def disassemble(program: dict, verbose: bool = False) -> list[str]:
    """The program as a human reads it: one line per call, in order."""
    lines: list[str] = []
    section = None
    for inst in program.get("instructions", []):
        if inst["section"] != section:
            section = inst["section"]
            lines.append("")
            lines.append(f"  ── {section.upper()} " + "─" * (48 - len(section)))
        target = next((w[3:] for w in inst["writes"] if w.startswith("fs:")), "")
        deps = ",".join(str(d) for d in inst["depends_on"][:4])
        if len(inst["depends_on"]) > 4:
            deps += f",+{len(inst['depends_on']) - 4}"
        lines.append(f"  {inst['addr']:>4}  {inst['op']:<16} {target or inst['label']}")
        if verbose:
            lines.append(f"        goal   {inst['prompt_plan']['goal']}")
            lines.append(f"        reads  {', '.join(inst['reads']) or '-'}")
            lines.append(f"        after  {deps or '-'}")
        elif deps:
            lines.append(f"        after {deps}")
    return lines


def program_report(program: dict) -> dict:
    instructions = program.get("instructions", [])
    by_section: dict[str, int] = {}
    by_op: dict[str, int] = {}
    for inst in instructions:
        by_section[inst["section"]] = by_section.get(inst["section"], 0) + 1
        by_op[inst["op"]] = by_op.get(inst["op"], 0) + 1
    return {
        "project": (program.get("source") or {}).get("project_name"),
        "profile": (program.get("target") or {}).get("profile"),
        "instructions": len(instructions),
        "files": program.get("stats", {}).get("files", 0),
        "checks": program.get("stats", {}).get("checks", 0),
        "est_tokens": program.get("stats", {}).get("est_tokens", 0),
        "sections": by_section,
        "opcodes": by_op,
        "overrides": len(program.get("overrides", [])),
        "gaps": len(program.get("gaps", [])),
        "cycles": len(program.get("cycles", [])),
        "synthesized": len(program.get("synthesized", [])),
        "status": (program.get("validation") or {}).get("status"),
    }
