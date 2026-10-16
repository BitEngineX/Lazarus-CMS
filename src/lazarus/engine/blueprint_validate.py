"""
Deterministic validation and the repair loop.

Seven `_check_*` passes resolve every type, reference, handler and foreign key
against the blueprint itself -- no API, no clock, fully CI-testable.
`repair` rebuilds only the units validation flagged, riding the same
checkpointed unit driver, and fails closed.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable

from .lib import AIError, PLACEHOLDERS, contains
from .blueprint_store import (Budget, _method_batches, _table_batches,
                              _usecase_batches, all_method_ids, class_by_id,
                              classes_of, entity_classes, forget,
                              unit_for_method, unit_for_table,
                              unit_for_usecase)
from .blueprint_units import _run_units
from .blueprint_stages import (_apply_api, _apply_class_detail,
                               _apply_methods, _apply_tables,
                               _apply_use_cases, build_api,
                               build_class_detail, build_methods,
                               build_tables, build_ui, build_use_cases)




# ══════════════════════════════════════════════════════════════════════
#  Stage 9 - local validation (deterministic, no API cost)
# ══════════════════════════════════════════════════════════════════════

_PRIMITIVES = {
    "string", "str", "text", "int", "integer", "long", "float", "double",
    "decimal", "number", "bool", "boolean", "datetime", "date", "time",
    "timestamp", "uuid", "json", "bytes", "binary", "void", "null", "none",
    "any", "object",
}

_CONTAINERS = {"list", "array", "set", "map", "dict", "tuple", "optional", "nullable"}

_TYPE_TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")



def _type_names(expression) -> list[str]:
    """Base type names inside a type expression such as list<map<string, User>>."""
    if not expression:
        return []
    return [
        token
        for token in _TYPE_TOKEN.findall(str(expression))
        if token.lower() not in _CONTAINERS
    ]



def _known_types(data: dict) -> set[str]:
    names = {c["id"] for c in classes_of(data)}
    names |= {e["id"] for e in data.get("enums") or []}
    names |= _PRIMITIVES
    return names



def _issue(issues: list, unit: str, kind: str, detail: str, severity: str = "error") -> None:
    """
    Record one consistency problem.

    Errors are references that do not resolve - the model is not buildable
    until they are fixed, and stage 10 rewrites the unit that owns them.
    Warnings are judgement calls a human should look at; auto-repairing them
    would burn calls without being able to decide anything.
    """
    issues.append({"unit": unit, "kind": kind, "detail": detail[:300], "severity": severity})



def _check_types(data: dict, issues: list) -> None:
    known = _known_types(data)
    lowered = {n.lower() for n in known}

    def unknown(expression) -> list[str]:
        return [n for n in _type_names(expression) if n.lower() not in lowered]

    for entry in classes_of(data):
        unit = f'class:{entry["id"]}'
        for attribute in entry.get("attributes") or []:
            for name in unknown(attribute.get("type")):
                _issue(issues, unit, "unknown_type",
                       f'attribute {entry["id"]}.{attribute["name"]} has unknown type "{name}"')
        for method in entry.get("methods") or []:
            if method.get("inputs") is None:
                continue
            method_unit = unit_for_method(data, entry["id"], method["name"])
            for parameter in method.get("inputs") or []:
                for name in unknown(parameter.get("type")):
                    _issue(issues, method_unit, "unknown_type",
                           f'input {entry["id"]}.{method["name"]}({parameter["name"]}) '
                           f'has unknown type "{name}"')
            for name in unknown((method.get("output") or {}).get("type")):
                _issue(issues, method_unit, "unknown_type",
                       f'return type of {entry["id"]}.{method["name"]} is unknown: "{name}"')



def _check_references(data: dict, issues: list) -> None:
    class_ids = {c["id"] for c in classes_of(data)}
    method_ids = all_method_ids(data)

    for entry in classes_of(data):
        unit = f'class:{entry["id"]}'
        if entry.get("extends") and entry["extends"] not in class_ids:
            _issue(issues, unit, "unknown_class",
                   f'{entry["id"]} extends "{entry["extends"]}", which does not exist')
        for relationship in entry.get("relationships") or []:
            if relationship.get("target") not in class_ids:
                _issue(issues, unit, "unknown_class",
                       f'{entry["id"]} has a {relationship.get("kind")} to '
                       f'"{relationship.get("target")}", which does not exist')

        for method in entry.get("methods") or []:
            if method.get("inputs") is None:
                continue
            method_unit = unit_for_method(data, entry["id"], method["name"])
            for target in method.get("calls") or []:
                if target not in method_ids:
                    _issue(issues, method_unit, "unknown_call",
                           f'{entry["id"]}.{method["name"]} calls "{target}", '
                           f"which is not a method in this design")



def _check_architecture(data: dict, issues: list) -> None:
    """
    The graph the architecture itself declares must resolve (PB-06).

    The audit's repro: `ui -> ghost` and `m -> ghostmod` validated with
    zero issues, because classes were checked against layer/module ids but
    the layers and modules -- their duplicates, their `depends_on`, the
    cycles those imply -- were never walked. A design whose dependency
    graph does not resolve looks buildable and is not.
    """
    architecture = data.get("architecture") or {}
    layers = [l for l in architecture.get("layers") or [] if isinstance(l, dict)]
    modules = [m for m in architecture.get("modules") or [] if isinstance(m, dict)]

    layer_ids: dict[str, int] = {}
    for index, layer in enumerate(layers):
        lid = layer.get("id")
        if not lid:
            continue
        if lid in layer_ids:
            _issue(issues, f"architecture:layer:{lid}", "duplicate",
                   f'layer "{lid}" is defined twice')
        layer_ids[lid] = index

    module_ids: dict[str, int] = {}
    for module in modules:
        mid = module.get("id")
        if not mid:
            continue
        if mid in module_ids:
            _issue(issues, f"architecture:module:{mid}", "duplicate",
                   f'module "{mid}" is defined twice')
        module_ids[mid] = module_ids.get(mid, 0) + 1

    # ── dependency edges: resolve, refuse self-loops, record the graph ──
    for label, items, known in (("layer", layers, layer_ids),
                                ("module", modules, module_ids)):
        graph: dict[str, list[str]] = {}
        for item in items:
            iid = item.get("id")
            if not iid or iid not in known:
                continue
            deps: list[str] = []
            for dep in item.get("depends_on") or []:
                if not isinstance(dep, str):
                    continue
                if dep == iid:
                    _issue(issues, f"architecture:{label}:{iid}",
                           "self_dependency",
                           f'{label} "{iid}" depends on itself')
                    continue
                if dep not in known:
                    _issue(issues, f"architecture:{label}:{iid}",
                           "unknown_dependency",
                           f'{label} "{iid}" depends on "{dep}", which is '
                           "not defined in this architecture")
                    continue
                deps.append(dep)
            graph[iid] = deps

        # ── cycles: a cycle would deadlock any build order. Kahn's peel:
        # whatever survives zero-in-degree removal sits on a cycle. ──
        indeg = {node: 0 for node in graph}
        for deps in graph.values():
            for dep in deps:
                if dep in indeg:
                    indeg[dep] += 1
        ready = [node for node, degree in indeg.items() if degree == 0]
        peeled = 0
        while ready:
            node = ready.pop()
            peeled += 1
            for dep in graph[node]:
                if dep in indeg:
                    indeg[dep] -= 1
                    if indeg[dep] == 0:
                        ready.append(dep)
        if peeled < len(graph):
            cyclic = sorted(node for node, degree in indeg.items() if degree > 0)
            _issue(issues, f"architecture:{label}", "cycle",
                   "dependency cycle among: " + ", ".join(cyclic))

    # ── direction: the prompt says a lower layer never depends on a higher
    # one. The canonical reference runs infrastructure -> domain on purpose
    # (dependency inversion), so this is surfaced as a WARNING, never fatal.
    for layer in layers:
        lid = layer.get("id")
        if lid not in layer_ids:
            continue
        for dep in layer.get("depends_on") or []:
            if isinstance(dep, str) and dep in layer_ids \
                    and layer_ids[dep] <= layer_ids[lid]:
                _issue(issues, f"architecture:layer:{lid}", "layer_direction",
                       f'layer "{lid}" (lower) depends on "{dep}" (higher '
                       "or the same level) -- the design brief asks the "
                       "direction to go the other way", severity="warning")


def _check_structure(data: dict, issues: list) -> None:
    architecture = data.get("architecture") or {}
    layer_ids = {layer["id"] for layer in architecture.get("layers") or []}
    module_ids = {module["id"] for module in architecture.get("modules") or []}

    seen_classes = set()
    for entry in classes_of(data):
        unit = f'class:{entry["id"]}'
        if entry["id"] in seen_classes:
            _issue(issues, unit, "duplicate", f'class {entry["id"]} is defined twice')
        seen_classes.add(entry["id"])

        if entry.get("layer") not in layer_ids:
            _issue(issues, unit, "unknown_layer",
                   f'{entry["id"]} sits in layer "{entry.get("layer")}", which is not defined')
        if entry.get("module") not in module_ids:
            _issue(issues, unit, "unknown_module",
                   f'{entry["id"]} belongs to module "{entry.get("module")}", '
                   f"which is not defined")

        seen_methods = set()
        for method in entry.get("methods") or []:
            name = method.get("name")
            if name in seen_methods:
                _issue(issues, unit_for_method(data, entry["id"], name), "duplicate",
                       f'{entry["id"]}.{name} is defined twice')
            seen_methods.add(name)



def _check_contracts(data: dict, issues: list) -> None:
    for entry in classes_of(data):
        for method in entry.get("methods") or []:
            name = method.get("name")
            unit = unit_for_method(data, entry["id"], name)

            if method.get("inputs") is None:
                _issue(issues, unit, "missing_contract",
                       f'{entry["id"]}.{name} has no contract - stage 5 never ran for it')
                continue

            description = str(method.get("description") or "")
            if len(description.strip()) < 20:
                _issue(issues, unit, "empty_description",
                       f'{entry["id"]}.{name} has no real description')
            hit = contains(description, PLACEHOLDERS)
            if hit:
                _issue(issues, unit, "placeholder",
                       f'{entry["id"]}.{name} description says "{hit}" instead of deciding')

            output = method.get("output") or {}
            if str(output.get("type", "void")).lower() != "void" and not str(
                output.get("description") or ""
            ).strip():
                _issue(issues, unit, "incomplete_contract",
                       f'{entry["id"]}.{name} returns {output.get("type")} '
                       f"but never says what it is")

            for parameter in method.get("inputs") or []:
                if not str(parameter.get("description") or "").strip():
                    _issue(issues, unit, "incomplete_contract",
                           f'input {entry["id"]}.{name}({parameter.get("name")}) '
                           f"has no description")



def _check_data_model(data: dict, issues: list) -> None:
    tables = (data.get("data_model") or {}).get("tables") or []
    by_class = {table.get("maps_to_class") for table in tables}
    columns_by_table = {
        table.get("name"): {column.get("name") for column in table.get("columns") or []}
        for table in tables
    }

    for entry in entity_classes(data):
        if entry["id"] not in by_class:
            # Filed against the batch that should have produced it, not against
            # the class - rebuilding the class would never create a table.
            unit = "tables:0"
            for index, batch in enumerate(_table_batches(data)):
                if any(item["id"] == entry["id"] for item in batch):
                    unit = f"tables:{index}"
                    break
            _issue(issues, unit, "missing_table",
                   f'entity {entry["id"]} has no table in the data model')

    for table in tables:
        unit = unit_for_table(data, table.get("name", ""))
        if not any(column.get("primary_key") for column in table.get("columns") or []):
            _issue(issues, unit, "no_primary_key",
                   f'table {table.get("name")} has no primary key')

        for foreign_key in table.get("foreign_keys") or []:
            reference = str(foreign_key.get("references") or "")
            target_table, _, target_column = reference.partition(".")
            if target_table not in columns_by_table:
                _issue(issues, unit, "bad_foreign_key",
                       f'{table.get("name")}.{foreign_key.get("column")} references '
                       f'"{reference}", but table {target_table} does not exist')
            elif target_column not in columns_by_table[target_table]:
                _issue(issues, unit, "bad_foreign_key",
                       f'{table.get("name")}.{foreign_key.get("column")} references '
                       f'"{reference}", but that column does not exist')



def _route_shape(path) -> str:
    """
    A route with every parameter segment collapsed to one shape.

    `<slug>`, `{id}` and `:id` all mean "some parameter here" -- the UI
    stage writes them one way, the API stage another, and both are the
    same route to the router that will serve them.
    """
    return re.sub(r"<[^<>]*>|\{[^{}]*\}|:[A-Za-z_]\w*", "<*>", str(path or ""))


def _parse_call(call) -> tuple[str, str] | None:
    """`"METHOD /path"` out of a screen call, or None when unparseable."""
    parts = str(call).strip().split(None, 1)
    if len(parts) != 2 or not parts[0] or not parts[1].startswith("/"):
        return None
    return parts[0].upper(), parts[1]


def _check_api_and_flows(data: dict, issues: list) -> None:
    method_ids = all_method_ids(data)

    seen_endpoints = set()
    for endpoint in (data.get("api") or {}).get("endpoints") or []:
        unit = f'api:{endpoint.get("module")}'
        signature = (endpoint.get("method"), endpoint.get("path"))
        if signature in seen_endpoints:
            _issue(issues, unit, "duplicate",
                   f'{endpoint.get("method")} {endpoint.get("path")} is defined twice')
        seen_endpoints.add(signature)

        handler = endpoint.get("handler")
        if handler not in method_ids:
            _issue(issues, unit, "unknown_handler",
                   f'{endpoint.get("method")} {endpoint.get("path")} is handled by '
                   f'"{handler}", which is not a method in this design')

    for use_case in data.get("use_cases") or []:
        unit = unit_for_usecase(data, use_case.get("id", ""))
        for step in use_case.get("main_flow") or []:
            for target in step.get("calls") or []:
                if target not in method_ids:
                    _issue(issues, unit, "unknown_call",
                           f'use case {use_case.get("id")} step {step.get("step")} '
                           f'calls "{target}", which does not exist')

    # PB-08: an `actor` reference must resolve to an actor the design
    # actually defines. The audit's repro: the quick expansion bound every
    # use case to the literal "user" while the map's only actor was
    # "writer" -- and no gate noticed. An empty actor is a completeness
    # gap, not a dangling reference, so it is not this check's business.
    actor_ids = {a.get("id") for a in (data.get("design_context") or {})
                 .get("actors") or [] if isinstance(a, dict)}

    def _check_actor(unit: str, value) -> None:
        if value and value not in actor_ids:
            _issue(issues, unit, "unknown_actor",
                   f'{unit} names actor "{value}", which is not defined '
                   "in design_context.actors")

    for screen in ((data.get("ui") or {}).get("screens") or []):
        if isinstance(screen, dict):
            _check_actor(f'screen:{screen.get("id")}', screen.get("actor"))
    for use_case in data.get("use_cases") or []:
        _check_actor(f'usecase:{use_case.get("id")}',
                     use_case.get("actor"))

    # PB-07: a screen's calls must resolve to endpoints that exist. The
    # audit's repro: "POST /api/ghost" validated with zero issues -- the
    # "METHOD /path" strings the UI stage produces were never parsed.
    served: dict[tuple[str, str], bool] = {}
    for endpoint in (data.get("api") or {}).get("endpoints") or []:
        method = str(endpoint.get("method") or "").upper()
        served[(method, _route_shape(endpoint.get("path")))] = True

    for screen in ((data.get("ui") or {}).get("screens") or []):
        if not isinstance(screen, dict):
            continue
        unit = f'screen:{screen.get("id")}'
        for call in screen.get("calls") or []:
            parsed = _parse_call(call)
            if parsed is None:
                _issue(issues, unit, "malformed_call",
                       f'screen {screen.get("id")} calls {str(call)!r}, which '
                       'is not written "METHOD /path"')
                continue
            method, route = parsed
            if (method, _route_shape(route)) not in served:
                _issue(issues, unit, "unknown_endpoint",
                       f'screen {screen.get("id")} calls {method} {route}, '
                       "which is not an endpoint in this design")



def _check_scope(data: dict, issues: list) -> None:
    """A design must not quietly build what the client explicitly excluded."""
    excluded = (data.get("design_context") or {}).get("out_of_scope") or []
    keywords = set()
    for phrase in excluded:
        for word in re.findall(r"[A-Za-z][A-Za-z0-9]{4,}", str(phrase)):
            if word.lower() not in {"functionality", "features", "feature", "system",
                                    "support", "custom", "development", "service",
                                    "services", "beyond", "party", "third", "ongoing"}:
                keywords.add(word.lower())

    for entry in classes_of(data):
        haystack = f'{entry["id"]} {entry.get("purpose", "")}'.lower()
        for keyword in keywords:
            if re.search(rf"\b{re.escape(keyword)}", haystack):
                # A warning, not an error: keyword overlap is a hint, and only a
                # human can tell "no online payments" from a Payment audit log.
                _issue(issues, f'class:{entry["id"]}', "out_of_scope",
                       f'{entry["id"]} looks like "{keyword}", which the proposal '
                       f"placed out of scope", "warning")
                break



def errors_of(validation: dict) -> list[dict]:
    return [i for i in validation.get("issues") or [] if i.get("severity") != "warning"]



def validate(data: dict) -> dict:
    """
    Whole-model consistency check. Local, deterministic, free.

    Every check answers one question: does this reference point at something
    that actually exists? A design model whose types and calls do not resolve
    is worse than no model at all, because it looks buildable.
    """
    issues: list[dict] = []
    _check_structure(data, issues)
    _check_architecture(data, issues)
    _check_types(data, issues)
    _check_references(data, issues)
    _check_contracts(data, issues)
    _check_data_model(data, issues)
    _check_api_and_flows(data, issues)
    _check_scope(data, issues)

    errors = [i for i in issues if i["severity"] != "warning"]
    result = {
        "status": "ok" if not errors else "failed",
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "issue_count": len(issues),
        "error_count": len(errors),
        "warning_count": len(issues) - len(errors),
        "issues": issues,
    }
    data["validation"] = result
    return result



# ══════════════════════════════════════════════════════════════════════
#  The light quick gate (FB)
# ══════════════════════════════════════════════════════════════════════

# The subset quick acts on: duplicates (a page or endpoint defined twice is a
# design that lies about itself), reference resolution (a call to a method
# that does not exist cannot be built), endpoint handlers (an API whose
# handler is missing is the fastest way to a 500). The judgement-call checks
# -- contract prose, data-model completeness, scope -- stay standard-only:
# quick synthesizes those shapes rule-based instead of debating them.
QUICK_GATE_CHECKS = ("duplicates", "references", "endpoint_handlers")


def validate_quick(data: dict) -> dict:
    """
    The light gate a quick run is decided on. Same shape as `validate`,
    one third of the checks, marked `"mode": "quick"`.

    The full `validate` still runs afterwards for the recorded validation
    block -- it is local and free, and the compiler reads it. What makes
    this a *light* gate is what quick ACTS on: degrade and fill are driven
    by these three checks only, never by the standard-only rules.
    """
    issues: list[dict] = []
    _check_structure(data, issues)
    _check_architecture(data, issues)
    _check_references(data, issues)
    _check_api_and_flows(data, issues)

    errors = [i for i in issues if i["severity"] != "warning"]
    return {
        "status": "ok" if not errors else "failed",
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "mode": "quick",
        "checks": list(QUICK_GATE_CHECKS),
        "issue_count": len(issues),
        "error_count": len(errors),
        "warning_count": len(issues) - len(errors),
        "issues": issues,
    }



# ══════════════════════════════════════════════════════════════════════
#  Stage 10 - targeted repair
# ══════════════════════════════════════════════════════════════════════


def _rebuild(data: dict, unit: str, notes: str):
    """Re-run the one builder that owns `unit`, with the failure reasons attached."""
    kind, _, rest = unit.partition(":")

    if kind == "class":
        return build_class_detail(data, rest, notes)

    if kind == "methods":
        class_id, _, index = rest.rpartition(":")
        entry = class_by_id(data, class_id)
        if entry is None:
            raise AIError(f"unknown class {class_id}")
        batches = _method_batches(entry)
        return build_methods(data, class_id, batches[int(index)], notes)

    if kind == "tables":
        return build_tables(data, _table_batches(data)[int(rest)], notes)

    if kind == "api":
        # A bare next() that exhausts its iterator raises StopIteration, which
        # sails past every `except AIError` net on the way up. Say what broke.
        module = next((m for m in data["architecture"]["modules"]
                       if m["id"] == rest), None)
        if module is None:
            raise AIError(f"unknown module {rest}")
        return build_api(data, module, notes)

    if kind == "usecases":
        return build_use_cases(data, _usecase_batches(data)[int(rest)], notes)

    if kind == "ui":
        return build_ui(data, notes)

    raise AIError(f"no repair path for unit {unit}")



def _apply_rebuild(data: dict, unit: str, result) -> None:
    kind, _, rest = unit.partition(":")

    if kind == "class":
        _apply_class_detail(data, rest, result)
    elif kind == "methods":
        class_id, _, _index = rest.rpartition(":")
        _apply_methods(data, class_id, result)
    elif kind == "tables":
        _apply_tables(data, _table_batches(data)[int(rest)], result)
    elif kind == "api":
        module = next((m for m in data["architecture"]["modules"]
                       if m["id"] == rest), None)
        if module is None:
            # Lands in _run_units' unusable-reply net, not StopIteration.
            raise KeyError(f"unknown module {rest}")
        _apply_api(data, module, result)
    elif kind == "usecases":
        _apply_use_cases(data, _usecase_batches(data)[int(rest)], result)
    elif kind == "ui":
        data["ui"] = result



def repair(data: dict, budget: Budget, path: str, progress=None,
           should_stop: Callable[[], bool] | None = None) -> int:
    """Rewrite only the units validation flagged, telling each one exactly why."""
    issues = errors_of(data.get("validation") or {})
    if not issues:
        return 0

    grouped: dict[str, list[str]] = {}
    for issue in issues:
        grouped.setdefault(issue["unit"], []).append(f'- {issue["kind"]}: {issue["detail"]}')

    # A missing contract is not a defect to argue with, it is work stage 5 never
    # finished. Reopening the unit makes the normal pipeline redo it.
    repairable = []
    for unit, reasons in grouped.items():
        if unit.partition(":")[0] not in ("class", "methods", "tables", "api", "usecases", "ui"):
            continue
        forget(data, unit)
        repairable.append((unit, "\n".join(reasons[:8])))

    if not repairable:
        return 0

    def worker(payload):
        unit, notes = payload
        return _rebuild(data, unit, notes)

    def apply_result(target: dict, payload, result):
        unit, _notes = payload
        _apply_rebuild(target, unit, result)

    units = [(unit, (unit, notes)) for unit, notes in repairable]
    return _run_units(data, units, worker, apply_result, budget, path, progress,
                      "repaired", retry_failed=True, should_stop=should_stop)
