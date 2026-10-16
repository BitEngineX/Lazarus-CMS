"""
Turning a real failure back into a corrected file.

Every check before this one is a guess about whether a file works. The parser
says it is syntactically a file; a substring assertion says a name appears
somewhere in it; a checkpoint says the section produced something. None of them
run the code, and the last build proved how far that gets: twenty files that
parsed, satisfied their assertions, passed every checkpoint, and raised
`NameError` on the first import.

This module closes the loop. It takes a failure that actually happened -- a
traceback from importing the backend, the output of a `pip install` that could
not resolve a package, a Vite build that could not find a module -- names the
file that failure is about, and asks the model to fix that file with the error
text in front of it.

Why the error text matters
--------------------------
The one retry in `executor._emit` corrects against Lazarus's own opinion of the
file ("missing: `create_app`"). This corrects against the interpreter's. A
model told "line 1: NameError: admin_crud_bp is not defined" fixes the missing
Blueprint construction; a model told "missing: `admin_crud_bp`" adds another
decorator using it, which is how the last build got where it got.

Scope, deliberately narrow
--------------------------
A repair rewrites whole files that already exist and are already named in a
traceback. It never invents a path, never touches a protected file, and stops
after `MAX_ROUNDS` because a failure that survives three real attempts is a
design problem the user should be told about rather than a file to keep
rewriting.

There is a second entry point, `from_todo`, for the findings the eight `VERIFY`
instructions wrote into `program["todo"]` and nothing ever read. Those are an
audit's opinion rather than a command that failed, so that path is bounded
harder: fewer files, worst severity first, and a finding naming something this
project does not have is left in the ledger instead of guessed at.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..engine import lib
from ..engine.editor import EditorError
from ..engine.profiles import PROTECTED_FILES

# Rounds of (fix, re-check). Three is enough for a cascade -- one broken file
# hiding a second -- and few enough that a build cannot spin here.
MAX_ROUNDS = 3

# Total model calls the repair pass may spend in one build, across every
# step it is handed (pip, npm, import, tests, audits). The per-file and
# per-round caps stop a single loop; this stops the sum: a build that needs
# twenty rewrites is a build the user should be told about, not one to keep
# paying for.
MAX_FIX_CALLS = 15

# How many files a todo-driven pass may rewrite. This path has no failing
# command behind it -- only an audit's opinion -- so it is bounded harder than
# the traceback path: a bad audit must not be able to rewrite the project.
MAX_FROM_TODO = 6

# Findings worth spending a call on, worst first. Anything else (a note, a
# style remark) is left in the ledger for a human to read.
_SEVERITY_ORDER = ("critical", "blocker", "high", "error", "warning")

# Files that must never be rewritten by a repair even if a traceback names
# them: the launcher is written by Lazarus, and the frozen design tokens are
# the whole mechanism protecting the look of the site.

# How much of a file fits in the fix prompt. Everything past this used to be
# sliced off the END of the file silently -- the model saw a file with no
# bottom and rewrote it that way, so the repair itself deleted half the
# module. Larger files now get a window around the frame the traceback names.
_MAX_VISIBLE_CHARS = 12_000
_VISIBLE_WINDOW_LINES = 400

# A traceback line: File "/abs/path/backend/routes/auth.py", line 3, in <module>
_FRAME = re.compile(r'File "([^"]+)", line (\d+)')

# Vite/rollup: "Could not resolve './components/PostList' from src/App.jsx"
_VITE_FROM = re.compile(r"from\s+([\w./\\-]+\.(?:jsx?|tsx?|css))")
# esbuild/vite also print bare "src/App.jsx:12:7: ERROR: ..."
_VITE_HEAD = re.compile(r"^\s*([\w./\\-]+\.(?:jsx?|tsx?|css)):\d+:\d+", re.M)

_FIX_PROMPT = """\
The file below is part of a generated project. Running the project produced a
real error, and the error is about this file.

## The error, verbatim
```
{error}
```

## The current contents of `{path}`
```
{code}
```

{context}
Return the complete corrected contents of `{path}` and nothing else: no
explanation, no markdown fence, no commentary before or after the file.

Rules:
- Fix the cause the error names. Do not restructure anything the error is
  silent about.
- Every name this file uses at module level must be defined or imported in this
  file. A decorator whose object is never constructed is the specific bug that
  produced this class of error before.
- Keep the file's existing imports, public names and behaviour unless the error
  is about one of them.
- Do not add dependencies. If a package is genuinely missing, use the standard
  library instead.
"""


class Repair:
    """
    One repair pass over one project.

    `ask` and `editor` are injected for the same reason `Executor` injects
    them: the whole loop can then be exercised against a stub that returns
    known-good files, with no API call and no network.
    """

    def __init__(self, project, *, ask=None, editor=None, job=None,
                 budget: int = MAX_FIX_CALLS):
        self.project = project
        self.src = Path(project.src)
        self.ask = ask or lib.ask_ai
        self.job = job
        self.budget = budget
        self.calls_left = budget
        if editor is not None:
            self.editor = editor
        else:
            from ..engine.editor import Editor
            self.editor = Editor(str(self.src))
        self.fixed: list[str] = []
        self.attempts: dict[str, int] = {}
        self._state_path = Path(self.src) / ".lazarus" / "repair_state.json"
        self._load_state()

    # ===== persistence: repair memory survives across install jobs =====
    #
    # Every install job creates a fresh Repair. Without persistence, a file
    # that fails every repair is re-attempted in every job -- the budget
    # resets, the calls burn, the state never moves. The attempts and the
    # fixed list are stored under `.lazarus/repair_state.json` so a stubborn
    # file is retired once and the cascade continues where it stopped.

    def _load_state(self) -> None:
        try:
            data = json.loads(self._state_path.read_text())
            self.attempts = dict(data.get("attempts") or {})
            self.fixed = list(data.get("fixed") or [])
        except (OSError, ValueError):
            pass

    def _save_state(self) -> None:
        try:
            self._state_path.parent.mkdir(parents=True, exist_ok=True)
            # A half-written state file is worse than a missing one: the
            # loader silently drops unreadable state, so a crash mid-write
            # would quietly erase every retirement counter. Same temp +
            # os.replace contract as every other state file.
            lib.atomic_write(str(self._state_path), json.dumps({
                "attempts": self.attempts, "fixed": sorted(self.fixed)}))
        except OSError:
            pass

    # ===== logging =====

    def _log(self, line: str) -> None:
        if self.job is not None:
            self.job.log(line)

    def _step(self, line: str) -> None:
        if self.job is not None:
            self.job.step(line)

    # ===== the loop =====

    def run(self, check, *, rounds: int = MAX_ROUNDS) -> dict:
        """
        Re-run `check` until it passes or the rounds are spent.

        `check` is any callable returning a `toolchain.Step`: the import smoke
        test, a pip install, a frontend build. Each failure is read for the
        file it is about, that file is rewritten, and `check` runs again --
        against reality, not against an assertion list. The outcome carries
        the final `step` the loop saw, so a caller does not pay for one more
        full check just to learn what this loop already knows.
        """
        step = check()
        if step.ok:
            return {"ok": True, "rounds": 0, "fixed": [], "reason": "",
                    "step": step}

        for attempt in range(1, rounds + 1):
            # MRT-08: the stop contract -- polled before every mutation, the
            # same rule executor/runtime_agent/toolchain already follow. A
            # job flagged stopping must not rewrite one more file; what it
            # already rewrote stays (each rewrite was followed by a green
            # check, so the tree is consistent), and the outcome says why.
            if self.job is not None and self.job.stopping:
                self._log("  stopping on request -- no further rewrites")
                return {"ok": False, "rounds": attempt - 1,
                        "fixed": list(self.fixed),
                        "reason": "stopped on request", "step": step}
            target = self._blame(step.detail)
            if not target:
                self._log("  the failure does not name a file in this project, "
                          "so there is nothing to repair automatically")
                return {"ok": False, "rounds": attempt - 1,
                        "fixed": list(self.fixed), "reason": step.detail,
                        "step": step}

            self._step(f"repair {attempt}/{rounds}: {target}")
            if not self._rewrite(target, step.detail):
                return {"ok": False, "rounds": attempt - 1,
                        "fixed": list(self.fixed), "reason": step.detail,
                        "step": step}

            step = check()
            if step.ok:
                self._log(f"  fixed after {attempt} round(s): "
                          + ", ".join(self.fixed))
                return {"ok": True, "rounds": attempt,
                        "fixed": list(self.fixed), "reason": "",
                        "step": step}

        return {"ok": False, "rounds": rounds, "fixed": list(self.fixed),
                "reason": step.detail, "step": step}

    def from_todo(self, program: dict, *, limit: int = MAX_FROM_TODO) -> dict:
        """
        Act on what the audits found.

        Eight `VERIFY` instructions spend a call each to inspect the tree and
        write their findings into `program["todo"]`. Nothing read that list. It
        was printed by the compiler runner and otherwise ignored, which made
        those eight calls the most expensive no-op in the build: real problems,
        correctly identified, filed and forgotten.

        This turns each open finding into a rewrite of the file it names. It is
        the one repair path with no failing command behind it, so it is bounded
        harder: `limit` files, highest severity first, and a finding that does
        not name a file this project has is left in the ledger rather than
        guessed at.
        """
        findings = _open_findings(program)
        if not findings:
            return {"ok": True, "fixed": [], "considered": 0, "skipped": 0}

        skipped = 0
        todo_fixed: list[str] = []
        for severity, where, what, entry in findings:
            if len(todo_fixed) >= limit:
                skipped += 1
                continue
            target = self._locate(where)
            if not target:
                skipped += 1
                continue
            self._step(f"todo: {target} ({severity})")
            error = (f"A quality audit of this project reported:\n"
                     f"[{severity}] {where}: {what}")
            if self._rewrite(target, error):
                entry["status"] = "addressed"
                todo_fixed.append(target)

        return {"ok": True, "fixed": todo_fixed,
                "considered": len(findings), "skipped": skipped}

    def _locate(self, where: str) -> str:
        """
        The project file a finding is about.

        An audit names its subject the way the blueprint does -- a class, a
        module, sometimes a path. A path is used as given; anything else is
        matched against the files on disk by stem, and an ambiguous match is
        declined rather than resolved by picking the first one.
        """
        text = str(where or "").strip().replace("\\", "/")
        if not text:
            return ""
        if "/" in text and self._repairable(text):
            return text

        stem = _snake(text.rsplit(".", 1)[-1])
        if not stem:
            return ""
        matches = [p for p in self.editor.files()
                   if Path(p).stem == stem and self._repairable(p)]
        return matches[0] if len(matches) == 1 else ""

    # ===== reading the failure =====

    def _blame(self, error: str) -> str:
        """
        The project file this failure is about, or "".

        Tracebacks are read from the bottom up: the deepest frame inside the
        project is where the error actually is, and the frames above it are
        whoever imported it. A frame in site-packages is not this project's
        file, and rewriting the caller because the callee is broken is how a
        repair loop makes things worse.
        """
        if not error:
            return ""

        # "cannot import name 'X' from 'module'" names the module that should
        # have X -- the owner of the missing name, not the file that imports
        # it. The traceback's deepest frame is the importer: fixing that means
        # deleting the import, which is how a repair removes functionality.
        # Prefer adding the name to its owner; the owner's instruction
        # assertions then guide the rewrite (and hold it accountable).
        importerr = re.search(
            r"cannot import name ['\"]([\w.]+)['\"] from ['\"]([\w.]+)['\"]",
            error)
        if importerr:
            parts = importerr.group(2).split(".")
            for guess in ("/".join(parts) + ".py",
                          "/".join(parts) + "/__init__.py"):
                if self._repairable(guess):
                    return guess

        candidates: list[str] = []
        for match in _FRAME.finditer(error):
            relative = self._relative(match.group(1))
            if relative:
                candidates.append(relative)
        if candidates:
            for relative in reversed(candidates):
                if self._repairable(relative):
                    return relative

        # A missing module named without a frame: "No module named
        # 'backend.routes.m_admin_crud'" is about the file that imports it,
        # which the traceback did name -- but if only the message survived,
        # the registry is the one file that can be wrong this way.
        missing = re.search(r"No module named ['\"]([\w.]+)['\"]", error)
        if missing:
            parts = missing.group(1).split(".")
            for guess in ("/".join(parts[:-1]) + "/__init__.py",
                          "/".join(parts) + ".py"):
                if self._repairable(guess):
                    return guess

        for pattern in (_VITE_FROM, _VITE_HEAD):
            for match in pattern.finditer(error):
                relative = self._relative(match.group(1))
                if relative and self._repairable(relative):
                    return relative
        return ""

    def _relative(self, path: str) -> str:
        """A path from the error, expressed relative to the project src."""
        text = str(path).replace("\\", "/").strip()
        if not text:
            return ""
        root = str(self.src).replace("\\", "/").rstrip("/")
        if text.startswith(root + "/"):
            text = text[len(root) + 1:]
        text = text.lstrip("./")
        if "site-packages" in text or text.startswith("/"):
            return ""
        return text

    def _repairable(self, relative: str) -> bool:
        if not relative or relative in PROTECTED_FILES:
            return False
        if self.attempts.get(relative, 0) >= 2:
            # Twice on the same file with the same failure means the model is
            # not converging; another round would only spend a call.
            return False
        return self.editor.exists(relative)

    # ===== writing the fix =====

    def _visible_code(self, relative: str, current: str, error: str) -> str:
        """
        What the model may see of a file that does not fit the prompt.

        The old slice was `current[:12000]`: the model saw the head of a
        large file, its rewrite came back without the bottom half, and the
        repair itself deleted the rest of the module. When the file does not
        fit, show a window around the traceback frame that names it instead;
        with no frame to anchor on, decline rather than let a truncated view
        author the whole file.
        """
        if len(current) <= _MAX_VISIBLE_CHARS:
            return current
        line_no = None
        for frame in _FRAME.finditer(error):
            if frame.group(1).replace("\\", "/").endswith(relative):
                line_no = int(frame.group(2))
                break
        if line_no is None:
            self._log(f"  {relative} is over the prompt budget and the "
                      "failure does not name a line in it; declining")
            return ""
        lines = current.splitlines(keepends=True)
        half = _VISIBLE_WINDOW_LINES // 2
        start = max(0, line_no - 1 - half)
        window = "".join(lines[start:start + _VISIBLE_WINDOW_LINES])
        return window[:_MAX_VISIBLE_CHARS]

    def _rewrite(self, relative: str, error: str) -> bool:
        from .executor import check_file, extract_code

        current = self.editor.read_or_none(relative)
        if current is None:
            return False
        visible = self._visible_code(relative, current, error)
        if not visible:
            return False

        # The file's original instruction carries the assertions that made it
        # worth writing. Checking the rewrite against an empty instruction --
        # the old bug -- let a repair pass that "parsed" but had none of the
        # required content: the auth_service that came back as a bare model
        # class, the route table that forgot to import the blueprint it
        # registers. The rewrite has to satisfy the same contract the first
        # write did, or it is not a repair, it is a new bug.
        instruction = self._instruction_for(relative)
        budget = 2  # two attempts with feedback, then give up on this file
        for attempt in range(budget):
            if self.calls_left <= 0:
                self._log("  repair budget spent; not spending another call")
                return False
            self.calls_left -= 1
            prompt = _FIX_PROMPT.format(
                error=error[-3000:], path=relative, code=visible,
                context=self._context_for(error, relative))
            try:
                reply = self.ask(
                    prompt,
                    system=("You repair one file in an existing project. You reply "
                            "with the complete file and nothing else."),
                    max_tokens=min(8000, max(1500, len(current) // 2 + 1200)))
            except lib.AIError as exc:
                # The API being down (quota, network, rate limit) is not
                # evidence that this file is unfixable. The budget is spent --
                # ask_ai already retried with backoff underneath -- but the
                # per-file retirement counter must not move, or one outage
                # would retire every file it touched, permanently (the state
                # is persisted), and no later install could repair them.
                self._log(f"  the repair call for {relative} failed: {exc}")
                return False
            # The retirement counter counts replies, not dials. A reply that
            # came back and was rejected is convergence evidence; an API
            # error is not.
            self.attempts[relative] = self.attempts.get(relative, 0) + 1
            self._save_state()

            fixed = extract_code(reply, relative)
            fatal, soft = check_file(instruction, fixed, relative)
            missing = fatal + soft
            if not missing:
                # MRT-08: the stop may have arrived while the reply was in
                # flight -- the write is the mutation, and it must not happen
                # after the flag is up.
                if self.job is not None and self.job.stopping:
                    self._log("  stopping on request -- the reply is dropped, "
                              f"{relative} stays as it was")
                    return False
                try:
                    self.editor.overwrite(relative, fixed)
                except EditorError as exc:
                    self._log(f"  could not write {relative}: {exc}")
                    return False
                if relative not in self.fixed:
                    self.fixed.append(relative)
                self._save_state()
                self._log(f"  rewrote {relative} ({len(fixed)} bytes)")
                return True
            # Tell the model what the rewrite still lacks and try once more.
            error = (error[-2500:]
                     + "\n\nThe rewrite was rejected because it is still "
                     + "missing: " + "; ".join(missing[:6]))
            self._log(f"  rewrite for {relative} rejected: "
                      + "; ".join(missing[:4]))
        return False

    def _instruction_for(self, relative: str) -> dict:
        """The instruction that originally writes this file, for its
        assertions. Repair must hold the rewrite to the same contract."""
        from .executor import _target_of
        from . import projects
        program = projects.read_json(self.project.program_path, default={}) \
            or {}
        for instruction in program.get("instructions") or []:
            if _target_of(instruction) == relative:
                return instruction
        return {}

    def _siblings(self, relative: str) -> str:
        """
        What else exists next to this file.

        The single most common generated failure is an import of a module that
        was written under a different name. Listing the directory turns that
        from a guess into a lookup.
        """
        parent = Path(relative).parent
        try:
            names = sorted(
                p.name for p in (self.src / parent).iterdir() if p.is_file())
        except OSError:
            return ""
        if not names:
            return ""
        listing = "\n".join(f"- {n}" for n in names[:40])
        return (f"## Files that actually exist in `{parent}/`\n"
                f"Import from these names, not from names you expect:\n"
                f"{listing}\n\n")

    def _project_files(self) -> str:
        """Every file the project has, for import errors.

        "No module named 'backend.service.blog_query_service'" cannot be
        fixed by looking at the file that imports it: the correct module
        lives somewhere else in the tree, and the model can only find it if
        the tree is shown. Listing the whole project turns the fix from a
        guess into a lookup.
        """
        try:
            names = sorted(
                str(p.relative_to(self.src))
                for p in self.src.rglob("*") if p.is_file()
                and ".lazarus" not in p.parts
                and "__pycache__" not in p.parts
                and ".venv" not in p.parts)
        except OSError:
            return ""
        if not names:
            return ""
        listing = "\n".join(f"- {n}" for n in names[:120])
        return ("## The complete project tree\n"
                f"These are all the files on disk. Import from these paths "
                f"only:\n{listing}\n\n")

    def _context_for(self, error: str, relative: str) -> str:
        siblings = self._siblings(relative)
        if re.search(r"No module named|cannot import name", error):
            return siblings + self._project_files()
        return siblings


def _snake(text: str) -> str:
    """`PostService` -> `post_service`, to match a generated file name."""
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(text))
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", spaced)
    return cleaned.strip("_").lower()


def _open_findings(program: dict) -> list[tuple[str, str, str, dict]]:
    """
    Every open audit finding worth acting on, worst first.

    Returns the entry itself alongside each finding so the caller can mark it
    addressed: a finding that produced a rewrite must not be offered again on
    the next install, or a retry would spend the same calls twice.
    """
    found: list[tuple[int, str, str, str, dict]] = []
    for entry in program.get("todo") or []:
        if not isinstance(entry, dict) or entry.get("status") != "open":
            continue
        for finding in entry.get("findings") or []:
            if not isinstance(finding, dict):
                continue
            severity = str(finding.get("severity") or "").strip().lower()
            if severity not in _SEVERITY_ORDER:
                continue
            found.append((
                _SEVERITY_ORDER.index(severity),
                severity,
                str(finding.get("where") or entry.get("check") or ""),
                str(finding.get("what") or ""),
                entry,
            ))
    found.sort(key=lambda row: row[0])
    return [(severity, where, what, entry)
            for _, severity, where, what, entry in found]
