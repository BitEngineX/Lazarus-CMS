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
