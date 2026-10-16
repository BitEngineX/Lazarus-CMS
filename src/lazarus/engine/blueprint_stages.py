"""
The nine build/apply stage pairs, stateless.

Each `build_X` composes one prompt from the shared kit and the store queries,
calls the model once, and returns the parsed reply; each `_apply_X` folds a
validated reply into the blueprint data. No threads, no checkpointing, no
I/O of their own -- orchestration (blueprint_engine) and the unit driver
(blueprint_units) decide when they run.
"""

from __future__ import annotations

import json
import re

from .lib import AIError, ask_json
from .proposal_engine import iter_items
from .blueprint_store import class_by_id, classes_of, entity_classes
from .blueprint_units import (_TYPE_RULE, _as_list, _architecture_block,
                              _class_roster, _clean, _context_block,
                              _enum_roster, _ident, _method_roster,
                              _notes_block, _str_list)



_SYSTEM = (
    "You are a senior software architect producing a precise object-oriented "
    "design model. Reply with one JSON object only, no prose, no code fences. "
    "Your first character is { and your last character is }. Do not reason in "
    "the open before answering - think inside the JSON fields themselves. "
    "All text you write is English."
)


# The free model reasons in plain text before it answers, and that reasoning
# comes out of the same token budget as the JSON. A ceiling that only fits the
# answer produces a reply truncated mid-object, which is unparseable and costs
# three requests before ask_json gives up. Tokens are cheap here; calls are not.
_TOKENS = {
    "context": 5000,
    "architecture": 5000,
    "inventory": 4000,
    "class": 5000,
    "methods": 8000,
    "tables": 8000,
    "ui": 6000,
    "api": 6000,
    "usecases": 6000,
}



# ══════════════════════════════════════════════════════════════════════
#  Stage 1 - design context
# ══════════════════════════════════════════════════════════════════════

_CONTEXT_SHAPE = """{
  "project_name": "...",
  "project_type": "...",
  "one_liner": "one sentence",
  "stack": {"frontend": "...", "backend": "...", "database": "...", "hosting": "..."},
  "actors": [{"id": "visitor", "name": "Visitor", "description": "..."}],
  "capabilities": [{"id": "cap1", "actor": "visitor", "statement": "verb phrase, one thing the actor can do", "source_ids": ["fr2"]}],
  "entity_hints": ["NounInEnglish"],
  "page_hints": ["Home"],
  "integrations": ["service name"],
  "nfr": {"response_time": "...", "concurrent_users": "...", "uptime": "...", "security": "..."},
  "out_of_scope": ["..."]
}"""



def _proposal_digest(proposal: dict, per_answer: int = 260) -> str:
    rows = []
    for section, item in iter_items(proposal):
        answer = str(item.get("answer") or "").strip()
        if answer:
            rows.append(f'[{section}] {item["id"]}: {answer[:per_answer]}')
    return "\n".join(rows)



def build_context(proposal: dict, notes: str = "") -> dict:
    brief = proposal.get("project_brief") or {}
    prompt = f"""Below is an approved software project proposal, written for a
human client. Distil it into a compact design context that an architect will
use to derive classes, a database schema and use cases.

BRIEF (may be empty - if so, derive these facts from the answers):
{json.dumps(brief, ensure_ascii=False, indent=2) if brief else "(missing)"}

PROPOSAL ANSWERS:
{_proposal_digest(proposal)}

Rules:
- Write everything in English even though the proposal may be in another language.
- "capabilities" is the most important field: one entry per distinct thing an
  actor can do. Aim for 10-20. Each is a short verb phrase. These become use cases.
- "entity_hints" are English singular nouns that look like persistent data.
- Every "stack" slot must name one concrete technology, never a list.
- "out_of_scope" must repeat what the proposal excluded, so nothing downstream
  designs a feature the client already declined.
{_notes_block(notes)}
Return ONLY this JSON:
{_CONTEXT_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.25, max_tokens=_TOKENS["context"])
    if not isinstance(raw, dict):
        raise AIError("design context was not a JSON object")

    stack = raw.get("stack") if isinstance(raw.get("stack"), dict) else {}
    context = {
        "project_name": _clean(raw.get("project_name") or brief.get("project_name"), 120)
        or "Untitled Project",
        "project_type": _clean(raw.get("project_type") or brief.get("project_type"), 60),
        "one_liner": _clean(raw.get("one_liner"), 300),
        "stack": {k: _clean(v, 80) for k, v in stack.items()},
        "actors": [],
        "capabilities": [],
        "entity_hints": _str_list(raw.get("entity_hints"), 60),
        "page_hints": _str_list(raw.get("page_hints"), 60),
        "integrations": _str_list(raw.get("integrations"), 80),
        "nfr": raw.get("nfr") if isinstance(raw.get("nfr"), dict) else {},
        "out_of_scope": _str_list(raw.get("out_of_scope"), 120),
    }

    for index, actor in enumerate(_as_list(raw.get("actors")), 1):
        if not isinstance(actor, dict):
            continue
        context["actors"].append(
            {
                "id": _clean(actor.get("id") or f"actor{index}", 40),
                "name": _clean(actor.get("name"), 60),
                "description": _clean(actor.get("description"), 200),
            }
        )

    known_actors = {a["id"] for a in context["actors"]}
    for index, capability in enumerate(_as_list(raw.get("capabilities")), 1):
        if not isinstance(capability, dict):
            continue
        statement = _clean(capability.get("statement"), 200)
        if not statement:
            continue
        actor = _clean(capability.get("actor"), 40)
        context["capabilities"].append(
            {
                "id": _clean(capability.get("id") or f"cap{index}", 40),
                "actor": actor if actor in known_actors else (
                    context["actors"][0]["id"] if context["actors"] else "user"
                ),
                "statement": statement,
                "source_ids": _str_list(capability.get("source_ids"), 20),
            }
        )

    if not context["capabilities"]:
        raise AIError("design context contained no capabilities")
    return context



# ══════════════════════════════════════════════════════════════════════
#  Stage 2 - architecture
# ══════════════════════════════════════════════════════════════════════

_ARCH_SHAPE = """{
  "style": "e.g. layered monolith",
  "layers": [{"id": "presentation", "name": "Presentation", "responsibility": "...", "depends_on": ["application"]}],
  "modules": [{"id": "m_auth", "name": "Authentication", "responsibility": "...", "layer_span": ["presentation", "application", "data"], "depends_on": ["m_core"]}]
}"""



def build_architecture(data: dict, notes: str = "") -> dict:
    prompt = f"""Design the architecture for this system.

DESIGN CONTEXT:
{_context_block(data)}

Rules:
- Use 3 to 5 layers. Layer ids are lowercase single words.
- Use 3 to 7 modules, each a cohesive slice of the product's capabilities.
  Module ids start with "m_". Every capability in the context must plausibly
  belong to exactly one module.
- "depends_on" must only reference ids you defined here, and must not contain
  cycles. A lower layer never depends on a higher one.
- Choose a style that actually fits the stack in the context, not the most
  fashionable one.
{_notes_block(notes)}
Return ONLY this JSON:
{_ARCH_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.25, max_tokens=_TOKENS["architecture"])
    if not isinstance(raw, dict):
        raise AIError("architecture was not a JSON object")

    layers = []
    for layer in _as_list(raw.get("layers")):
        if not isinstance(layer, dict):
            continue
        layer_id = _clean(layer.get("id"), 40).lower().replace(" ", "_")
        if layer_id:
            layers.append(
                {
                    "id": layer_id,
                    "name": _clean(layer.get("name"), 60) or layer_id.title(),
                    "responsibility": _clean(layer.get("responsibility"), 300),
                    "depends_on": _str_list(layer.get("depends_on"), 40),
                }
            )

    modules = []
    for module in _as_list(raw.get("modules")):
        if not isinstance(module, dict):
            continue
        module_id = _clean(module.get("id"), 40).lower().replace(" ", "_")
        if module_id:
            modules.append(
                {
                    "id": module_id,
                    "name": _clean(module.get("name"), 60) or module_id,
                    "responsibility": _clean(module.get("responsibility"), 300),
                    "layer_span": _str_list(module.get("layer_span"), 40),
                    "depends_on": _str_list(module.get("depends_on"), 40),
                }
            )

    if not layers or not modules:
        raise AIError("architecture had no layers or no modules")
    return {"style": _clean(raw.get("style"), 80) or "layered", "layers": layers, "modules": modules}



# ══════════════════════════════════════════════════════════════════════
#  Stage 3 - class inventory, one call per module
# ══════════════════════════════════════════════════════════════════════

_INVENTORY_SHAPE = """{
  "classes": [{"name": "User", "stereotype": "entity", "layer": "application", "purpose": "one sentence"}],
  "enums": [{"name": "UserRole", "description": "...", "values": [{"name": "ADMIN", "description": "..."}]}]
}"""


_STEREOTYPES = {
    "entity", "service", "repository", "controller", "dto", "value_object", "util",
}



def build_inventory(data: dict, module: dict, notes: str = "") -> dict:
    layer_ids = [layer["id"] for layer in data["architecture"]["layers"]]
    prompt = f"""Name the classes that belong to ONE module. Do not design them
yet - names, stereotypes and one-line purposes only.

DESIGN CONTEXT:
{_context_block(data)}

ARCHITECTURE:
{_architecture_block(data)}

THE MODULE YOU ARE FILLING: {module["id"]} - {module.get("name")}
Its responsibility: {_clean(module.get("responsibility"), 300)}

Classes already named in other modules (never duplicate these):
{_class_roster(data)}

Rules:
- 3 to 8 classes. Class names are English PascalCase singular nouns.
- "stereotype" is exactly one of: {", ".join(sorted(_STEREOTYPES))}.
- "layer" is exactly one of: {", ".join(layer_ids)}.
- Every persistent noun this module owns needs an "entity" class. Behaviour that
  spans entities belongs in a "service". Database access belongs in a
  "repository". HTTP handling belongs in a "controller".
- Only declare an enum for a genuinely closed set of values. Enum names are
  PascalCase, member names UPPER_SNAKE_CASE.
- Do not invent classes for anything listed in out_of_scope.
{_notes_block(notes)}
Return ONLY this JSON:
{_INVENTORY_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.3, max_tokens=_TOKENS["inventory"])
    if not isinstance(raw, dict):
        raise AIError("inventory was not a JSON object")

    valid_layers = set(layer_ids)
    classes = []
    for entry in _as_list(raw.get("classes")):
        if not isinstance(entry, dict):
            continue
        name = _ident(entry.get("name"))
        if not name:
            continue
        stereotype = _clean(entry.get("stereotype"), 30).lower()
        layer = _clean(entry.get("layer"), 30).lower()
        classes.append(
            {
                "id": name,
                "name": name,
                "module": module["id"],
                "layer": layer if layer in valid_layers else layer_ids[-1],
                "stereotype": stereotype if stereotype in _STEREOTYPES else "service",
                "purpose": _clean(entry.get("purpose"), 300),
                "extends": None,
                "implements": [],
                "attributes": [],
                "relationships": [],
                "methods": [],
            }
        )

    enums = []
    for entry in _as_list(raw.get("enums")):
        if not isinstance(entry, dict):
            continue
        name = _ident(entry.get("name"))
        if not name:
            continue
        values = []
        for value in _as_list(entry.get("values")):
            if isinstance(value, dict) and _ident(value.get("name")):
                values.append(
                    {
                        "name": _ident(value.get("name")),
                        "description": _clean(value.get("description"), 200),
                    }
                )
            elif _ident(value):
                values.append({"name": _ident(value), "description": ""})
        if values:
            enums.append(
                {
                    "id": name,
                    "name": name,
                    "module": module["id"],
                    "description": _clean(entry.get("description"), 250),
                    "values": values,
                }
            )

    if not classes:
        raise AIError(f'module {module["id"]} produced no classes')
    return {"classes": classes, "enums": enums}



def _apply_inventory(data: dict, module: dict, result: dict) -> None:
    known = {c["id"] for c in classes_of(data)}
    for entry in result["classes"]:
        if entry["id"] not in known:
            data["classes"].append(entry)
            known.add(entry["id"])

    known_enums = {e["id"] for e in data["enums"]}
    for entry in result["enums"]:
        if entry["id"] not in known_enums:
            data["enums"].append(entry)
            known_enums.add(entry["id"])



# ══════════════════════════════════════════════════════════════════════
#  Stage 4 - class detail, one call per class
# ══════════════════════════════════════════════════════════════════════

_CLASS_SHAPE = """{
  "extends": null,
  "implements": [],
  "attributes": [{"name": "email", "type": "string", "visibility": "private", "description": "...", "nullable": false, "default": null, "constraints": ["unique"]}],
  "relationships": [{"kind": "composition", "target": "Profile", "multiplicity": "1..1", "description": "..."}],
  "methods": [{"name": "register", "summary": "one line saying what it does"}]
}"""


_VISIBILITY = {"public", "private", "protected", "internal"}

_REL_KINDS = {"association", "aggregation", "composition", "dependency", "inheritance"}



def build_class_detail(data: dict, class_id: str, notes: str = "") -> dict:
    entry = class_by_id(data, class_id)
    if entry is None:
        raise AIError(f"unknown class {class_id}")

    prompt = f"""Design ONE class in detail: its data and the names of its
methods. Do not write method contracts yet.

DESIGN CONTEXT:
{_context_block(data)}

ALL CLASSES IN THE SYSTEM (reference these, never invent new ones):
{_class_roster(data)}

ENUMS:
{_enum_roster(data)}

THE CLASS YOU ARE DESIGNING: {entry["id"]}
Stereotype: {entry.get("stereotype")}   Module: {entry.get("module")}   Layer: {entry.get("layer")}
Purpose: {_clean(entry.get("purpose"), 300)}

Rules:
- {_TYPE_RULE}
- Attribute names are camelCase. 3 to 12 attributes for an entity; a service or
  controller usually has only its injected collaborators.
- Every entity needs an "id" attribute plus createdAt, and updatedAt if it is
  ever edited.
- "relationships" kind is one of: {", ".join(sorted(_REL_KINDS))}. "target" must
  be a class id from the roster. Leave the list empty rather than inventing one.
- "extends" is null unless a real parent exists on the roster.
- 3 to 10 methods. Method names are camelCase verbs. Include the methods this
  class's stereotype implies: a repository needs findById/save/delete, a
  controller needs one handler per endpoint it owns.
- Every method summary is one line. The full contract comes later.
{_notes_block(notes)}
Return ONLY this JSON:
{_CLASS_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.3, max_tokens=_TOKENS["class"])
    if not isinstance(raw, dict):
        raise AIError(f"class {class_id} detail was not a JSON object")

    attributes = []
    for attribute in _as_list(raw.get("attributes")):
        if not isinstance(attribute, dict):
            continue
        name = _ident(attribute.get("name"))
        if not name:
            continue
        visibility = _clean(attribute.get("visibility"), 20).lower()
        attributes.append(
            {
                "name": name,
                "type": _clean(attribute.get("type"), 80) or "string",
                "visibility": visibility if visibility in _VISIBILITY else "private",
                "description": _clean(attribute.get("description"), 300),
                "nullable": bool(attribute.get("nullable")),
                "default": attribute.get("default"),
                "constraints": _str_list(attribute.get("constraints"), 80),
            }
        )

    relationships = []
    for relationship in _as_list(raw.get("relationships")):
        if not isinstance(relationship, dict):
            continue
        target = _ident(relationship.get("target"))
        if not target:
            continue
        kind = _clean(relationship.get("kind"), 30).lower()
        relationships.append(
            {
                "kind": kind if kind in _REL_KINDS else "association",
                "target": target,
                "multiplicity": _clean(relationship.get("multiplicity"), 20) or "1..1",
                "description": _clean(relationship.get("description"), 250),
            }
        )

    methods = []
    seen = set()
    for method in _as_list(raw.get("methods")):
        if isinstance(method, dict):
            name, summary = _ident(method.get("name")), _clean(method.get("summary"), 250)
        else:
            name, summary = _ident(method), ""
        if name and name not in seen:
            seen.add(name)
            methods.append({"name": name, "summary": summary})

    if not methods:
        raise AIError(f"class {class_id} produced no methods")

    return {
        "extends": _ident(raw.get("extends")) or None,
        "implements": [_ident(x) for x in _as_list(raw.get("implements")) if _ident(x)],
        "attributes": attributes,
        "relationships": relationships,
        "methods": methods,
    }



def _apply_class_detail(data: dict, class_id: str, detail: dict) -> None:
    """
    Merge detail into a class, preserving method contracts already paid for.

    On a repair pass this runs a second time. Rebuilding the method list from
    scratch would throw away every contract stage 5 generated, so methods that
    survive under the same name keep everything they already have.
    """
    entry = class_by_id(data, class_id)
    if entry is None:
        raise KeyError(f"unknown class {class_id}")

    existing = {m["name"]: m for m in entry.get("methods") or [] if m.get("name")}
    merged = []
    for stub in detail["methods"]:
        previous = existing.get(stub["name"])
        if previous and previous.get("inputs") is not None:
            if stub["summary"]:
                previous["summary"] = stub["summary"]
            merged.append(previous)
        else:
            merged.append(dict(stub))

    entry["extends"] = detail["extends"]
    entry["implements"] = detail["implements"]
    entry["attributes"] = detail["attributes"]
    entry["relationships"] = detail["relationships"]
    entry["methods"] = merged



# ══════════════════════════════════════════════════════════════════════
#  Stage 5 - method contracts, batched
# ══════════════════════════════════════════════════════════════════════

_METHOD_SHAPE = """{
  "methods": [{
    "name": "register",
    "visibility": "public",
    "is_static": false,
    "description": "what it does, two sentences at most",
    "inputs": [{"name": "email", "type": "string", "description": "...", "required": true, "default": null}],
    "output": {"type": "User", "description": "what comes back"},
    "raises": [{"type": "DuplicateEmailError", "when": "..."}],
    "preconditions": ["..."],
    "postconditions": ["..."],
    "side_effects": ["INSERT into users"],
    "calls": ["UserRepository.save"]
  }]
}"""



def build_methods(data: dict, class_id: str, batch: list[dict], notes: str = "") -> dict:
    entry = class_by_id(data, class_id)
    if entry is None:
        raise AIError(f"unknown class {class_id}")

    wanted = "\n".join(f'- {m["name"]}: {_clean(m.get("summary"), 200)}' for m in batch)
    attributes = "\n".join(
        f'- {a["name"]}: {a["type"]} - {_clean(a.get("description"), 100)}'
        for a in entry.get("attributes") or []
    ) or "(none)"

    prompt = f"""Write the full contract for {len(batch)} methods of one class.

DESIGN CONTEXT:
{_context_block(data)}

ALL CLASSES:
{_class_roster(data, 60)}

ENUMS:
{_enum_roster(data)}

METHODS THAT EXIST ELSEWHERE (the only things "calls" may reference):
{_method_roster(data)}

THE CLASS: {entry["id"]} ({entry.get("stereotype")}) - {_clean(entry.get("purpose"), 200)}
Its attributes:
{attributes}

WRITE CONTRACTS FOR EXACTLY THESE METHODS, no others:
{wanted}

Rules:
- {_TYPE_RULE}
- A method that returns nothing has output type "void" and still needs a
  description of its effect.
- "calls" lists other methods this one invokes, written Class.method, and every
  entry must appear in the roster above. Use an empty list rather than guessing.
- "preconditions" are what must already be true when the method is entered.
  "postconditions" are what is guaranteed true when it returns normally.
- "side_effects" name concrete effects: rows written, emails sent, files stored.
  A pure method has an empty list.
- "raises" covers real failure modes. Exception type names are PascalCase and
  end in Error.
- Be specific. No placeholder wording, no "depends on requirements".
{_notes_block(notes)}
Return ONLY this JSON:
{_METHOD_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.3, max_tokens=_TOKENS["methods"])
    if not isinstance(raw, dict):
        raise AIError(f"method batch for {class_id} was not a JSON object")

    wanted_names = {m["name"] for m in batch}
    contracts = {}
    for method in _as_list(raw.get("methods")):
        if not isinstance(method, dict):
            continue
        name = _ident(method.get("name"))
        if name not in wanted_names:
            continue

        inputs = []
        for parameter in _as_list(method.get("inputs")):
            if not isinstance(parameter, dict) or not _ident(parameter.get("name")):
                continue
            inputs.append(
                {
                    "name": _ident(parameter.get("name")),
                    "type": _clean(parameter.get("type"), 80) or "string",
                    "description": _clean(parameter.get("description"), 300),
                    "required": bool(parameter.get("required", True)),
                    "default": parameter.get("default"),
                }
            )

        output = method.get("output")
        if not isinstance(output, dict):
            output = {"type": "void", "description": ""}

        raises = []
        for failure in _as_list(method.get("raises")):
            if isinstance(failure, dict) and _clean(failure.get("type"), 60):
                raises.append(
                    {
                        "type": _clean(failure.get("type"), 60),
                        "when": _clean(failure.get("when"), 250),
                    }
                )

        visibility = _clean(method.get("visibility"), 20).lower()
        contracts[name] = {
            "id": f"{class_id}.{name}",
            "name": name,
            "visibility": visibility if visibility in _VISIBILITY else "public",
            "is_static": bool(method.get("is_static")),
            "summary": "",
            "description": _clean(method.get("description"), 700),
            "inputs": inputs,
            "output": {
                "type": _clean(output.get("type"), 80) or "void",
                "description": _clean(output.get("description"), 300),
            },
            "raises": raises,
            "preconditions": _str_list(method.get("preconditions"), 250),
            "postconditions": _str_list(method.get("postconditions"), 250),
            "side_effects": _str_list(method.get("side_effects"), 250),
            "calls": _str_list(method.get("calls"), 120),
        }

    if not contracts:
        raise AIError(f"no usable contracts for {class_id}")
    return contracts



def _apply_methods(data: dict, class_id: str, contracts: dict) -> None:
    entry = class_by_id(data, class_id)
    if entry is None:
        raise KeyError(f"unknown class {class_id}")
    for index, method in enumerate(entry["methods"]):
        contract = contracts.get(method.get("name"))
        if contract:
            contract["summary"] = method.get("summary", "")
            entry["methods"][index] = contract



# ══════════════════════════════════════════════════════════════════════
#  Stage 6 - physical data model
# ══════════════════════════════════════════════════════════════════════

_TABLE_SHAPE = """{
  "tables": [{
    "name": "users",
    "maps_to_class": "User",
    "description": "...",
    "columns": [{"name": "id", "sql_type": "BIGSERIAL", "nullable": false, "primary_key": true, "unique": false, "default": null, "description": "..."}],
    "foreign_keys": [{"column": "profile_id", "references": "profiles.id", "on_delete": "CASCADE"}],
    "indexes": [{"name": "idx_users_email", "columns": ["email"], "unique": true}],
    "validations": ["email matches RFC 5322"]
  }]
}"""



def build_tables(data: dict, batch: list[dict], notes: str = "") -> dict:
    database = (data["design_context"].get("stack") or {}).get("database") or "PostgreSQL"
    described = []
    for entry in batch:
        attributes = "\n".join(
            f'    {a["name"]}: {a["type"]}'
            + (" nullable" if a.get("nullable") else "")
            + (f' [{", ".join(a["constraints"])}]' if a.get("constraints") else "")
            for a in entry.get("attributes") or []
        )
        relationships = "\n".join(
            f'    {r["kind"]} -> {r["target"]} ({r["multiplicity"]})'
            for r in entry.get("relationships") or []
        )
        described.append(
            f'{entry["id"]}: {_clean(entry.get("purpose"), 150)}\n'
            f"  attributes:\n{attributes or '    (none)'}\n"
            f"  relationships:\n{relationships or '    (none)'}"
        )

    prompt = f"""Map these classes onto physical {database} tables.

TARGET DATABASE: {database}

ALL ENTITY CLASSES IN THE SYSTEM (for resolving foreign keys):
{", ".join(c["id"] for c in entity_classes(data))}

ENUMS:
{_enum_roster(data)}

CLASSES TO MAP (produce exactly one table for each):
{chr(10).join(described)}

Rules:
- Table names are snake_case plural. Column names are snake_case.
- Use real {database} types, not generic ones.
- Every table has a primary key. Every foreign key column ends in _id and its
  "references" is written table.column pointing at a table that exists or will
  exist for one of the entity classes listed above.
- "on_delete" is one of CASCADE, RESTRICT, SET NULL.
- Index anything that will be filtered or joined on, and every unique business
  key such as an email or slug.
- "validations" are rules the application enforces, not SQL constraints.
{_notes_block(notes)}
Return ONLY this JSON:
{_TABLE_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.25, max_tokens=_TOKENS["tables"])
    if not isinstance(raw, dict):
        raise AIError("table batch was not a JSON object")

    wanted = {entry["id"] for entry in batch}
    tables = []
    for table in _as_list(raw.get("tables")):
        if not isinstance(table, dict):
            continue
        name = _clean(table.get("name"), 60)
        maps_to = _ident(table.get("maps_to_class"))
        if not name or maps_to not in wanted:
            continue

        columns = []
        for column in _as_list(table.get("columns")):
            if not isinstance(column, dict) or not _clean(column.get("name"), 60):
                continue
            columns.append(
                {
                    "name": _clean(column.get("name"), 60),
                    "sql_type": _clean(column.get("sql_type"), 60) or "TEXT",
                    "nullable": bool(column.get("nullable")),
                    "primary_key": bool(column.get("primary_key")),
                    "unique": bool(column.get("unique")),
                    "default": column.get("default"),
                    "description": _clean(column.get("description"), 250),
                }
            )
        if not columns:
            continue

        foreign_keys = [
            {
                "column": _clean(fk.get("column"), 60),
                "references": _clean(fk.get("references"), 120),
                "on_delete": _clean(fk.get("on_delete"), 20).upper() or "RESTRICT",
            }
            for fk in _as_list(table.get("foreign_keys"))
            if isinstance(fk, dict) and _clean(fk.get("column"), 60)
        ]
        indexes = [
            {
                "name": _clean(index.get("name"), 80),
                "columns": _str_list(index.get("columns"), 60),
                "unique": bool(index.get("unique")),
            }
            for index in _as_list(table.get("indexes"))
            if isinstance(index, dict) and _str_list(index.get("columns"), 60)
        ]

        tables.append(
            {
                "name": name,
                "maps_to_class": maps_to,
                "description": _clean(table.get("description"), 300),
                "columns": columns,
                "foreign_keys": foreign_keys,
                "indexes": indexes,
                "validations": _str_list(table.get("validations"), 200),
            }
        )

    if not tables:
        raise AIError("table batch produced no usable tables")
    return {"tables": tables}



def _apply_tables(data: dict, batch: list[dict], result: dict) -> None:
    existing = data["data_model"]["tables"]
    replacing = {entry["id"] for entry in batch}
    data["data_model"]["tables"] = [
        table for table in existing if table.get("maps_to_class") not in replacing
    ] + result["tables"]



# ══════════════════════════════════════════════════════════════════════
#  Stage 7 - screens and endpoints
# ══════════════════════════════════════════════════════════════════════

_UI_SHAPE = """{
  "screens": [{"id": "scr_contact", "name": "Contact", "route": "/contact", "actor": "visitor", "purpose": "...", "components": ["ContactForm"], "calls": ["POST /api/contact"]}]
}"""


_API_SHAPE = """{
  "endpoints": [{
    "id": "ep_contact_create",
    "method": "POST",
    "path": "/api/contact",
    "purpose": "...",
    "auth": "public",
    "handler": "ContactController.create",
    "request": {"fields": [{"name": "email", "type": "string", "required": true, "description": "..."}]},
    "response": {"type": "ContactMessage", "description": "..."},
    "status_codes": [{"code": 201, "when": "created"}, {"code": 422, "when": "validation failed"}]
  }]
}"""


_HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE"}



def build_ui(data: dict, notes: str = "") -> dict:
    actors = ", ".join(a["id"] for a in data["design_context"].get("actors") or []) or "user"
    prompt = f"""Design the screens of this product.

DESIGN CONTEXT:
{_context_block(data)}

Rules:
- One screen per distinct thing an actor does. Cover every capability in the
  context; nothing in out_of_scope gets a screen.
- "route" is a real URL path starting with /. "actor" is one of: {actors}.
- "components" are PascalCase UI component names, 2 to 6 per screen.
- "calls" lists the endpoints the screen hits, written "METHOD /path". Leave it
  empty for a purely static screen.
{_notes_block(notes)}
Return ONLY this JSON:
{_UI_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.3, max_tokens=_TOKENS["ui"])
    if not isinstance(raw, dict):
        raise AIError("ui was not a JSON object")

    screens = []
    for index, screen in enumerate(_as_list(raw.get("screens")), 1):
        if not isinstance(screen, dict) or not _clean(screen.get("name"), 80):
            continue
        screens.append(
            {
                "id": _clean(screen.get("id") or f"scr{index}", 60),
                "name": _clean(screen.get("name"), 80),
                "route": _clean(screen.get("route"), 120) or "/",
                "actor": _clean(screen.get("actor"), 40),
                "purpose": _clean(screen.get("purpose"), 300),
                "components": _str_list(screen.get("components"), 60),
                "calls": _str_list(screen.get("calls"), 120),
            }
        )
    if not screens:
        raise AIError("ui produced no screens")
    return {"screens": screens}



def build_api(data: dict, module: dict, notes: str = "") -> dict:
    controllers = [
        c for c in classes_of(data)
        if c.get("module") == module["id"] and c.get("stereotype") in ("controller", "service")
    ]
    handlers = []
    for entry in controllers:
        for method in entry.get("methods") or []:
            if method.get("name"):
                handlers.append(f'{entry["id"]}.{method["name"]}: {_clean(method.get("description") or method.get("summary"), 100)}')

    prompt = f"""Design the HTTP endpoints owned by ONE module.

DESIGN CONTEXT:
{_context_block(data)}

MODULE: {module["id"]} - {_clean(module.get("responsibility"), 250)}

THE ONLY METHODS THAT MAY BE A HANDLER:
{chr(10).join(handlers) or "(none - return an empty endpoint list)"}

ALL CLASSES (for response types):
{_class_roster(data, 50)}

Rules:
- {_TYPE_RULE}
- "method" is one of {", ".join(sorted(_HTTP_METHODS))}. "path" starts with /api/.
- "handler" must be exactly one of the methods listed above.
- "auth" is one of: public, authenticated, admin.
- Always include the failure status codes, not just the happy path.
- A GET endpoint has no request fields; put filters in the path or leave the
  field list empty.
{_notes_block(notes)}
Return ONLY this JSON:
{_API_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.25, max_tokens=_TOKENS["api"])
    if not isinstance(raw, dict):
        raise AIError(f'api for {module["id"]} was not a JSON object')

    endpoints = []
    for index, endpoint in enumerate(_as_list(raw.get("endpoints")), 1):
        if not isinstance(endpoint, dict):
            continue
        http_method = _clean(endpoint.get("method"), 10).upper()
        path = _clean(endpoint.get("path"), 200)
        if http_method not in _HTTP_METHODS or not path:
            continue

        request = endpoint.get("request") if isinstance(endpoint.get("request"), dict) else {}
        fields = [
            {
                "name": _ident(field.get("name")),
                "type": _clean(field.get("type"), 80) or "string",
                "required": bool(field.get("required", True)),
                "description": _clean(field.get("description"), 250),
            }
            for field in _as_list(request.get("fields"))
            if isinstance(field, dict) and _ident(field.get("name"))
        ]

        response = endpoint.get("response") if isinstance(endpoint.get("response"), dict) else {}
        codes = [
            {"code": int(code.get("code")), "when": _clean(code.get("when"), 200)}
            for code in _as_list(endpoint.get("status_codes"))
            if isinstance(code, dict) and str(code.get("code", "")).isdigit()
        ]

        endpoints.append(
            {
                "id": _clean(endpoint.get("id") or f'ep_{module["id"]}_{index}', 80),
                "module": module["id"],
                "method": http_method,
                "path": path,
                "purpose": _clean(endpoint.get("purpose"), 300),
                "auth": _clean(endpoint.get("auth"), 30).lower() or "public",
                "handler": _clean(endpoint.get("handler"), 120),
                "request": {"fields": fields},
                "response": {
                    "type": _clean(response.get("type"), 80) or "void",
                    "description": _clean(response.get("description"), 300),
                },
                "status_codes": codes,
            }
        )
    return {"endpoints": endpoints}



def _apply_api(data: dict, module: dict, result: dict) -> None:
    data["api"]["endpoints"] = [
        endpoint for endpoint in data["api"]["endpoints"]
        if endpoint.get("module") != module["id"]
    ] + result["endpoints"]



# ══════════════════════════════════════════════════════════════════════
#  Stage 8 - use cases
# ══════════════════════════════════════════════════════════════════════

_USECASE_SHAPE = """{
  "use_cases": [{
    "id": "uc_submit_contact",
    "capability": "cap1",
    "name": "Submit contact form",
    "actor": "visitor",
    "trigger": "...",
    "preconditions": ["..."],
    "main_flow": [{"step": 1, "by": "actor", "action": "...", "calls": []}, {"step": 2, "by": "system", "action": "...", "calls": ["ContactController.create"]}],
    "alternate_flows": [{"condition": "email invalid", "steps": ["..."]}],
    "postconditions": ["..."]
  }]
}"""



def build_use_cases(data: dict, batch: list[dict], notes: str = "") -> dict:
    listed = "\n".join(f'- {c["id"]} ({c["actor"]}): {c["statement"]}' for c in batch)
    endpoints = "\n".join(
        f'{e["method"]} {e["path"]} -> {e.get("handler")}' for e in data["api"]["endpoints"]
    ) or "(none)"

    prompt = f"""Write the use cases for {len(batch)} capabilities, in the style
of a UML sequence: every system step names the method it invokes.

DESIGN CONTEXT:
{_context_block(data)}

METHODS THAT EXIST (the only things "calls" may reference):
{_method_roster(data)}

ENDPOINTS:
{endpoints}

CAPABILITIES TO COVER (exactly one use case each):
{listed}

Rules:
- "by" is either "actor" or "system". Actor steps have an empty "calls" list.
- Every entry in "calls" must be written Class.method and must appear in the
  method roster above. Never invent one.
- The main flow is the success path only, 4 to 9 steps, numbered from 1.
- "alternate_flows" covers the realistic failures: invalid input, not found,
  not authorised, external service down.
- "postconditions" state what is true afterwards, in terms of stored data.
{_notes_block(notes)}
Return ONLY this JSON:
{_USECASE_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.3, max_tokens=_TOKENS["usecases"])
    if not isinstance(raw, dict):
        raise AIError("use case batch was not a JSON object")

    wanted = {c["id"] for c in batch}
    use_cases = []
    for index, use_case in enumerate(_as_list(raw.get("use_cases")), 1):
        if not isinstance(use_case, dict) or not _clean(use_case.get("name"), 120):
            continue
        capability = _clean(use_case.get("capability"), 40)

        flow = []
        for step_number, step in enumerate(_as_list(use_case.get("main_flow")), 1):
            if not isinstance(step, dict) or not _clean(step.get("action"), 400):
                continue
            by = _clean(step.get("by"), 20).lower()
            flow.append(
                {
                    "step": step_number,
                    "by": by if by in ("actor", "system") else "system",
                    "action": _clean(step.get("action"), 400),
                    "calls": _str_list(step.get("calls"), 120),
                }
            )
        if not flow:
            continue

        alternates = [
            {
                "condition": _clean(alternate.get("condition"), 200),
                "steps": _str_list(alternate.get("steps"), 300),
            }
            for alternate in _as_list(use_case.get("alternate_flows"))
            if isinstance(alternate, dict) and _clean(alternate.get("condition"), 200)
        ]

        use_cases.append(
            {
                "id": _clean(use_case.get("id") or f"uc{index}", 60),
                "capability": capability if capability in wanted else (batch[0]["id"] if batch else ""),
                "name": _clean(use_case.get("name"), 120),
                "actor": _clean(use_case.get("actor"), 40),
                "trigger": _clean(use_case.get("trigger"), 250),
                "preconditions": _str_list(use_case.get("preconditions"), 250),
                "main_flow": flow,
                "alternate_flows": alternates,
                "postconditions": _str_list(use_case.get("postconditions"), 250),
            }
        )

    if not use_cases:
        raise AIError("use case batch produced nothing usable")
    return {"use_cases": use_cases}



def _apply_use_cases(data: dict, batch: list[dict], result: dict) -> None:
    replacing = {c["id"] for c in batch}
    data["use_cases"] = [
        use_case for use_case in data["use_cases"]
        if use_case.get("capability") not in replacing
    ] + result["use_cases"]



# ══════════════════════════════════════════════════════════════════════
#  Fast Mode - the single-call quick map (FB)
#
#  Standard spends 40-90 calls walking nine stages over ~30 units. Quick
#  buys the whole design in ONE call (max 3 under a failing API) with a
#  compact schema, and everything the model did not say is filled
#  rule-based from the template catalog below - never by retrying. The
#  output is a blueprint of the same schema the standard stages produce,
#  so the compiler and the assembler cannot tell a quick run happened.
# ══════════════════════════════════════════════════════════════════════

QUICK_MAX_PAGES = 12

QUICK_MAX_ENTITIES = 6

QUICK_MAX_ATTRIBUTES = 12

QUICK_MAX_CAPABILITIES = 12

# The token ceiling for the one big call. Bigger than any standard stage
# because the reply carries the whole design, still far under what a
# reasoning model can return in one piece.
_QUICK_TOKENS = 12000

_QUICK_SHAPE = """{
  "project_name": "...",
  "one_liner": "one sentence",
  "actors": [{"id": "visitor", "name": "Visitor"}],
  "capabilities": ["browse posts", "publish a post"],
  "entities": [{"name": "Post", "attributes": [{"name": "title", "type": "string", "description": "..."}], "relations": [{"target": "Author", "kind": "composition"}]}],
  "pages": [{"template": "list", "name": "Posts", "route": "/posts", "purpose": "browse posts", "entity": "Post", "actions": ["list", "read"]}]
}"""


# The template map that ships inside the wheel: ten page shapes a quick
# build knows how to render. Every quick page names one of these ids, so
# the model picks from what exists instead of inventing page kinds the
# build side has never heard of. A page the model returns that names no
# template here falls back to the closest fit and is marked degraded.
PAGE_TEMPLATES: tuple[dict, ...] = (
    {
        "id": "home", "name": "Home", "route": "/",
        "purpose": "landing page that introduces the product",
        "sections": ["hero", "highlights", "call to action"],
        "components": ["HeroSection", "FeatureGrid", "CtaBanner"],
    },
    {
        "id": "list", "name": "List", "route": "/items",
        "purpose": "browse a collection with filters and pagination",
        "sections": ["toolbar", "item grid", "pagination"],
        "components": ["ListToolbar", "ItemCard", "Pagination"],
    },
    {
        "id": "detail", "name": "Detail", "route": "/items/:id",
        "purpose": "everything about one record on a single page",
        "sections": ["header", "body", "related"],
        "components": ["DetailHeader", "DetailBody"],
    },
    {
        "id": "form", "name": "Form", "route": "/new",
        "purpose": "create or edit one record",
        "sections": ["fields", "actions"],
        "components": ["FormFields", "FormActions"],
    },
    {
        "id": "auth", "name": "Sign in", "route": "/login",
        "purpose": "sign in or register",
        "sections": ["credentials", "providers"],
        "components": ["AuthForm"],
    },
    {
        "id": "dashboard", "name": "Dashboard", "route": "/dashboard",
        "purpose": "overview with stats and recent activity",
        "sections": ["stat cards", "recent activity"],
        "components": ["StatCard", "ActivityFeed"],
    },
    {
        "id": "profile", "name": "Profile", "route": "/profile",
        "purpose": "one person's identity and activity",
        "sections": ["identity", "activity"],
        "components": ["AvatarCard", "ActivityList"],
    },
    {
        "id": "settings", "name": "Settings", "route": "/settings",
        "purpose": "account and application preferences",
        "sections": ["preference groups", "save actions"],
        "components": ["SettingsForm"],
    },
    {
        "id": "contact", "name": "Contact", "route": "/contact",
        "purpose": "reach the owner: form and contact details",
        "sections": ["contact form", "contact details"],
        "components": ["ContactForm", "ContactInfo"],
    },
    {
        "id": "error", "name": "Not found", "route": "/404",
        "purpose": "friendly miss with a way back",
        "sections": ["message", "navigation"],
        "components": ["ErrorPanel"],
    },
)

_TEMPLATE_IDS = {template["id"] for template in PAGE_TEMPLATES}


def build_quick_map(proposal: dict, notes: str = "") -> dict:
    """
    The one call quick is built on. Returns a compact design map:
    actors, capabilities, entities and at most 12 template-anchored pages.

    Uses `attempts=1`: a parse failure comes back as a plain AIError and
    the CALLER decides whether the budget allows another try - the map
    call never retries behind the budget's back.
    """
    brief = proposal.get("project_brief") or {}
    catalog = "\n".join(
        f'- {template["id"]}: {template["purpose"]} '
        f'(sections: {", ".join(template["sections"])})'
        for template in PAGE_TEMPLATES
    )
    prompt = f"""Below is an approved software project proposal. Design the
QUICK version of it in one shot: the smallest site that is genuinely usable.

BRIEF (may be empty - if so, derive these facts from the answers):
{json.dumps(brief, ensure_ascii=False, indent=2) if brief else "(missing)"}

PROPOSAL ANSWERS (condensed):
{_proposal_digest(proposal, per_answer=160)}

PAGE TEMPLATES - every page MUST name one of these ids:
{catalog}

Rules:
- Write everything in English even though the proposal may be another language.
- 1 to {QUICK_MAX_PAGES} pages. Pick the pages that make the product usable:
  the home page, the main collection, its detail and form, plus whatever else
  is essential. Do not pad.
- 1 to {QUICK_MAX_ENTITIES} entities: the persistent nouns only. Each gets 2
  to {QUICK_MAX_ATTRIBUTES} attributes; every entity needs a title-like
  attribute a human can recognise it by.
- 3 to {QUICK_MAX_CAPABILITIES} capabilities: short verb phrases, the things
  an actor can do.
- Every page that shows entity data names that entity and the actions it
  exercises: some of list, read, create, update, delete.
- Types are primitives only: string, int, float, bool, datetime.
{_notes_block(notes)}
Return ONLY this JSON:
{_QUICK_SHAPE}"""

    raw = ask_json(prompt, _SYSTEM, want="object", temperature=0.25,
                   max_tokens=_QUICK_TOKENS, attempts=1)
    if not isinstance(raw, dict):
        raise AIError("quick map was not a JSON object")
    return raw



def default_quick_map(proposal: dict) -> dict:
    """
    The rule-based map for the worst case: the model answered nothing
    usable within the budget. A generic but honest slice - home, the
    first entity as list/detail/form - so quick still returns a site.
    """
    brief = proposal.get("project_brief") or {}
    name = _clean(brief.get("project_name"), 120) or "Quick Site"
    hints = _str_list(brief.get("entity_hints"), 60)
    nouns = [n for n in (
        _ident(hint) or _clean(hint, 60).replace(" ", "") for hint in hints
    ) if n][:QUICK_MAX_ENTITIES] or ["Item"]
    entity = nouns[0]
    return {
        "project_name": name,
        "one_liner": _clean(brief.get("summary") or brief.get("description"), 300),
        "actors": [{"id": "user", "name": "User"}],
        "capabilities": [f"browse {entity.lower()}s", f"add a {entity.lower()}",
                         f"view one {entity.lower()}"],
        "entities": [{
            "name": entity,
            "attributes": [{"name": "title", "type": "string", "description": f"the {entity.lower()}'s title"},
                           {"name": "description", "type": "string", "description": "free-form notes"}],
            "relations": [],
        }],
        "pages": [
            {"template": "home", "name": "Home", "route": "/",
             "purpose": "introduce the product", "entity": "", "actions": []},
            {"template": "list", "name": f"{entity} list",
             "route": f"/{_plural_snake(entity)}", "purpose": f"browse {entity.lower()}s",
             "entity": entity, "actions": ["list"]},
            {"template": "detail", "name": f"{entity} detail",
             "route": f"/{_plural_snake(entity)}/:id", "purpose": f"view one {entity.lower()}",
             "entity": entity, "actions": ["read"]},
            {"template": "form", "name": f"New {entity}",
             "route": f"/{_plural_snake(entity)}/new", "purpose": f"add a {entity.lower()}",
             "entity": entity, "actions": ["create"]},
        ],
    }



# ── rule-based helpers ────────────────────────────────────────────────


def _plural_snake(name: str) -> str:
    """Post -> posts, Category -> categories, Person -> persons."""
    word = _snake(name) or "items"
    if word.endswith("y") and len(word) > 1 and word[-2] not in "aeiou":
        return word[:-1] + "ies"
    if word.endswith(("s", "x", "z", "ch", "sh")):
        return word + "es"
    return word + "s"


def _snake(name: str) -> str:
    """CamelCase to snake_case; returns "" when nothing usable survives."""
    text = _clean(name, 60)
    parts = re.findall(r"[A-Za-z0-9]+", text)
    if not parts:
        return ""
    head = parts[0].lower()
    return "_".join([head] + [part.lower() for part in parts[1:]])


_QUICK_SQL = {
    "string": "TEXT", "str": "TEXT", "text": "TEXT", "uuid": "TEXT",
    "int": "INTEGER", "integer": "INTEGER", "long": "INTEGER",
    "bool": "INTEGER", "boolean": "INTEGER",
    "float": "REAL", "double": "REAL", "decimal": "REAL", "number": "REAL",
    "datetime": "TEXT", "date": "TEXT", "time": "TEXT",
    "json": "TEXT", "bytes": "BLOB",
}

_QUICK_ACTIONS = ("list", "create", "read", "update", "delete")

_ACTION_SIGNATURE = {
    "list": ("GET", "/api/{plural}"),
    "create": ("POST", "/api/{plural}"),
    "read": ("GET", "/api/{plural}/{{id}}"),
    "update": ("PUT", "/api/{plural}/{{id}}"),
    "delete": ("DELETE", "/api/{plural}/{{id}}"),
}

_ACTION_HANDLER = {"list": "list", "create": "create", "read": "read",
                   "update": "update", "delete": "destroy"}

_ACTION_OUTPUT = {
    "list": ("list<{E}>", "every matching {e} record"),
    "create": ("{E}", "the stored {e}"),
    "read": ("{E}", "the matching {e}"),
    "update": ("{E}", "the updated {e}"),
    "delete": ("void", "nothing"),
}


def _contract(owner: str, name: str, description: str, inputs: list[dict],
              output: dict, calls: list[str] | None = None) -> dict:
    """A full method contract in exactly the standard stage-5 shape."""
    return {
        "id": f"{owner}.{name}",
        "name": name,
        "visibility": "public",
        "is_static": False,
        "summary": "",
        "description": description,
        "inputs": inputs,
        "output": output,
        "raises": [],
        "preconditions": [],
        "postconditions": [],
        "side_effects": [],
        "calls": calls or [],
    }


def _param(name: str, type_: str, description: str, required: bool = True) -> dict:
    return {"name": _ident(name) or "value", "type": type_,
            "description": description, "required": required, "default": None}


# ── the deterministic expansion ───────────────────────────────────────


def apply_quick_map(data: dict, quick_map: dict) -> list[str]:
    """
    Expand a quick map into a complete blueprint, rule-based, no calls.

    This is the quick counterpart of the nine standard stage pairs: it
    writes every section the compiler reads, in the same shapes, from the
    compact map the model returned. Anything missing, malformed or out of
    range is filled from the defaults and reported: the returned list of
    strings is quick's degrade ledger.
    """
    reasons: list[str] = []
    brief = (data.get("source") or {})
    project_name = _clean(quick_map.get("project_name")
                          or brief.get("project_name"), 120) or "Quick Project"

    actors = _quick_actors(quick_map, reasons)
    capabilities = _quick_capabilities(quick_map, reasons, actors)
    entities = _quick_entities(quick_map, reasons)
    pages = _quick_pages(quick_map, reasons)

    data["design_context"] = {
        "project_name": project_name,
        "project_type": _clean(brief.get("project_type"), 60),
        "one_liner": _clean(quick_map.get("one_liner"), 300),
        "stack": {"frontend": "server-rendered pages", "backend": "Flask",
                  "database": "SQLite"},
        "actors": actors,
        "capabilities": capabilities,
        "entity_hints": [entry["name"] for entry in entities],
        "page_hints": [entry["name"] for entry in pages],
        "integrations": [],
        "nfr": {},
        "out_of_scope": _str_list(quick_map.get("out_of_scope"), 120),
    }

    data["architecture"] = {
        "style": "layered monolith",
        "layers": [
            {"id": "presentation", "name": "Presentation",
             "responsibility": "screens and HTTP handlers the actor sees",
             "depends_on": ["application"]},
            {"id": "application", "name": "Application",
             "responsibility": "rules that decide what the product does",
             "depends_on": ["data"]},
            {"id": "data", "name": "Data",
             "responsibility": "records that outlive a request",
             "depends_on": []},
        ],
        "modules": [{
            "id": "m_core", "name": "Core",
            "responsibility": _clean(quick_map.get("one_liner"), 300)
            or "the whole quick slice of the product",
            "layer_span": ["presentation", "application", "data"],
            "depends_on": [],
        }],
    }

    classes, endpoints, tables = [], [], []
    actor_id = actors[0]["id"] if actors else "user"
    relations: dict[str, list[dict]] = {}
    for entry in entities:
        name = entry["name"]
        relations[name] = entry.pop("_relations")
        classes.append({
            "id": name, "name": name, "module": "m_core", "layer": "data",
            "stereotype": "entity", "purpose": _clean(entry.get("purpose"), 300)
            or f"the {name.lower()} record the product is about",
            "extends": None, "implements": [],
            "attributes": entry["attributes"], "relationships": [],
            "methods": [],
        })
        repo = f"{name}Repository"
        classes.append(_quick_repository(name, repo))
        controller = f"{name}Controller"
        classes.append(_quick_controller(name, repo, controller))

    for entry in classes:
        if entry["stereotype"] != "entity":
            continue
        targets = [rel for rel in relations.get(entry["id"], [])
                   if rel.get("target") in {c["id"] for c in classes}]
        entry["relationships"] = targets

    entity_names = {entry["name"] for entry in entities}
    for entry in classes:
        if entry["stereotype"] == "entity":
            tables.append(_quick_table(entry, relations.get(entry["id"], []),
                                       entity_names))

    plural_by_entity = {entry["name"]: _plural_snake(entry["name"])
                        for entry in entities}
    for entry in entities:
        endpoints += _quick_endpoints(entry, plural_by_entity[entry["name"]])

    data["enums"] = []
    data["classes"] = classes
    data["data_model"] = {"tables": tables}
    data["api"] = {"endpoints": endpoints}

    # The home page is the one page a quick site cannot do without. A page
    # that merely FELL BACK to the home template (an unknown template id)
    # keeps its own route and does not occupy the "/" slot - so the fill
    # looks for a page that is both the home template and actually at "/".
    if not any(page["template"] == "home" and page["route"] == "/"
               for page in pages):
        template = PAGE_TEMPLATES[0]
        fill_id = "scr_home"
        if any(page["id"] == fill_id for page in pages):
            fill_id = "scr_home_2"
        pages.insert(0, {
            "id": fill_id, "name": template["name"], "route": template["route"],
            "actor": actor_id, "purpose": template["purpose"],
            "components": list(template["components"]), "calls": [],
            "template": "home", "filled": True,
        })
        reasons.append("page home filled from the default template")

    signatures = {(endpoint["method"], endpoint["path"]): endpoint
                  for endpoint in endpoints}
    screens = []
    for index, page in enumerate(pages[:QUICK_MAX_PAGES], 1):
        calls = []
        for action in page.get("actions") or []:
            signature = _action_signature_for(action, page.get("entity"),
                                              plural_by_entity)
            if signature and signature in signatures:
                calls.append(f"{signature[0]} {signature[1]}")
        screens.append({
            "id": _clean(page.get("id") or f"scr{index}", 60),
            "name": _clean(page.get("name"), 80) or f"Screen {index}",
            "route": _clean(page.get("route"), 120) or "/",
            "actor": _clean(page.get("actor"), 40) or actor_id,
            "purpose": _clean(page.get("purpose"), 300),
            "components": _str_list(page.get("components"), 60),
            "calls": calls,
        })
    data["ui"] = {"screens": screens}

    first_controller = next(
        (f'{c["id"]}.list' for c in classes if c["stereotype"] == "controller"),
        None)
    data["use_cases"] = [{
        "id": f"uc{index}",
        "capability": capability["id"],
        "name": _clean(capability["statement"], 120),
        "actor": capability["actor"],
        "trigger": _clean(capability["statement"], 250),
        "preconditions": [],
        "main_flow": [{
            "step": 1,
            "by": "actor",
            "action": _clean(capability["statement"], 400),
            "calls": [first_controller] if first_controller else [],
        }],
        "alternate_flows": [],
        "postconditions": [],
    } for index, capability in enumerate(capabilities, 1)]

    return reasons


def _action_signature_for(action: str, entity: str | None,
                          plural_by_entity: dict) -> tuple[str, str] | None:
    """The (METHOD, path) one page action rides on, when it resolves."""
    op = _clean(action, 20).lower()
    if op not in _ACTION_SIGNATURE or not entity:
        return None
    plural = plural_by_entity.get(entity)
    if not plural:
        return None
    method, path = _ACTION_SIGNATURE[op]
    return method, path.format(plural=plural)


def _quick_actors(quick_map: dict, reasons: list[str]) -> list[dict]:
    actors = []
    for index, actor in enumerate(_as_list(quick_map.get("actors"))[:3], 1):
        if not isinstance(actor, dict):
            continue
        actor_id = _clean(actor.get("id") or f"actor{index}", 40).lower()
        if not actor_id:
            continue
        actors.append({"id": actor_id, "name": _clean(actor.get("name"), 60)
                       or actor_id, "description": _clean(actor.get("description"), 200)})
    if not actors:
        actors.append({"id": "user", "name": "User",
                       "description": "the person using the product"})
        reasons.append("actors filled from the default profile")
    return actors


def _quick_capabilities(quick_map: dict, reasons: list[str],
                        actors: list[dict] | None = None) -> list[dict]:
    # PB-08: bind to an actor the map actually produced -- the hardcoded
    # "user" built use cases against an actor nobody defined when the map
    # named a different primary (the audit's "writer" repro).
    actor = (actors[0]["id"] if actors else "") or "user"
    capabilities = []
    for index, statement in enumerate(
            _as_list(quick_map.get("capabilities"))[:QUICK_MAX_CAPABILITIES], 1):
        text = _clean(statement, 200)
        if not text:
            continue
        capabilities.append({"id": f"cap{index}", "actor": actor,
                             "statement": text, "source_ids": []})
    if not capabilities:
        capabilities.append({"id": "cap1", "actor": actor,
                             "statement": "use the product",
                             "source_ids": []})
        reasons.append("capabilities filled from the default profile")
    return capabilities


def _quick_entities(quick_map: dict, reasons: list[str]) -> list[dict]:
    entities = []
    known = set()
    for raw in _as_list(quick_map.get("entities"))[:QUICK_MAX_ENTITIES]:
        if not isinstance(raw, dict):
            continue
        name = _ident(raw.get("name"))
        if not name or name in known:
            continue
        known.add(name)

        attributes, seen = [], set()
        for raw_attribute in _as_list(raw.get("attributes"))[:QUICK_MAX_ATTRIBUTES]:
            if not isinstance(raw_attribute, dict):
                continue
            attribute_name = _ident(raw_attribute.get("name"))
            if not attribute_name or attribute_name in seen:
                continue
            seen.add(attribute_name)
            type_ = _clean(raw_attribute.get("type"), 40).lower()
            if type_ not in _QUICK_SQL:
                if type_:
                    reasons.append(
                        f"attribute {name}.{attribute_name} had type "
                        f'"{type_}" - recorded as string')
                type_ = "string"
            attributes.append({
                "name": attribute_name, "type": type_,
                "visibility": "private",
                "description": _clean(raw_attribute.get("description"), 250),
                "nullable": False, "default": None, "constraints": [],
            })

        for anchor, type_ in (("id", "string"), ("createdAt", "datetime"),
                              ("updatedAt", "datetime")):
            if anchor not in seen:
                attributes.insert(0 if anchor == "id" else len(attributes), {
                    "name": anchor, "type": type_, "visibility": "private",
                    "description": {"id": f"primary key of the {name.lower()}",
                                    "createdAt": "when the record was created",
                                    "updatedAt": "when the record was last edited"}[anchor],
                    "nullable": False, "default": None, "constraints": [],
                })

        relations = [
            {"kind": _clean(rel.get("kind"), 20).lower() or "composition",
             "target": _ident(rel.get("target")),
             "multiplicity": "1..n",
             "description": f"the {name.lower()} belongs to this record"}
            for rel in _as_list(raw.get("relations"))
            if isinstance(rel, dict) and _ident(rel.get("target"))
        ]

        entities.append({
            "name": name,
            "attributes": attributes,
            "purpose": _clean(raw.get("description") or raw.get("purpose"), 300),
            # consumed by apply_quick_map, not part of the class shape
            "_relations": relations,
        })

    if not entities:
        # The model said nothing usable about data. The default profile
        # entity keeps the pipeline whole - a site without records is a
        # brochure, and quick owes the owner a usable product.
        entity = "Item"
        entities.append({
            "name": entity,
            "attributes": [
                {"name": "id", "type": "string", "visibility": "private",
                 "description": f"primary key of the {entity.lower()}",
                 "nullable": False, "default": None, "constraints": []},
                {"name": "title", "type": "string", "visibility": "private",
                 "description": f"the {entity.lower()}'s title",
                 "nullable": False, "default": None, "constraints": []},
                {"name": "description", "type": "string", "visibility": "private",
                 "description": "free-form notes",
                 "nullable": False, "default": None, "constraints": []},
                {"name": "createdAt", "type": "datetime", "visibility": "private",
                 "description": "when the record was created",
                 "nullable": False, "default": None, "constraints": []},
                {"name": "updatedAt", "type": "datetime", "visibility": "private",
                 "description": "when the record was last edited",
                 "nullable": False, "default": None, "constraints": []},
            ],
            "purpose": "the default record the quick slice manages",
            "_relations": [],
        })
        reasons.append("entities filled from the default profile")
    return entities


def _quick_repository(entity: str, repo: str) -> dict:
    lower = entity.lower()
    return {
        "id": repo, "name": repo, "module": "m_core", "layer": "data",
        "stereotype": "repository",
        "purpose": f"reads and writes {entity} records",
        "extends": None, "implements": [],
        "attributes": [], "relationships": [],
        "methods": [
            _contract(
                repo, "findById", f"Loads one {lower} record by its primary key.",
                [_param("id", "string", f"primary key of the {lower}")],
                {"type": entity, "description": f"the matching {lower} record"}),
            _contract(
                repo, "save", f"Stores one {lower} record, creating or updating it.",
                [_param("item", entity, f"the {lower} record to store")],
                {"type": entity, "description": f"the stored {lower} record"}),
            _contract(
                repo, "list", f"Returns {lower} records, newest first.",
                [_param("query", "string", "filter text to narrow the list",
                        required=False)],
                {"type": f"list<{entity}>",
                 "description": f"every matching {lower} record"}),
            _contract(
                repo, "delete", f"Removes one {lower} record permanently.",
                [_param("id", "string", f"primary key of the {lower}")],
                {"type": "void", "description": "nothing is returned"}),
        ],
    }


def _quick_controller(entity: str, repo: str, controller: str) -> dict:
    lower = entity.lower()
    endpoints = {
        "list": _contract(
            controller, "list", f"Serves the {lower} collection over HTTP.",
            [_param("query", "string", "filter text to narrow the list",
                    required=False)],
            {"type": f"list<{entity}>", "description": f"every matching {lower}"},
            [f"{repo}.list"]),
        "create": _contract(
            controller, "create", f"Stores a new {lower} sent by a client.",
            [_param("item", entity, f"the {lower} record to create")],
            {"type": entity, "description": f"the stored {lower}"},
            [f"{repo}.save"]),
        "read": _contract(
            controller, "read", f"Serves one {lower} identified by its primary key.",
            [_param("id", "string", f"primary key of the {lower}")],
            {"type": entity, "description": f"the matching {lower}"},
            [f"{repo}.findById"]),
        "update": _contract(
            controller, "update", f"Edits an existing {lower} with the fields sent.",
            [_param("id", "string", f"primary key of the {lower}"),
             _param("item", entity, f"the edited {lower} record")],
            {"type": entity, "description": f"the updated {lower}"},
            [f"{repo}.findById", f"{repo}.save"]),
        "destroy": _contract(
            controller, "destroy", f"Deletes one {lower} on request.",
            [_param("id", "string", f"primary key of the {lower}")],
            {"type": "void", "description": "nothing is returned"},
            [f"{repo}.delete"]),
    }
    return {
        "id": controller, "name": controller, "module": "m_core",
        "layer": "presentation", "stereotype": "controller",
        "purpose": f"HTTP handlers for the {lower} screens",
        "extends": None, "implements": [], "attributes": [],
        "relationships": [], "methods": list(endpoints.values()),
    }


def _quick_table(entity: dict, relations: list[dict],
                 entity_names: set[str]) -> dict:
    name = entity["id"]
    table = _plural_snake(name)
    columns = []
    for attribute in entity["attributes"]:
        attribute_name = _snake(attribute["name"]) or attribute["name"]
        columns.append({
            "name": attribute_name,
            "sql_type": _QUICK_SQL.get(attribute["type"], "TEXT"),
            "nullable": attribute_name not in ("id", "created_at", "updated_at"),
            "primary_key": attribute_name == "id",
            "unique": attribute_name == "id",
            "default": None,
            "description": attribute.get("description") or "",
        })
    # A foreign key only points at a table that exists: entity names get a
    # table in this same loop, repositories and controllers never do.
    foreign_keys = []
    for relation in relations:
        target = relation.get("target")
        if not target or target not in entity_names:
            continue
        foreign_keys.append({
            "column": f"{_snake(target)}_id",
            "references": f"{_plural_snake(target)}.id",
            "on_delete": "CASCADE",
        })
    return {
        "name": table, "maps_to_class": name,
        "description": entity.get("purpose") or f"the {name.lower()} records",
        "columns": columns, "foreign_keys": foreign_keys, "indexes": [],
        "validations": [],
    }


def _quick_endpoints(entity: dict, plural: str) -> list[dict]:
    name = entity["name"]
    lower = name.lower()
    controller = f"{name}Controller"
    specs = [
        ("list", "GET", f"/api/{plural}", 200, "the list is served"),
        ("create", "POST", f"/api/{plural}", 201, "the record is created"),
        ("read", "GET", f"/api/{plural}/{{id}}", 200, "the record is served"),
        ("update", "PUT", f"/api/{plural}/{{id}}", 200, "the record is updated"),
        ("delete", "DELETE", f"/api/{plural}/{{id}}", 200, "the record is gone"),
    ]
    endpoints = []
    for index, (action, verb, path, ok, when) in enumerate(specs, 1):
        output_type, output_text = _ACTION_OUTPUT[action]
        request = []
        if action in ("create", "update"):
            request.append({"name": "item", "type": name, "required": True,
                            "description": f"the {lower} record to store"})
        codes = [{"code": ok, "when": when}]
        if action in ("read", "update", "delete"):
            codes.append({"code": 404, "when": f"no {lower} has that id"})
        endpoints.append({
            "id": f"ep_{plural}_{action}",
            "module": "m_core",
            "method": verb,
            "path": path,
            "purpose": entity.get("purpose")
            or f"the {action} operation of the {lower} collection",
            "auth": "public",
            "handler": f"{controller}.{_ACTION_HANDLER[action]}",
            "request": {"fields": request},
            "response": {
                "type": output_type.format(E=name),
                "description": output_text.format(e=lower),
            },
            "status_codes": codes,
        })
    return endpoints


def _quick_pages(quick_map: dict, reasons: list[str]) -> list[dict]:
    pages = []
    routes = set()
    dropped = 0
    for raw in _as_list(quick_map.get("pages")):
        if not isinstance(raw, dict):
            continue
        if len(pages) >= QUICK_MAX_PAGES:
            dropped += 1
            continue
        template_id = _clean(raw.get("template"), 40).lower()
        template = next((t for t in PAGE_TEMPLATES if t["id"] == template_id),
                        PAGE_TEMPLATES[0])
        if template_id not in _TEMPLATE_IDS:
            reasons.append(f'page "{_clean(raw.get("name"), 40)}" named '
                           f'template "{template_id}" - rendered as '
                           f'"{template["id"]}"')
        route = _clean(raw.get("route"), 120) or template["route"]
        while route in routes:
            route = f"{route}-2"
        routes.add(route)
        entity = _ident(raw.get("entity")) or None
        actions = [a for a in (_clean(action, 20).lower()
                               for action in _as_list(raw.get("actions")))
                   if a in _QUICK_ACTIONS]
        pages.append({
            "id": f"scr_{template['id']}" + (f"_{len(pages) + 1}" if any(
                p["id"] == f"scr_{template['id']}" for p in pages) else ""),
            "name": _clean(raw.get("name"), 80) or template["name"],
            "route": route,
            "actor": _clean(raw.get("actor"), 40),
            "purpose": _clean(raw.get("purpose"), 300) or template["purpose"],
            "components": list(template["components"]),
            "template": template["id"],
            "entity": entity,
            "actions": actions,
        })
    if dropped:
        reasons.append(f"{dropped} page(s) dropped - the quick cap is "
                       f"{QUICK_MAX_PAGES} pages")
    return pages
