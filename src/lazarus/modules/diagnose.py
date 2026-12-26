"""
Post-build self-diagnosis: the build's own doctor (SELF-DIAGNOSIS).

The pieces existed -- `runtime.import_check` boots the generated backend,
the todo ledger carries findings, `Repair.from_todo` acts on them -- but
nothing ran them together on a finished tree, and the frontend had no check
at all. The owner received a project whose backend did not import and whose
"frontend" was one API document, while program.json said `done` all the
same: the tree was never asked whether it worked.

`diagnose` is that ask, as one entry point:

    backend   -- the generated app is imported in place (the probe the
                 repair pass can act on, with the traceback verbatim);
    frontend  -- `frontend/dist` holds a real page set, not an orphan
                 document (the check that did not exist at all);

and every hard finding is filed into `program["todo"]` -- the same ledger
`Repair.from_todo` reads -- as an entry naming a file the project really
has, so the next repair pass can act on it instead of skipping it. A
finding is filed once: re-running the doctor never stacks duplicate
entries.

The build pipeline calls this with `backend=False` right before publish
(the import gate already converged); standalone callers get the full
examination.
"""
from __future__ import annotations

import re
from pathlib import Path

from . import projects, runtime
from .toolchain import has_real_frontend

# The checks, named the way the todo ledger names things.
BACKEND_CHECK = "backend-imports"
FRONTEND_CHECK = "frontend-pages"
CONTENT_CHECK = "frontend-content"

# Strings that mean a page is a debug/placeholder document, not a product.
# Each is a hard finding: the owner's complaint was exactly this class of
# text on the page ("not several APIs that do nothing").
_PLACEHOLDER_MARKERS = (
    'id="api"',
    "built with Lazarus",
    "nothing to show yet",
    "Feature 1",
    "What it does (1)",
    'onsubmit="return false"',
    "loading /api/",
)
_MAX_CONTENT_FINDINGS = 5

# A traceback's `File "..."` line, for naming the file a backend failure
# really points at.
_FRAME = re.compile(r'File "([^"]+)", line')

# Findings per check are bounded: a tree that cascades fifty import errors
# is one problem, and the traceback already says so better than fifty
# entries would.
_MAX_FINDINGS = 3


def diagnose(project, *, job=None, backend: bool = True) -> dict:
    """
    Examine the finished tree and file what does not work.

    Returns `{ok, backend, frontend, findings}` where `backend`/`frontend`
    mirror the two checks (`{ok, detail}`, backend `{}` when skipped) and
    `findings` lists everything filed into program.json.
    """
    src = Path(project.src)
    report: dict = {"ok": True, "backend": {}, "frontend": {}, "findings": []}

    if backend:
        imported = runtime.import_check(src, job=job)
        report["backend"] = {"ok": imported.ok, "detail": imported.detail}
        if not imported.ok:
            report["ok"] = False
            for finding in _backend_findings(imported.detail, src):
                if _file_finding(project, BACKEND_CHECK, finding):
                    report["findings"].append(finding)

    fe_ok, why = has_real_frontend(src)
    report["frontend"] = {"ok": fe_ok, "detail": why}
    bad = _content_findings(src)
    report["content"] = {
        "ok": not bad,
        "detail": ("no placeholder markers or broken links" if not bad
                   else f"{len(bad)} content problem(s)"),
    }
    if not fe_ok:
        report["ok"] = False
        _file_finding(project, FRONTEND_CHECK, {
            "severity": "error",
            "where": "frontend/dist",
            "what": why,
            "fix": "render the fallback pages (the build step does this "
                   "automatically; standalone, re-run the build)",
        })
    if bad:
        report["ok"] = False
        for finding in bad[:_MAX_CONTENT_FINDINGS]:
            if _file_finding(project, CONTENT_CHECK, finding):
                report["findings"].append(finding)

    if job is not None:
        _log(job, f"  diagnosis: {'clean' if report['ok'] else 'findings'} "
                  f"({len(report['findings'])} filed)")
    return report


# ══════════════════════════════════════════════════════════════════════
#  filing
# ══════════════════════════════════════════════════════════════════════


def _file_finding(project, check: str, finding: dict) -> bool:
    """
    Append one open entry to `program["todo"]`, unless it is already there.

    Returns False when the entry existed (the caller does not double-count
    it). program.json is only rewritten when something changed.
    """
    program = projects.read_json(project.program_path, default={}) or {}
    todo = program.setdefault("todo", [])
    if not isinstance(todo, list):
        program["todo"] = todo = []

    for entry in todo:
        if (isinstance(entry, dict) and entry.get("check") == check
                and entry.get("status") == "open"):
            return False

    todo.append({
        "check": check,
        "section": "diagnosis",
        "status": "open",
        "findings": [finding],
    })
    projects.write_json(project.program_path, program)
    return True


def _content_findings(src: Path) -> list[dict]:
    """
    Look at the pages that will actually ship, not just count them.

    Two hard checks, both zero-cost and deterministic:
      * a debug/placeholder marker on a page (endpoint table, "built with
        Lazarus · fast mode", "nothing to show yet", a dead form);
      * a local link to a page that is not in `frontend/dist`.
    """
    dist = Path(src) / "frontend" / "dist"
    findings: list[dict] = []
    if not dist.is_dir():
        return findings
    for page in sorted(dist.glob("*.html")):
        try:
            text = page.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = f"frontend/dist/{page.name}"
        for marker in _PLACEHOLDER_MARKERS:
            if marker in text:
                findings.append({
                    "severity": "error",
                    "where": rel,
                    "what": f"placeholder/debug marker on the page: {marker!r}",
                    "fix": "replace the marker with real content or a working "
                           "control (the page is part of the product UI)",
                })
                break
        links = set(re.findall(r'href="([^"#?]+\.html)(?:[?#][^"]*)?"', text))
        for target in sorted(links):
            if target.startswith(("http://", "https://", "//")):
                continue
            if not (dist / target).is_file():
                findings.append({
                    "severity": "error",
                    "where": rel,
                    "what": f"link to a missing page: {target}",
                    "fix": "point the link at a page that exists in "
                           "frontend/dist",
                })
        if len(findings) >= _MAX_CONTENT_FINDINGS:
            break
    return findings[:_MAX_CONTENT_FINDINGS]


def _backend_findings(detail: str, src: Path) -> list[dict]:
    """
    A traceback into findings that name files repair can rewrite.

    The import probe's output is a traceback tail; the last `File "..."`
    frame before the exception is the file the failure lives in, made
    relative to the project tree so `Repair.from_todo._locate` finds it. A
    traceback that names no project file (a missing dependency, say) is
    still filed -- the entry keeps the exception line -- but it names no
    file, so repair skips it rather than guessing.
    """
    lines = [line.strip() for line in (detail or "").strip().splitlines()
             if line.strip()]
    if not lines:
        return []

    where = ""
    for line in lines:
        found = _FRAME.search(line)
        if found:
            path = Path(found.group(1))
            try:
                where = str(path.relative_to(src))
            except ValueError:
                where = path.name
    what = lines[-1][:300]
    findings = [{
        "severity": "error",
        "where": where or "backend",
        "what": what,
        "fix": "regenerate this file against the real import error",
    }]
    return findings[:_MAX_FINDINGS]


def _log(job, line: str) -> None:
    if job is not None:
        job.log(line)
