"""
Lazarus Engine - the assembler: one instruction becomes one sendable prompt.

The compiler turns the finished design into *instructions*. An instruction is
a plan: a goal, a
list of addresses to read, a target file, a handful of constraints. It is not
text, and an API cannot be sent a plan.

This module is the last deterministic step before the wire. Given an
instruction, the blueprint it was compiled from, and the program it lives in,
it renders the complete prompt that builds that one file -- role, spec,
surrounding signatures, house conventions, constraints, output discipline.

Two properties make it worth having as a separate stage:

*Offline.* Assembling calls nothing. The same instruction always renders the
same characters, so the prompts can be read, reviewed and diffed today, while
the quota is dead, and a wrong prompt is found by reading it rather than by
paying for a wrong file.

*Declaration, not definition.* A prompt for `PostService` needs to know that
`PostRepository.list_published(limit, offset)` exists, but not what its body
looks like. The blueprint already carries every method contract, so the
signatures of files that do not exist yet can be linked against right now --
the split every linker makes between declaring a symbol and defining it
(Levine, *Linkers and Loaders*). When the executor later runs an instruction
for real, it passes the produced file back in `artifacts` and the declaration
is replaced by the definition. Same renderer, better input.

The one thing the assembler decides rather than reads is the component prop
contract, because the blueprint does not carry one. It is derived here, from
the screen that uses the component and the entity that screen shows -- and
derived by a single function, so the component's own prompt and every
consumer's prompt receive character-identical text. Page and component cannot
disagree about props if neither was asked to invent them.
"""

from __future__ import annotations

import json
import re
from typing import NamedTuple

from . import isa
from . import profiles


class AssemblyError(RuntimeError):
    """Raised when an instruction cannot be rendered into a prompt."""


class Prompt(NamedTuple):
    """
    One rendered prompt, split the way a chat API wants it.

    `system` carries the role and the output discipline, which are identical
    for every instruction in a section and therefore cache well. `user`
    carries the part that differs.
    """

    addr: int
    op: str
    label: str
    target_file: str
    system: str
    user: str
    est_tokens: int

    @property
    def text(self) -> str:
        """The whole prompt as one block, for reading or pasting by hand."""
        return f"[system]\n{self.system}\n\n[user]\n{self.user}"

    def __len__(self) -> int:
        return len(self.system) + len(self.user)


# ══════════════════════════════════════════════════════════════════════
#  Address resolution
# ══════════════════════════════════════════════════════════════════════

_MISSING = object()


def _pointer(doc: object, pointer: str) -> object:
    """
    RFC 6901 lookup that returns _MISSING instead of raising.

    A pointer that misses means the symbol table and the blueprint have drifted
    apart. That is worth reporting as a broken prompt, not worth crashing the
    whole assembly of the others.
    """
    node = doc
    for raw in pointer.lstrip("/").split("/"):
        if raw == "":
            continue
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, list):
            if not token.isdigit() or int(token) >= len(node):
                return _MISSING
            node = node[int(token)]
        elif isinstance(node, dict):
            if token not in node:
                return _MISSING
            node = node[token]
        else:
            return _MISSING
    return node


def _rom(address: str, blueprint: dict, symbols: dict) -> object:
    """The blueprint node behind a `rom:` address, or _MISSING."""
    pointer = symbols.get(address)
    if pointer is None:
        return _MISSING
    return _pointer(blueprint, pointer)


# ══════════════════════════════════════════════════════════════════════
#  Types
# ══════════════════════════════════════════════════════════════════════

# The blueprint speaks in abstract types because it is written before the
# stack is chosen. A prompt is written after, so it should speak Python to a
# Flask file and JavaScript to a React one -- a model prompt that says
# `created_at: datetime` invites a DateTime column, which the SQLite schema
# does not have.
_PY_TYPES = {
    "string": "str", "str": "str", "text": "str", "uuid": "str",
    "int": "int", "integer": "int", "number": "int", "long": "int",
    "float": "float", "double": "float", "decimal": "float",
    "bool": "bool", "boolean": "bool",
    "datetime": "str", "date": "str", "time": "str", "timestamp": "str",
    "json": "dict", "object": "dict", "dict": "dict", "map": "dict",
    "void": "None", "null": "None", "none": "None",
    "bytes": "bytes", "binary": "bytes",
    "any": "object",
}

_JS_TYPES = {
    "string": "string", "str": "string", "text": "string", "uuid": "string",
    "int": "number", "integer": "number", "number": "number", "long": "number",
    "float": "number", "double": "number", "decimal": "number",
    "bool": "boolean", "boolean": "boolean",
    "datetime": "string", "date": "string", "time": "string",
    "timestamp": "string",
    "json": "object", "object": "object", "dict": "object", "map": "object",
    "void": "void", "null": "null", "none": "null",
    "any": "any",
}

_LIST = re.compile(r"^(?:list|array|sequence|set)\s*(?:<|\[)\s*(.+?)\s*(?:>|\])$",
                   re.I)
_OPTIONAL = re.compile(r"^(?:optional|nullable|maybe)\s*(?:<|\[)\s*(.+?)\s*(?:>|\])$",
                       re.I)


def _type(raw: object, lang: str = "py") -> str:
    """
    Render a blueprint type in the target language.

    Unknown types pass through untouched: a type the map does not know is
    almost always the name of a class in the same blueprint, and `Post` is
    already the right word in both languages.
    """
    text = str(raw or "").strip()
    if not text:
        return "object" if lang == "py" else "any"

    table = _PY_TYPES if lang == "py" else _JS_TYPES

    match = _OPTIONAL.match(text)
    if match:
        inner = _type(match.group(1), lang)
        return f"{inner} | None" if lang == "py" else f"{inner}?"

    match = _LIST.match(text)
    if match:
        inner = _type(match.group(1), lang)
        return f"list[{inner}]" if lang == "py" else f"{inner}[]"

    return table.get(text.lower(), text)


def _signature(method: dict, lang: str = "py") -> str:
    """One method as a single readable signature line."""
    parts = []
    for arg in method.get("inputs") or []:
        rendered = f'{arg["name"]}: {_type(arg.get("type"), lang)}'
        if not arg.get("required", True):
            default = arg.get("default")
            rendered += f" = {json.dumps(default, ensure_ascii=False)}"
        parts.append(rendered)

    output = (method.get("output") or {}).get("type")
    returns = _type(output, lang)
    prefix = "static " if method.get("is_static") else ""
    return f'{prefix}{method["name"]}({", ".join(parts)}) -> {returns}'


# ══════════════════════════════════════════════════════════════════════
#  Small formatting helpers
# ══════════════════════════════════════════════════════════════════════

def _phrase(entry: object) -> str:
    """
    One contract clause as a sentence.

    Blueprint clauses are sometimes strings and sometimes small objects
    (`{"type": "ValidationError", "when": "..."}`). Printing the object as a
    Python dict puts quotes and braces into the prompt, which a model then
    copies into the file it writes.
    """
    if isinstance(entry, dict):
        head = (entry.get("type") or entry.get("name")
                or entry.get("error") or "")
        tail = (entry.get("when") or entry.get("description")
                or entry.get("reason") or "")
        joined = f"{head} when {tail}" if head and tail else (head or tail)
        return joined or json.dumps(entry, ensure_ascii=False)
    return str(entry)


_IRREGULAR = {"person": "people", "child": "children", "man": "men",
              "woman": "women", "datum": "data", "index": "indices"}


def _plural(word: str) -> str:
    """
    The English plural of a lowercase noun.

    This is not cosmetic. The result becomes an actual prop name in the file
    the model writes, and every consumer of that component is handed the same
    derived name -- so `categorys` would not merely read badly, it would be
    typed into React code on both sides of the boundary.

    Deliberately small: the rules that cover ordinary entity names, and a short
    table for the irregulars that appear in domain models. Anything stranger
    than this belongs to a real inflection library, and a wrong guess here is
    at least a wrong guess made identically everywhere.
    """
    if word in _IRREGULAR:
        return _IRREGULAR[word]
    if word.endswith("y") and not word.endswith(("ay", "ey", "iy", "oy", "uy")):
        return f"{word[:-1]}ies"          # category -> categories
    if word.endswith(("s", "x", "z", "ch", "sh")):
        return f"{word}es"                # tax -> taxes, dish -> dishes
    if word.endswith("f"):
        return f"{word[:-1]}ves"          # shelf -> shelves
    if word.endswith("fe"):
        return f"{word[:-2]}ves"          # life -> lives
    return f"{word}s"


def _block(title: str, body: str) -> str:
    """A titled block, or nothing at all when the body is empty.

    Returning "" for an empty body matters: an empty `## Relationships`
    heading reads to a model as "this class has none of those", which is a
    claim the blueprint may not be making.
    """
    body = body.rstrip()
    return f"{title}\n{body}" if body else ""


def _join(chunks) -> str:
    return "\n\n".join(c.rstrip() for c in chunks if c and c.strip())


def _bullets(items, marker: str = "-") -> str:
    return "\n".join(f"{marker} {item}" for item in items if item)


def _columns(rows: list[tuple[str, ...]]) -> str:
    """
    Align columns so a wide attribute list stays readable.

    Alignment is not decoration here. A model reading forty columns of a
    schema uses the shape of the block to keep name, type and nullability
    associated; ragged text is where `nullable=False` starts landing on the
    wrong column.
    """
    if not rows:
        return ""
    width = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    lines = []
    for row in rows:
        cells = [cell.ljust(width[i]) for i, cell in enumerate(row[:-1])]
        cells.append(row[-1])
        lines.append("  " + "  ".join(cells).rstrip())
    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════════
#  ROM renderers - the specification the prompt is built from
# ══════════════════════════════════════════════════════════════════════

def _render_context(node: dict) -> str:
    keep = ("project_name", "one_liner", "audience", "tone", "primary_goal",
            "language", "brand_notes", "content_kinds")
    rows = []
    for key in keep:
        value = node.get(key)
        if not value:
            continue
        if isinstance(value, list):
            value = ", ".join(str(v) for v in value)
        rows.append(f"{key.replace('_', ' ')}: {value}")
    return _block("## Project", "\n".join(rows))


def _render_class(node: dict, lang: str = "py") -> str:
    head = (f'## Class {node["name"]}   '
            f'({node.get("layer", "?")} layer, module {node.get("module", "?")}, '
            f'{node.get("stereotype", "?")})')
    parts = [f'{head}\n{node.get("purpose", "")}'.rstrip()]

    if node.get("extends"):
        parts.append(f'Extends {node["extends"]}. Inherit its attributes and '
                     f'methods rather than repeating them.')
    if node.get("implements"):
        parts.append(f'Implements: {", ".join(node["implements"])}.')

    rows = []
    for attribute in node.get("attributes") or []:
        constraints = ", ".join(attribute.get("constraints") or [])
        rows.append((
            attribute["name"],
            _type(attribute.get("type"), lang),
            "null" if attribute.get("nullable") else "not null",
            constraints or "-",
            attribute.get("description", ""),
        ))
    parts.append(_block("Attributes", _columns(rows)))

    rows = []
    for relation in node.get("relationships") or []:
        rows.append((
            relation.get("kind", "?"),
            relation.get("target", "?"),
            relation.get("multiplicity", "?"),
            relation.get("description", ""),
        ))
    parts.append(_block("Relationships", _columns(rows)))

    methods = []
    for method in node.get("methods") or []:
        lines = [f"  {_signature(method, lang)}"]
        if method.get("description"):
            lines.append(f'      {method["description"]}')
        for label, key in (("raises", "raises"),
                           ("requires", "preconditions"),
                           ("guarantees", "postconditions"),
                           ("side effects", "side_effects")):
            for entry in method.get(key) or []:
                lines.append(f"      {label}: {_phrase(entry)}")
        # `calls` is why this class is scheduled after another one; saying so
        # stops the model inventing a local helper that already exists.
        for target in method.get("calls") or []:
            lines.append(f"      calls: {target}")
        methods.append("\n".join(lines))
    parts.append(_block("Methods", "\n\n".join(methods)))

    return _join(parts)


def _render_table(node: dict, profile) -> str:
    rows = []
    for column in node.get("columns") or []:
        declared = str(column.get("sql_type", ""))
        remap = profile.remap_sql(declared)
        actual = remap.mapped if remap.changed else declared

        flags = []
        if column.get("primary_key"):
            flags.append("PRIMARY KEY")
        if column.get("unique"):
            flags.append("UNIQUE")
        if column.get("default") is not None:
            flags.append(f'DEFAULT {column["default"]}')

        note = column.get("description", "")
        if remap.changed:
            # The override is stated inline rather than in a footnote: a model
            # that sees `TEXT` with no explanation tends to "correct" it back
            # to the type it knows from Postgres.
            note = f"{note}  [{declared} -> {actual}: {remap.reason}]".strip()

        rows.append((
            column["name"],
            actual,
            "NULL" if column.get("nullable") else "NOT NULL",
            " ".join(flags) or "-",
            note,
        ))

    parts = [f'## Table {node["name"]}\n{node.get("description", "")}'.rstrip(),
             _columns(rows)]

    for key in node.get("foreign_keys") or []:
        parts.append(f'FOREIGN KEY ({key.get("column")}) REFERENCES '
                     f'{key.get("references")}')
    for index in node.get("indexes") or []:
        if isinstance(index, dict):
            columns = ", ".join(index.get("columns") or [])
            parts.append(f'INDEX {index.get("name", "")} ({columns})'.strip())
        else:
            parts.append(f"INDEX {index}")
    return _join(parts)


def _render_endpoint(node: dict, profile) -> str:
    head = f'## {node.get("method", "GET")} {node.get("path", "")}'
    parts = [f'{head}\n{node.get("purpose", "")}'.rstrip()]

    facts = [f'handler: {node.get("handler", "?")}',
             f'auth: {node.get("auth", "none")}']
    if node.get("module"):
        facts.append(f'module: {node["module"]}')
    parts.append(_bullets(facts))

    for label, key in (("Path and query parameters", "parameters"),
                       ("Request body", "request_fields"),
                       ("Response body", "response_fields")):
        rows = []
        for field in node.get(key) or []:
            rows.append((
                field.get("name", "?"),
                _type(field.get("type"), "py"),
                "required" if field.get("required", True) else "optional",
                field.get("description", ""),
            ))
        parts.append(_block(label, _columns(rows)))

    codes = node.get("status_codes") or node.get("responses") or []
    if codes:
        rendered = []
        for entry in codes:
            if isinstance(entry, dict):
                rendered.append(f'{entry.get("code")}: {entry.get("when", "")}')
            else:
                rendered.append(str(entry))
        parts.append(_block("Status codes", _bullets(rendered)))

    return _join(parts)


def _render_screen(node: dict) -> str:
    head = f'## Screen {node.get("name") or node.get("id")}'
    parts = [f'{head}\n{node.get("purpose", "")}'.rstrip()]

    facts = []
    for label, key in (("route", "route"), ("shows", "shows"),
                       ("access", "access"), ("kind", "kind")):
        value = node.get(key)
        if value:
            if isinstance(value, list):
                value = ", ".join(str(v) for v in value)
            facts.append(f"{label}: {value}")
    parts.append(_bullets(facts))

    for label, key in (("Sections", "sections"), ("Actions", "actions"),
                       ("Components used", "components"),
                       ("Calls", "calls")):
        entries = node.get(key) or []
        rendered = []
        for entry in entries:
            if isinstance(entry, dict):
                name = entry.get("name") or entry.get("id") or "?"
                detail = entry.get("description") or entry.get("purpose") or ""
                rendered.append(f"{name}: {detail}".rstrip(": "))
            else:
                rendered.append(str(entry))
        parts.append(_block(label, _bullets(rendered)))

    return _join(parts)


def _render_enum(node: dict) -> str:
    rows = []
    for value in node.get("values") or []:
        if isinstance(value, dict):
            rows.append((str(value.get("name", "?")),
                         str(value.get("description", ""))))
        else:
            rows.append((str(value), ""))
    return _join([f'## Enum {node.get("name", "?")}\n'
                  f'{node.get("description", "")}'.rstrip(),
                  _columns(rows)])


def _render_module(node: dict) -> str:
    parts = [f'## Module {node.get("name") or node.get("id")}\n'
             f'{node.get("purpose", "")}'.rstrip()]
    if node.get("depends_on"):
        parts.append(f'Depends on: {", ".join(node["depends_on"])}')
    if node.get("owns"):
        parts.append(f'Owns: {", ".join(node["owns"])}')
    return _join(parts)


def _render_rom(address: str, blueprint: dict, symbols: dict, profile) -> str:
    """Dispatch a `rom:` address to the renderer for its kind."""
    node = _rom(address, blueprint, symbols)
    if node is _MISSING:
        raise AssemblyError(
            f"{address} does not resolve. The symbol table and the blueprint "
            f"have drifted apart; recompile before assembling.")

    kind = address.split(":", 1)[1].split(".", 1)[0]
    if kind == "context":
        return _render_context(node)
    if kind == "class":
        return _render_class(node)
    if kind == "table":
        return _render_table(node, profile)
    if kind == "endpoint":
        return _render_endpoint(node, profile)
    if kind == "screen":
        return _render_screen(node)
    if kind == "enum":
        return _render_enum(node)
    if kind == "module":
        return _render_module(node)
    if kind == "architecture":
        return _block("## Architecture",
                      json.dumps(node, ensure_ascii=False, indent=2))
    # A kind nobody has taught the assembler about is still better shown as
    # JSON than dropped silently.
    return _block(f"## {address}", json.dumps(node, ensure_ascii=False, indent=2))


# ══════════════════════════════════════════════════════════════════════
#  Component contracts - decided here so both sides agree
# ══════════════════════════════════════════════════════════════════════

def _screens_using(component: str, blueprint: dict) -> list[dict]:
    screens = ((blueprint.get("ui") or {}).get("screens")) or []
    return [s for s in screens if component in (s.get("components") or [])]


def _entity_for(component: str, blueprint: dict) -> dict | None:
    """
    The entity a component most likely renders.

    Two cheap signals, in order: the entity named by a screen that uses the
    component, and the entity whose name is a prefix of the component's own
    (`PostCard` -> `Post`). Cheap is the point -- this has to be a pure
    function of the blueprint so that every caller derives the same answer.
    """
    classes = blueprint.get("classes") or []
    entities = {c["name"]: c for c in classes
                if c.get("stereotype") == "entity"}

    for screen in _screens_using(component, blueprint):
        shows = screen.get("shows")
        if isinstance(shows, str) and shows in entities:
            return entities[shows]
        for name in (shows or []) if isinstance(shows, list) else []:
            if name in entities:
                return entities[name]

    for name in sorted(entities, key=len, reverse=True):
        if component.startswith(name):
            return entities[name]
    return None


def _component_role(component: str) -> tuple[str, str]:
    """
    The name-keyword contract decision, with the word that made it.

    Returned as one call so the decision and its audit trail cannot drift
    apart: whoever picks the props also writes the "Role:" line into the
    contract, and a reader can see the heuristic was a guess from the name,
    not a fact from the blueprint.
    """
    for role, words in (("filter", ("Filter", "Search", "Sort", "Picker")),
                        ("list", ("List", "Table", "Grid")),
                        ("form", ("Form", "Editor"))):
        for word in words:
            if word in component:
                return role, word
    return "single item", ""


def _component_contract(component: str, blueprint: dict) -> str:
    """
    The prop contract for one component.

    The blueprint records that a screen uses `PostCard` and nothing more: no
    props, no types. Left there, the page prompt and the component prompt each
    invent a shape, and the two shapes disagree -- which is the single most
    likely way a generated frontend breaks.

    So the contract is derived, once, here. Both the component's own prompt
    and every page that consumes it are handed the output of this function, so
    disagreement is not possible: neither side was asked to decide.
    """
    users = _screens_using(component, blueprint)
    entity = _entity_for(component, blueprint)

    lines = [f"### <{component} />"]
    if users:
        names = ", ".join(s.get("name") or s.get("id") for s in users)
        lines.append(f"Used by: {names}")

    props: list[tuple[str, ...]] = []
    if entity is not None:
        singular = entity["name"].lower()
        plural = _plural(singular)
        # A filter is not a form. It offers the choices it was given and
        # reports which one was picked; it owns no draft value and submits
        # nothing. Folding the two together hands a CategoryFilter an
        # onSubmit it has no use for and denies it the list it exists to show.
        # The guess is stated in the contract, not silently applied: the
        # name-matched keyword is right there for the reader to dispute.
        role, word = _component_role(component)
        lines.append("Role: " + role
                     + (f' (matched "{word}" in the name)' if word else ""))
        if role == "filter":
            props.append((plural, f'{entity["name"]}[]', "required",
                          f"the {plural} that can be chosen from"))
            props.append(("selected", "string?", "optional",
                          "id or slug of the active choice, null for none"))
            props.append(("onSelect", "(next) => void", "required",
                          "called with the new choice, null when cleared"))
        elif role == "list":
            props.append((plural, f'{entity["name"]}[]', "required",
                          f"the {plural} to render"))
            props.append(("loading", "boolean", "optional",
                          "true while the fetch is in flight"))
            props.append(("error", "string?", "optional",
                          "message to show instead of the list"))
        elif role == "form":
            props.append(("value", entity["name"], "required",
                          "the current field values"))
            props.append(("onChange", "(next) => void", "required",
                          "called with the whole next value"))
            props.append(("onSubmit", "() => void", "required",
                          "called when the form is submitted"))
            props.append(("busy", "boolean", "optional",
                          "disables the controls while submitting"))
        else:
            props.append((singular, entity["name"], "required",
                          f"the {singular} to render"))

        shape = [(a["name"], _type(a.get("type"), "js"),
                  "" if a.get("nullable") else "always present")
                 for a in (entity.get("attributes") or [])]
        lines.append(_block(
            f'Props', _columns(props)))
        lines.append(_block(
            f'Shape of a {entity["name"]} object', _columns(shape)))
    else:
        # No entity to hang props on, but every form at minimum accepts
        # submission and reports busy state; listing nothing would tell the
        # component "take no data props" while its page hands it onSubmit.
        if any(word in component for word in ("Form", "Editor")):
            role, word = _component_role(component)
            lines.append(f"Role: form (matched \"{word}\" in the name; "
                         "no entity matched)")
            props.append(("onSubmit", "() => void", "required",
                          "called when the form is submitted"))
            props.append(("busy", "boolean", "optional",
                          "disables the controls while submitting"))
            lines.append(_block("Props", _columns(props)))
        else:
            # Truly presentational: no entity, no standard role that implies
            # a known contract. Honest gap beats guessed props.
            lines.append("Role: presentational (no entity and no name "
                         "keyword matched)")
            props.append(("(none derived)", "", "",
                          "presentational only; take no data props"))
            lines.append(_block("Props", _columns(props)))

    return _join(lines)


# ══════════════════════════════════════════════════════════════════════
#  RAM renderers - declarations of files not written yet
# ══════════════════════════════════════════════════════════════════════

# Addresses that exist purely to order the schedule. They carry no content, so
# rendering them would add a heading and nothing under it.
_ORDERING_ONLY = ("checkpoint", "verified")


def _declaration(instruction: dict, blueprint: dict, symbols: dict,
                 profile) -> str:
    """
    What an instruction will have produced, stated as a signature.

    Derived from the same ROM node the instruction itself reads, so the
    declaration a consumer sees and the specification the producer was given
    cannot describe different things.
    """
    op = instruction["op"]
    operands = instruction.get("operands") or {}
    target = next((w[3:] for w in instruction["writes"]
                   if w.startswith("fs:")), "")

    def rom_class(name: str) -> dict | None:
        node = _rom(f"rom:class.{name}", blueprint, symbols)
        return None if node is _MISSING else node

    head = f"### {target}" if target else f"### {instruction['label']}"

    # ── backend classes: name plus method signatures ──────────────────
    if op in ("EMIT_MODEL", "EMIT_REPOSITORY", "EMIT_SERVICE", "EMIT_DTO",
              "EMIT_MIDDLEWARE", "EMIT_UTIL"):
        name = (operands.get("class") or operands.get("name")
                or instruction["label"].rsplit(".", 1)[-1])
        node = rom_class(name)
        if op == "EMIT_UTIL" and node is None:
            # The enums util writes str/Enum constants, not a class the
            # blueprint declares; fabricating a `class enums:` header would
            # invite exactly that mistake. The one-line summary is honest.
            return _join([head, isa.describe(op)])
        lines = [head]
        if op == "EMIT_MODEL":
            table = operands.get("table") or ""
            lines.append(f"class {name}(Base):"
                         + (f'  # __tablename__ = "{table}"' if table else ""))
            if node:
                rows = [(a["name"], _type(a.get("type")),
                         "" if a.get("nullable") else "not null")
                        for a in (node.get("attributes") or [])]
                lines.append(_columns(rows))
        else:
            lines.append(f"class {name}:")
            if node:
                for method in node.get("methods") or []:
                    lines.append(f"    {_signature(method)}")
            if not node or not (node.get("methods") or []):
                lines.append("    (no methods declared in the blueprint)")
        return _join(lines)

    # ── routes: the endpoints the blueprint registers on this module ──
    if op == "EMIT_ROUTE":
        module = operands.get("module") or ""
        endpoints = ((blueprint.get("api") or {}).get("endpoints")) or []
        rows = [(e.get("method", "GET"), e.get("path", ""),
                 e.get("handler", ""))
                for e in endpoints if e.get("module") == module]
        return _join([head,
                      f'Flask Blueprint for module {module}.' if module else "",
                      _columns(rows)])

    # ── the route registry: which modules exist and what to import ────
    if op == "REGISTER_ROUTE":
        # The compiler passes `modules` (plural) here, not `module`. Reading the
        # singular key meant this branch rendered an empty module list, so the
        # model had to invent the import names -- and it invented the raw
        # blueprint ids (`from .m_auth import ...`) while `route_file()` had
        # already written those files under their slugged names (`auth.py`).
        # Every generated project then died at import time on the first request.
        # So state both names explicitly: the file to import from, and the
        # blueprint symbol that file defines.
        modules = operands.get("modules")
        if not isinstance(modules, list) or not modules:
            single = operands.get("module")
            modules = [single] if single else []
        endpoints = ((blueprint.get("api") or {}).get("endpoints")) or []
        rows = []
        for module in modules:
            file_stem = profile.slug(module)
            prefixes = sorted({
                str(e.get("path") or "").rsplit("/", 1)[0]
                for e in endpoints if e.get("module") == module
            } - {""})
            rows.append((f"from .{file_stem} import {file_stem}_bp",
                         f"{file_stem}_bp",
                         prefixes[0] if prefixes else ""))
        return _join([
            head,
            "The route registry. Import exactly these modules -- the file "
            "names below are the files that were written, not the blueprint "
            "module ids -- and register each blueprint on the app.",
            _columns(rows),
        ])

    # ── frontend ──────────────────────────────────────────────────────
    if op == "EMIT_COMPONENT":
        return _component_contract(
            operands.get("component") or instruction["label"].rsplit(".", 1)[-1],
            blueprint)

    if op == "EMIT_API_CLIENT":
        module = operands.get("module") or ""
        endpoints = [e for e in
                     ((blueprint.get("api") or {}).get("endpoints")) or []
                     if e.get("module") == module]

        # `CategoryController.index` and `PostController.index` both want to be
        # `index()`. One JS module cannot export that name twice, so a bare
        # last-segment name silently loses an endpoint. Names that collide are
        # qualified by their entity -- all of them, not just the later ones, so
        # the naming does not depend on the order endpoints happen to be in.
        bases = [(e.get("handler") or "").split(".")[-1] or e.get("id", "")
                 for e in endpoints]
        collides = {b for b in bases if bases.count(b) > 1}

        rows = []
        for endpoint, base in zip(endpoints, bases):
            function = base
            if base in collides:
                owner = (endpoint.get("handler") or "").split(".")
                entity = owner[-2].replace("Controller", "") if len(owner) > 1 else ""
                if entity:
                    plural = _plural(entity.lower())
                    function = f"{base}{plural[:1].upper()}{plural[1:]}"

            path = endpoint.get("path", "")
            # Endpoint paths in the blueprint already carry the prefix. Adding
            # it again produces /api/api/posts, which is a 404 the model would
            # have no way to notice.
            if not path.startswith(profile.API_PREFIX):
                path = f"{profile.API_PREFIX}{path}"

            rows.append((f"{function}()",
                         f'{endpoint.get("method", "GET")} {path}'))
        return _join([head, "Named exports, one per endpoint:", _columns(rows)])

    if op in ("EMIT_PAGE", "EMIT_ADMIN_PAGE", "EMIT_ADMIN_SHELL"):
        name = (operands.get("screen") or operands.get("entity")
                or operands.get("name") or instruction["label"].rsplit(".", 1)[-1])
        return _join([head, f"Default export: a React component for {name}."])

    if op == "EMIT_TOKENS":
        return _join([head,
                      "CSS custom properties on :root. Every colour, space, "
                      "radius, shadow and type step in the product comes from "
                      "here. This file is frozen: read the variable names, "
                      "never redefine them."])

    if op == "EMIT_UI_CONTRACT":
        return _join([head,
                      "The prop contract of the shared primitives (Button, "
                      "Input, Select, Textarea, Checkbox, Modal, Table, Card, "
                      "Badge, Alert, Spinner, EmptyState, Pagination). Import "
                      "them from frontend/src/ui/; do not re-implement any of "
                      "them locally."])

    if op in ("EMIT_SCHEMA", "EMIT_MIGRATION"):
        # Deliberately only the column names. Whoever reads this declaration
        # is already being shown the full table in its specification section,
        # and a second copy with its own type column is how two descriptions
        # of one table start to disagree.
        table = operands.get("table") or ""
        node = _rom(f"rom:table.{table}", blueprint, symbols)
        columns = ([c["name"] for c in (node.get("columns") or [])]
                   if node is not _MISSING else [])
        return _join([head,
                      f'CREATE TABLE {table} ({", ".join(columns)})'
                      if columns else f"CREATE TABLE {table}"])

    # ── everything else: the file exists, and that is all a reader needs ──
    return _join([head, isa.describe(op)])


def _render_ram(address: str, blueprint: dict, symbols: dict,
                writers: dict, profile, artifacts: dict) -> str:
    """
    A `ram:` address, resolved to the real file when there is one and to a
    declaration when there is not.
    """
    if address.split(":", 1)[1].split(".", 1)[0] in _ORDERING_ONLY:
        return ""

    produced = artifacts.get(address)
    if produced:
        return _join([f"### {address}", produced.rstrip()])

    instruction = writers.get(address)
    if instruction is None:
        # Not an error: a program can legitimately read an address the
        # profile seeds rather than an instruction writes.
        return ""
    return _declaration(instruction, blueprint, symbols, profile)


# ══════════════════════════════════════════════════════════════════════
#  CONST renderers
# ══════════════════════════════════════════════════════════════════════

def _render_const(address: str, program: dict, blueprint: dict, symbols: dict,
                  writers: dict, profile, artifacts: dict) -> str:
    if address == "const:profile":
        target = program.get("target") or {}
        stack = target.get("stack") or {}
        rows = [(key.replace("_", " "), str(value))
                for key, value in stack.items()]
        facts = [
            f'backend runs on port {target.get("backend_port")}, '
            f'frontend on {target.get("frontend_port")}',
            f'every API path is prefixed with {target.get("api_prefix")}',
        ]
        frozen = target.get("frozen") or []
        if frozen:
            facts.append("frozen files, readable but never written: "
                         + ", ".join(frozen))
        return _join(["## Target stack", _columns(rows), _bullets(facts)])

    produced = artifacts.get(address)
    if produced:
        return _join([f"## {address} (frozen, read only)", produced.rstrip()])

    instruction = writers.get(address)
    if instruction is not None:
        return _join(["## Frozen, read only",
                      _declaration(instruction, blueprint, symbols, profile)])
    return ""


# ══════════════════════════════════════════════════════════════════════
#  Assembly
# ══════════════════════════════════════════════════════════════════════

_ROLES = {
    "bootstrap": "a senior engineer setting up a new Flask and React "
                 "repository",
    "data": "a senior backend engineer who writes SQLAlchemy and SQLite "
            "schemas",
    "backend": "a senior Flask engineer",
    "frontend": "a senior React engineer",
    "admin": "a senior React engineer building an admin panel",
    "release": "a senior engineer wiring a Flask and React project together",
}

_OUTPUT_RULE = """\
Return the complete contents of that one file and nothing else.
No explanation before it, no summary after it, no markdown code fences, no
"the rest is unchanged". What you return is written to disk verbatim, so
anything that is not the file becomes a syntax error."""

# A VERIFY instruction produces no file. Handing it the file-writing system
# message tells it to return a file, while the check rules tell it to return
# JSON, and one of the two has to lose.
_AUDIT_RULE = """\
You are auditing work that has already been written. You produce no file.
Return one JSON object and nothing else: no prose around it, no markdown code
fences. What you return is parsed, so anything that is not JSON is a failure
to report rather than a report."""


def _system(instruction: dict, target_file: str) -> str:
    role = _ROLES.get(instruction["section"], "a senior software engineer")
    if instruction["op"] == "VERIFY":
        return (f"You are {role}, reviewing the finished project.\n"
                f"You are given the part of the specification this check "
                f"covers, and the list of files that were built.\n\n"
                f"{_AUDIT_RULE}")
    return (f"You are {role}.\n"
            f"You are given the specification for exactly one file of a larger "
            f"project, together with the signatures of the files around it.\n"
            f"You write that one file: {target_file or 'as specified below'}.\n\n"
            f"{_OUTPUT_RULE}")


def _symbol_name(address: str, writers: dict) -> str:
    """`ram:model.Post` -> `Post (backend/models/post.py)`.

    The last dotted segment of a RAM address is the symbol the generated code
    refers to; the file comes from whichever instruction writes it, so the
    reader is told both what to call the thing and where it will appear.
    """
    symbol = address.split(":", 1)[-1].split(".")[-1]
    owner = writers.get(address) or {}
    path = next((w[3:] for w in owner.get("writes") or []
                 if w.startswith("fs:")), "")
    return f"`{symbol}` in `{path}`" if path else f"`{symbol}`"


def _index_writers(program: dict) -> dict:
    """address -> the single instruction that writes it."""
    writers: dict[str, dict] = {}
    for instruction in program.get("instructions") or []:
        for address in instruction.get("writes") or []:
            writers.setdefault(address, instruction)
    return writers


def assemble(instruction: dict, blueprint: dict, program: dict, *,
             artifacts: dict | None = None,
             profile=None,
             writers: dict | None = None) -> Prompt:
    """
    Render one instruction into the prompt that builds its file.

    `artifacts` maps an address to content already produced by an earlier
    instruction. Anything found there replaces the derived declaration, which
    is what turns an offline dry run into a real build without changing a
    single renderer.
    """
    artifacts = artifacts or {}
    symbols = program.get("symbols") or {}
    writers = _index_writers(program) if writers is None else writers
    if profile is None:
        profile = profiles.get((program.get("target") or {}).get("profile")
                               or profiles.DEFAULT)

    plan = instruction.get("prompt_plan") or {}
    target_file = next((w[3:] for w in instruction.get("writes") or []
                        if w.startswith("fs:")), "")

    spec: list[str] = []
    context: list[str] = []
    rules: list[str] = []

    # An address can be reachable twice: `rom:table.accounts` is part of the
    # model's specification, and `ram:schema.accounts` declares the file built
    # from that same table. Rendering both would print the schema twice, which
    # costs tokens and invites the model to treat the second copy as a second,
    # subtly different table.
    seen: set[str] = set()

    def once(block: str) -> str:
        key = " ".join(block.split())
        if not key or key in seen:
            return ""
        seen.add(key)
        return block

    for address in plan.get("sections") or []:
        if address.startswith("rules."):
            body = profile.RULES.get(address.split(".", 1)[1])
            if body:
                rules.append(body)
        elif address.startswith("rom:"):
            spec.append(once(_render_rom(address, blueprint, symbols, profile)))
        elif address.startswith("const:"):
            block = once(_render_const(address, program, blueprint, symbols,
                                       writers, profile, artifacts))
            # The profile is the frame for everything else, so it leads;
            # frozen assets are context, not specification.
            (spec if address == "const:profile" else context).append(block)
        elif address.startswith("ram:"):
            context.append(once(_render_ram(address, blueprint, symbols,
                                            writers, profile, artifacts)))

    # A component's prop contract is nowhere in the blueprint: a screen names
    # the components it uses and stops. Every consumer's prompt is handed a
    # derived contract, so if the component itself is not handed the same one,
    # the two sides agree only by luck. Same function, both directions.
    if instruction["op"] == "EMIT_COMPONENT":
        component = (instruction.get("operands") or {}).get("component")
        if component:
            spec.append(once(_component_contract(component, blueprint)))

    body = [f'# Task\n{plan.get("goal", "")}']

    # EXTEND continues a file an earlier call left half-finished. Without the
    # text of that half in front of it, the model is being asked to append to
    # something it cannot see, and it will invent the part it is supposed to
    # be preserving. `writes` names the file; the artifact store holds what
    # is in it so far.
    far = (artifacts.get(f"fs:{target_file}")
           if instruction["op"] == "EXTEND" and target_file else None)

    if target_file and instruction["op"] != "EXTEND":
        body.append(f"Write this file, in full:  `{target_file}`")

    if instruction["op"] == "EXTEND":
        if far:
            seen.add(" ".join(far.split()))
            body.append(_block(
                f"# The file so far - `{target_file}`",
                f"{far.rstrip()}\n\nContinue this file. Reproduce every line "
                f"above unchanged and add what the task asks for. Your reply "
                f"replaces the file on disk, so anything you leave out is "
                f"deleted."))
        else:
            # The dry run: no execution has happened, so there is no earlier
            # text to show. Say that plainly rather than printing a heading
            # over nothing, which would read as "the file is empty".
            body.append(_block(
                "# The file so far",
                f"An earlier call already wrote part of `{target_file}`, and "
                f"its text is not available here. Write only the part this "
                f"task names, in a form that appends cleanly to what came "
                f"before."))

    body.append(_block("# Specification", _join(spec)))

    if plan.get("forward_declared"):
        # A cut dependency edge. The consumer is told the name exists and
        # told not to wait for it, which is the whole point of cutting.
        #
        # The compiler records these as addresses, because that is what it
        # reasons about. A model has no idea what `ram:model.Post` is, and
        # asked to import it will write exactly that -- so the address is
        # translated back into the name the code will actually use.
        named = [_symbol_name(a, writers) for a in plan["forward_declared"]]
        body.append(_block(
            "# Declared but not built yet",
            _bullets(named)
            + "\nRefer to these by name. Do not define them here, and do not "
              "import them at module scope if that would be circular."))

    body.append(_block(
        "# Already specified elsewhere - use these, do not rewrite them",
        _join(context)))

    auditing = instruction["op"] == "VERIFY"

    # An auditor is judging the project, not one file. Its `reads` name the
    # few addresses its check is scoped to, which is right for ordering and
    # useless as evidence: "is any import pointing at a file that was never
    # generated" cannot be answered without knowing which files exist. The
    # program is the authority on that, so the manifest comes from there.
    if auditing:
        built = sorted({address[3:] for other in program.get("instructions") or []
                        for address in other.get("writes") or []
                        if address.startswith("fs:")})
        if built:
            body.append(_block(
                f"# Every file in the finished project ({len(built)})",
                _bullets(built)
                + "\nAn import that resolves to anything not on this list is a "
                  "broken import. Nothing outside this list was generated."))

    body.append(_block("# Conventions", "\n\n".join(rules)))
    body.append(_block("# Requirements", _bullets(plan.get("must_include") or [])))

    if not auditing:
        # "do not modify any other file" is advice to a writer. An auditor
        # writes nothing, so the same line only muddies what it is being
        # asked for.
        body.append(_block("# Do not", _bullets(plan.get("forbid") or [])))

    test = instruction.get("test") or {}
    if test.get("assertions") and not auditing:
        body.append(_block(
            "# This file is checked for",
            _bullets(f"`{a}`" for a in test["assertions"])))

    if auditing:
        # The assertions are the check itself, not a property of some file.
        # Stated as the closing instruction they read as the question being
        # asked; stated as "this file is checked for" they read as nonsense.
        body.append(_block(
            "# Report on",
            _bullets(test.get("assertions") or [plan.get("goal", "")])
            + "\nReturn the JSON object described above. If everything holds, "
              "return passed=true with an empty findings list."))
    elif target_file:
        if instruction["op"] == "EXTEND" and not far:
            # No earlier text to reproduce, so asking for the whole file would
            # be asking the model to guess the half it was not shown. The
            # executor appends what comes back.
            body.append(f"# Output\nOnly the new part of "
                        f"`{target_file}`, ready to append. Nothing else.")
        else:
            body.append(f"# Output\nThe complete contents of `{target_file}`.")

    return Prompt(
        addr=instruction["addr"],
        op=instruction["op"],
        label=instruction["label"],
        target_file=target_file,
        system=_system(instruction, target_file),
        user=_join(body),
        est_tokens=instruction.get("est_tokens", 0),
    )


def assemble_program(blueprint: dict, program: dict, *,
                     artifacts: dict | None = None) -> list[Prompt]:
    """
    Every instruction rendered, in execution order.

    Control instructions are skipped: a CHECKPOINT is a barrier for the
    executor, not a question for the model.
    """
    profile = profiles.get((program.get("target") or {}).get("profile")
                           or profiles.DEFAULT)
    writers = _index_writers(program)
    prompts = []
    for instruction in program.get("instructions") or []:
        if instruction["op"] == "CHECKPOINT":
            continue
        prompts.append(assemble(instruction, blueprint, program,
                                artifacts=artifacts, profile=profile,
                                writers=writers))
    return prompts
