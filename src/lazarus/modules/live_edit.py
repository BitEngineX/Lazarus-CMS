"""
The chat edit loop: one user message, one targeted patch, one hot rebuild.

After the first quick build the site is live, and the owner's directive
(2026-10-12) is the AI Studio shape: "هر تغییری خواستم بگویم تا اعمال کند" --
whatever I want changed, I say it and it happens. This module is that loop
(`docs/fast-mode-spec.md` §2, the edit-loop row):

    message ──> pick the touched file ──> one model call rewrites it
            ──> hot rebuild of only what the file touches
            ──> smoke the result ──> preview ready

The ceilings are hard and the spec's own: **≤2 calls / 120 seconds** per
edit. The blueprint is never rewritten -- edits are a layer on top of it, in
the generated tree, journaled by the editor like every other mutation. A
patch that breaks the running site is reverted to its savepoint
(`editor.mark()` / `revert_to`), the server is restarted on the previous
code, and the answer says so: an edit that made things worse must not leave
the site worse.

Events (`edit_started`, `patched`, `rebuilt`, `preview_ready`) go out two
ways: as `event:{json}` lines in the job log -- the poll route already
streams the log, so the UI gets progress without new plumbing -- and as the
`events` list in the result, each carrying `eta_s`, the seconds the spec's
stage-bar has left.

File choice is heuristic first (a message that names a page or a module
resolves without a call), and the patch prompt lets the model correct the
choice by naming the file it actually edited -- one call therefore covers
both "which file" and "what the new content is". Nothing here talks to
anything but the project tree, the editor, and the one `ask` it is given.
"""

from __future__ import annotations

import ast
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

from ..engine import intake
from ..engine.editor import Editor, EditorError
from ..engine.profiles import LAUNCHER_FILE, PROTECTED_FILES
from . import projects
from .budget import StageBudget

# The spec's edit-loop ceilings (§2): per message, not per day.
MAX_CALLS = 2
MAX_SECONDS = 120.0
MAX_FILES = 2

# A page's rendered file and the directory it lives in.
DIST_DIR = "frontend/dist"

# How much of the project tree the patch prompt shows. The model cannot
# import from names it was never shown; the whole tree of a quick site is
# small, but the bound holds for standard trees too.
_TREE_LIMIT = 80

_EDIT_PROMPT = """You are editing one file of a LIVE website so it satisfies \
the user's request. The site is running; the file is hot-swapped and the \
server restarted right after you answer.

## The user's request (it may be in Persian)
{message}

## The file chosen to edit: `{path}`
```{lang}
{code}
```

## The project's files (imports, routes and pages live among these)
{tree}

If a different existing file fits the request better, edit that one instead.

Reply in exactly this shape, with nothing before or after it:
PATH: <the file you actually edited, relative to the project root>
```{lang}
<the COMPLETE new contents of that file>
```

Rules:
- Change only what the request asks for; keep every other line, import, \
route and behaviour exactly as it is.
- The file must stay valid: Python must parse, HTML must be a whole document.
- No new third-party dependencies. Use what the file already imports.
- Keep every URL relative. Never introduce localhost or an absolute origin.
"""

_RETRY_NOTE = ("\n\nYour previous reply was not a usable patch for this "
               "project: {reason}. Answer again for the SAME request, in "
               "exactly the shape asked for.")


# ══════════════════════════════════════════════════════════════════════
#  Choosing the file the message is about
# ══════════════════════════════════════════════════════════════════════

def _editable_files(editor: Editor) -> list[str]:
    """Every project file a chat edit may touch, protected files excluded."""
    return [f for f in editor.files()
            if f not in PROTECTED_FILES and f != LAUNCHER_FILE]


def _candidate_files(editor: Editor, message: str) -> list[str]:
    """
    The files the message plausibly names, best first, without any call.

    Evidence is token overlap with the file's name parts: "هدر صفحهٔ تماس"
    scores `contact.html` through its slug, "the auth route" scores
    `backend/routes/auth.py` through its stem. When nothing matches, the
    home page is the honest default for a quick site -- it is the page the
    user is looking at -- and an empty list means the prompt itself will
    have to pick.
    """
    files = _editable_files(editor)
    tokens = {t for t in intake.normalize(message).split() if len(t) > 1}
    scored: list[tuple[int, str]] = []
    for relative in files:
        parts = re.split(r"[-_. /]+", Path(relative).stem.lower())
        score = sum(1 for part in set(parts) if part and part in tokens)
        if score:
            scored.append((-score, relative))
    if scored:
        scored.sort()
        return [f for _, f in scored[:MAX_FILES]]
    home = f"{DIST_DIR}/index.html"
    return [home] if home in files else files[:1]


# ══════════════════════════════════════════════════════════════════════
#  The patch call
# ══════════════════════════════════════════════════════════════════════

def _lang_of(path: str) -> str:
    return {"py": "python", "html": "html", "css": "css", "js": "javascript",
            "json": "json", "md": "markdown"}.get(Path(path).suffix[1:].lower(),
                                                   "")


def _tree(editor: Editor) -> str:
    names = _editable_files(editor)[:_TREE_LIMIT]
    return "\n".join(f"- {n}" for n in names) or "- (empty project)"


def _prompt_for(message: str, path: str, code: str, editor: Editor,
                note: str = "") -> str:
    return _EDIT_PROMPT.format(message=message, path=path, lang=_lang_of(path),
                               code=code, tree=_tree(editor)) + note


def _parse_patch(reply: str, editor: Editor, current: dict[str, str]
                 ) -> tuple[str, str] | None:
    """
    `(path, new_text)` out of a model reply, or None when it is unusable.

    The reply's `PATH:` line wins over the suggested target -- that is what
    lets one call both correct the file choice and deliver the patch -- but
    the path is accepted only if it names an existing, editable file. The
    code is cut by the executor's own fence parser, the same one every
    instruction reply goes through.
    """
    from .executor import extract_code  # local: executor imports the engine

    if not reply or not reply.strip():
        return None
    found = re.search(r"^\s*PATH:\s*(\S+)", reply, re.M)
    path = (found.group(1) if found else "").strip().strip("`\"'")
    path = path.replace("\\", "/").lstrip("/")
    if not path or path not in _editable_files(editor):
        path = next(iter(current), "")
        if not path:
            return None
    code = extract_code(reply, path)
    if not code or not code.strip():
        return None
    if not code.strip().lower().startswith(("<", "<!doctype")) \
            and path.endswith(".html"):
        return None  # a "patch" with no HTML in it would publish garbage
    if code == current.get(path):
        return None  # an identical file is not an edit
    return path, code


def _python_ok(text: str) -> str:
    """Empty when the Python parses; the SyntaxError's message when not."""
    try:
        ast.parse(text)
        return ""
    except SyntaxError as exc:
        return f"{exc.__class__.__name__}: {exc}"


def _html_ok(text: str) -> str:
    lowered = text.strip().lower()
    if "<html" not in lowered and "<body" not in lowered and "<div" not in lowered:
        return "the reply has no HTML structure in it"
    return ""


def _validity(path: str, text: str) -> str:
    """A one-line reason the patch is unusable, or '' when it is fine."""
    if path.endswith(".py"):
        return _python_ok(text)
    if path.endswith(".html"):
        return _html_ok(text)
    return ""


# ══════════════════════════════════════════════════════════════════════
#  Hot rebuild: only what the patch touches
# ══════════════════════════════════════════════════════════════════════

def _routes_in(text: str) -> list[str]:
    """The GET-able route paths a backend file declares, placeholders filled."""
    paths: list[str] = []
    for match in re.finditer(
            r"@\w+\.(?:route|get)\(\s*[\"']([^\"']+)[\"']", text):
        path = match.group(1)
        if "<" in path or ":" in path or path in paths:
            continue  # a parameterised route needs an argument; skip it
        paths.append(path)
    return paths


def _probe_routes(src: Path, backend_files: list[str], editor: Editor
                  ) -> list[str]:
    """
    GET the routes the patched backend declares; return the ones that 500.

    The definition of "done" in quick (spec §3.4) is every route answering
    without a 500, so the edit loop checks exactly the routes the patch
    could have touched -- nothing more, nothing over the network but this
    site's own port.
    """
    from . import runtime  # local: runtime imports toolchain

    state = runtime.status(src)
    if not state.get("running"):
        return []
    base = f"http://localhost:{state['port']}"
    broken: list[str] = []
    for relative in backend_files:
        text = editor.read_or_none(relative) or ""
        for route in _routes_in(text)[:8]:
            url = base + (route if route.startswith("/") else "/" + route)
            try:
                with urllib.request.urlopen(url, timeout=5) as response:
                    code = response.status
            except urllib.error.HTTPError as exc:
                code = exc.code
            except (urllib.error.URLError, OSError, ValueError):
                code = 0
            if code >= 500 or code == 0:
                broken.append(f"{route} -> {code or 'no answer'}")
    return broken


# ══════════════════════════════════════════════════════════════════════
#  The loop itself
# ══════════════════════════════════════════════════════════════════════

def run_edit(project, message: str, *, job, ask, output_dir) -> dict:
    """
    One chat message against the live site, under the spec's ceilings.

    Returns `{ok, applied, rolled_back, degraded, reason, events, telemetry}`.
    `ok` is False when nothing was applied or when the patch had to be rolled
    back -- the session turns that into an honest line in the chat, and the
    site stays on its previous code either way.
    """
    from . import runtime, toolchain  # local: toolchain imports runtime

    src = Path(project.src)
    budget = StageBudget("edit", MAX_CALLS, MAX_SECONDS)
    capped_ask = budget.wrap_ask(ask) if ask is not None else None
    events: list[dict] = []

    def emit(name: str, **fields) -> None:
        event = {"event": name, "eta_s": int(budget.seconds_left)
                 if budget.seconds_left != float("inf") else -1, **fields}
        events.append(event)
        job.log("event:" + json.dumps(event, ensure_ascii=False))

    job.plan(4)
    emit("edit_started", message=message[:200])
    job.at(1, "picking the touched file")

    editor = Editor(str(src))
    mark = editor.mark()
    targets = _candidate_files(editor, message)
    if not targets:
        emit("preview_ready", applied=0, degraded=True,
             reason="no editable file in this project")
        return _result(False, [], [], budget, events,
                       "this project has no editable files")

    # ── patch (≤2 calls across every target, hard-capped by the budget) ──
    patched: list[str] = []
    reason = ""
    for target in targets[:MAX_FILES]:
        # MRT-08: the stop contract -- polled before every mutation. A job
        # flagged stopping must not start another patch.
        if job.stopping:
            reason = reason or "stopped on request before the next patch"
            break
        if budget.expired or budget.calls_left <= 0 or capped_ask is None:
            reason = reason or "the edit budget was spent before a patch"
            break
        current_text = editor.read_or_none(target)
        if current_text is None:
            continue
        job.at(2, f"patching {target}")
        prompt = _prompt_for(message, target, current_text, editor)
        note = ""
        path, code = None, ""
        for attempt in (1, 2):  # the two calls the spec allows, total
            try:
                reply = capped_ask(prompt + note,
                                   system=("You edit one file of a running "
                                           "website and reply with the PATH "
                                           "line and the complete file, "
                                           "nothing else."),
                                   max_tokens=8000)
            except Exception as exc:  # noqa: BLE001 -- budget/API refusals
                reason = f"the edit call failed: {exc}"
                break
            parsed = _parse_patch(reply, editor, {target: current_text})
            if parsed is None:
                reason = "the reply was not a usable patch"
                note = _RETRY_NOTE.format(reason=reason)
                continue
            path, code = parsed
            invalid = _validity(path, code)
            if not invalid:
                break
            reason = invalid
            note = _RETRY_NOTE.format(reason=invalid)
            path, code = None, ""
        if path is None:
            continue
        # MRT-08: the stop arrived while the reply was in flight -- the write
        # is the mutation, and it must not happen after the flag is up.
        if job.stopping:
            reason = reason or "stopped on request before the write"
            break
        try:
            editor.overwrite(path, code)
        except EditorError as exc:
            reason = f"the patch for {path} could not be written: {exc}"
            continue
        patched.append(path)
        emit("patched", path=path)
        if job.stopping:
            break
        if len(patched) >= MAX_FILES or budget.calls_left <= 0:
            break

    # MRT-08: a stop with patches already written leaves the tree mutated
    # while nothing was deployed -- exactly the side-effect/status mismatch
    # the audit flagged. The deploy phase never ran (it happens after this
    # loop), so the server still serves the pre-edit code: revert the tree
    # to the mark and the two agree again, honestly, without a restart.
    if job.stopping and patched:
        undone = editor.revert_to(mark)
        reason = (f"stopped on request; {len(undone)} written file(s) "
                  "reverted, nothing was deployed")
        emit("preview_ready", applied=0, rolled_back=True, degraded=True,
             reason=reason)
        return _result(False, [], undone, budget, events, reason)

    if not patched:
        emit("preview_ready", applied=0, degraded=True, reason=reason)
        return _result(False, [], [], budget, events,
                       reason or "no usable patch was produced")

    # ── hot rebuild: restart only for backend changes, copy only pages ──
    backend = [p for p in patched if p.startswith("backend/")
               and p.endswith(".py")]
    # MRT-07: frontend SOURCE -- the JSX/CSS/JS the site is made of. The old
    # heuristic knew backend .py and dist/*.html and dropped everything else
    # between the source tree and the deployed output: applied=1, ok=true,
    # and the site never changed. A source patch now goes through the real
    # pipeline: build, validate, publish every dist file -- or roll back.
    frontend_src = [p for p in patched
                    if p.startswith("frontend/")
                    and not p.startswith(DIST_DIR + "/")]
    pages = [p[len(DIST_DIR) + 1:] for p in patched
             if p.startswith(DIST_DIR + "/") and p.endswith(".html")]

    if frontend_src:
        built = toolchain.build_frontend(src, job=job)
        if not built.ok:
            undone = _rollback(editor, mark, src, job)
            reason = f"the frontend build failed on the patched code: " \
                     f"{built.detail}"
            emit("preview_ready", applied=0, rolled_back=True, degraded=True,
                 reason=reason)
            return _result(False, [], undone, budget, events, reason)
        # The rebuild owns dist: publish every file it produced, not just the
        # pages -- bundles, chunks, assets, all of it. hot_publish merges the
        # manifest, so nothing a full build deployed is un-published here.
        dist_files = [f[len(DIST_DIR) + 1:] for f in editor.files()
                      if f.startswith(DIST_DIR + "/")]
        published = toolchain.hot_publish(src, output_dir, dist_files, job=job)
        if not published.ok:
            undone = _rollback(editor, mark, src, job)
            reason = f"the rebuilt frontend could not be published: " \
                     f"{published.detail}"
            emit("preview_ready", applied=0, rolled_back=True, degraded=True,
                 reason=reason)
            return _result(False, [], undone, budget, events, reason)

    job.at(3, "hot rebuild")
    if backend:
        runtime.stop(src)
        started = runtime.start(src, job=job)
        if not started.ok:
            undone = _rollback(editor, mark, src, job)
            emit("preview_ready", applied=0, rolled_back=True, degraded=True,
                 reason="the server would not start on the patched code")
            return _result(False, [], undone, budget, events,
                           "the server would not start on the patched code")
        broken = _probe_routes(src, backend, editor)
        smoke = runtime.smoke_probe(src, job=job)
        if broken or not smoke.ok:
            detail = "; ".join(broken) or smoke.detail
            undone = _rollback(editor, mark, src, job)
            emit("preview_ready", applied=0, rolled_back=True, degraded=True,
                 reason=f"the patched routes failed the smoke: {detail}")
            return _result(False, [], undone, budget, events,
                           f"the patched routes failed the smoke: {detail}")

    if pages:
        toolchain.hot_publish(src, output_dir, pages, job=job)

    emit("rebuilt", paths=patched)
    job.at(4, "preview")
    emit("preview_ready", applied=len(patched))
    return _result(True, patched, [], budget, events, "")


def _rollback(editor: Editor, mark: int, src: Path, job) -> list[str]:
    """Undo every mutation this edit made, then restart on the old code."""
    from . import runtime  # local

    undone = editor.revert_to(mark)
    job.log(f"  rolled back {len(undone)} mutation(s): "
            + ", ".join(sorted(set(undone))))
    runtime.stop(src)
    restarted = runtime.start(src, job=job)
    if not restarted.ok:
        # The previous code started before; a failure now is environmental.
        job.log("  warning: the previous version did not come back up: "
                + restarted.detail)
    return undone


def _result(ok: bool, applied: list[str], rolled_back: list[str],
            budget: StageBudget, events: list[dict], reason: str) -> dict:
    degraded = bool(rolled_back) or budget.degraded or not ok
    telemetry = budget.telemetry()
    return {
        "ok": ok,
        "applied": applied,
        "rolled_back": rolled_back,
        "degraded": degraded,
        "reason": reason,
        "events": events,
        "telemetry": telemetry,
    }
