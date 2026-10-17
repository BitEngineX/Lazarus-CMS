"""
The executor: the machine that runs a compiled program.

Everything before this is preparation. `intake` decides a request is real,
`proposal_engine` turns it into a brief, `blueprint_engine` turns that into a
specification, `compiler_engine` turns that into the program's instructions, and
`assembler` turns one instruction into one sendable prompt. None of it writes a
line of the project. This module is the part that does:

    assemble  ->  ask  ->  extract  ->  check  ->  write  ->  remember

per instruction, in the order the compiler scheduled them, with the result of
each call fed back into the next as `artifacts`. That feedback is the whole
reason the earlier stages could be written offline: the assembler renders a
*declaration* of a file that does not exist yet, and replaces it with the
*definition* the moment one does. Same renderer, better input.

Four things separate this from a for-loop over prompts:

*Extraction.* The system message says to return the file and nothing else. Live
models still open with a paragraph about what they are about to do. What comes
back is written to disk verbatim, so a paragraph of English at the top of
`app.py` is a syntax error. The reply is cut down to the file.

*Checking that costs nothing.* Most of the program's instructions carry
a list of substrings the file must contain. Python and JSON files get parsed
outright. A file that fails is asked for once more with the failure named,
which is far cheaper than finding out at `npm run build`.

*Barriers.* `CHECKPOINT` is not sent anywhere -- the assembler skips it on
purpose. It is where the executor stops and asks whether the section that just
finished is fit to build on.

*Resume.* Every instruction's status is written to `program.json` as it
finishes. A build that dies at instruction 60 -- quota, network, a closed
laptop -- resumes at 60 rather than at 1. At tens of paid calls per
build, this is not a nicety.
"""

from __future__ import annotations

import ast
import builtins
import json
import os
import re

from ..engine import lib, profiles
from ..engine.assembler import Prompt, assemble
from ..engine.editor import Editor, EditorError
from . import projects

# Statuses written into program.json. The distinction between the last two is
# the one that matters at a checkpoint: `flawed` produced a file that is merely
# suspect, `failed` produced nothing at all.
PENDING = "pending"
DONE = "done"
FLAWED = "flawed"
FAILED = "failed"
SKIPPED = "skipped"

# How many times a single instruction may be attempted across resumes. A file
# that keeps failing must not be paid for on every retry -- the section's
# checkpoint already stops the build on the hole, so the honest end state is
# "failed, recorded, not spent on again". Two matches the per-file cap the
# repair pass uses for the same reason.
MAX_ATTEMPTS = 2

# Names every module may load without binding: the stdlib builtins, plus the
# dunder module-globals (`__name__`, `__file__`, ...) a generated `app.py`
# legitimately reads. A name outside this set used at module level is the
# class B bug -- visible only at the first import, after the whole build.
_BUILTINS = frozenset(dir(builtins))


class ExecutionError(RuntimeError):
    """Raised when the build cannot continue."""


# ══════════════════════════════════════════════════════════════════════
#  Extraction: a reply becomes a file
# ══════════════════════════════════════════════════════════════════════

_FENCE = re.compile(
    r"^[ \t]*```[ \t]*([A-Za-z0-9_+-]*)[ \t]*\n(.*?)(?:^[ \t]*```[ \t]*$|\Z)",
    re.DOTALL | re.MULTILINE)

# What the first line of a real file of this type looks like. Anything above
# the first match is the model talking about the file rather than writing it.
_STARTERS = {
    ".py": (r"#!", r"#", r'"""', r"'''", r"from\s", r"import\s", r"class\s",
            r"def\s", r"@\w", r"__\w"),
    ".pyi": (r"from\s", r"import\s", r"class\s", r"def\s"),
    ".js": (r"//", r"/\*", r"import\s", r"export\s", r"const\s", r"let\s",
            r"var\s", r"function\s", r"class\s", r'["\']use '),
    ".jsx": (r"//", r"/\*", r"import\s", r"export\s", r"const\s", r"let\s",
             r"var\s", r"function\s", r"class\s", r'["\']use '),
    ".json": (r"\{", r"\["),
    ".html": (r"<!doctype", r"<!DOCTYPE", r"<html", r"<\?xml", r"<!--"),
    ".css": (r"/\*", r"@import", r"@media", r"@charset", r":root",
             r"[.#\[a-zA-Z*]"),
    ".sql": (r"--", r"/\*", r"CREATE\s", r"INSERT\s", r"ALTER\s", r"DROP\s",
             r"PRAGMA\s", r"BEGIN\s", r"WITH\s"),
    ".txt": (r"[A-Za-z][A-Za-z0-9._-]*\s*(==|>=|<=|~=|$)",),
}

# Openers that mean the line is prose, whatever else is on it. Kept short and
# unambiguous: a wrong match here deletes a line of a real file.
_PROSE = re.compile(
    r"^\s*(?:here('s| is)\b|i'?ll\b|i'?ve\b|let me\b|this (file|is|code)\b"
    r"|the (file|code|following)\b|note that\b|sure[,!.]|certainly[,!.]"
    r"|below is\b|now,?\s|first,?\s|اینجا|"
    r"این فایل)",
    re.IGNORECASE)

# How far back to walk when trailing prose has broken a parse. Deeper than any
# sign-off a model writes, shallower than deleting real code.
_TRIM_LIMIT = 30


def _fenced_blocks(text: str) -> list[tuple[str, str]]:
    """Every ```fenced``` block, as (language, body)."""
    return [(m.group(1).lower(), m.group(2)) for m in _FENCE.finditer(text)]


def _looks_like(ext: str, line: str) -> bool:
    starters = _STARTERS.get(ext)
    if not starters:
        return True
    return any(re.match(pattern, line) for pattern in starters)


def _cut_preamble(text: str, ext: str) -> str:
    """Drop everything above the first line that could open this file type."""
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        if _looks_like(ext, line) and not _PROSE.match(line):
            return "\n".join(lines[index:])
    return text


def _parse_error(ext: str, text: str) -> str:
    """
    Why this text is not a valid file of this type, or "" if it is.

    Only the two types with a parser in the standard library are checked. That
    is not a limitation worth apologising for: `.py` and `.json` are thirty of
    the files in a build, and a real parser beats any pattern that could be
    written here.
    """
    if ext in (".py", ".pyi"):
        try:
            ast.parse(text)
        except SyntaxError as exc:
            return f"line {exc.lineno}: {exc.msg}"
        except ValueError as exc:  # embedded nulls, absurd nesting
            return str(exc)
        return ""
    if ext == ".json":
        try:
            json.loads(text)
        except json.JSONDecodeError as exc:
            return f"line {exc.lineno}: {exc.msg}"
        return ""
    return ""


def _trim_until_parses(text: str, ext: str) -> str:
    """
    Walk the last lines off until the file parses.

    Trailing prose -- "That completes the service layer." -- is a syntax error
    at the end of an otherwise perfect file. Rather than guess which trailing
    lines are English, hand the question to the language's own parser: the
    longest prefix that parses is the file.
    """
    if not _parse_error(ext, text):
        return text
    lines = text.split("\n")
    for back in range(1, min(_TRIM_LIMIT, len(lines)) + 1):
        candidate = "\n".join(lines[:-back]).rstrip()
        if candidate and not _parse_error(ext, candidate):
            return candidate
    return text


def extract_code(reply: str, target_file: str) -> str:
    """
    Cut a model reply down to the one file it was asked for.

    Order matters. A fence is the strongest signal there is, so it wins outright
    -- but only the largest one, because a reply that explains itself often
    quotes a two-line snippet before writing the file. With no fence, the file
    type decides where the code starts, and for the types with a parser, where
    it ends.
    """
    if not reply:
        return ""
    ext = os.path.splitext(target_file)[1].lower()

    blocks = _fenced_blocks(reply)
    if blocks:
        # Prefer a block whose language tag matches the file; several models
        # label the file `python` and a shell snippet `bash` in the same reply.
        want = {".py": {"python", "py"}, ".jsx": {"jsx", "javascript", "js"},
                ".js": {"javascript", "js"}, ".json": {"json"},
                ".html": {"html"}, ".css": {"css"}, ".sql": {"sql"},
                ".md": {"markdown", "md"}, ".txt": {"text", "txt", ""}}.get(ext)
        tagged = [b for b in blocks if want and b[0] in want]
        chosen = max(tagged or blocks, key=lambda b: len(b[1]))
        body = chosen[1]
    else:
        body = _cut_preamble(reply, ext)

    body = body.strip("\n").rstrip() + "\n"
    body = _trim_until_parses(body, ext)
    return body.rstrip() + "\n" if body.strip() else ""


# ══════════════════════════════════════════════════════════════════════
#  Checking: what a file has to contain
# ══════════════════════════════════════════════════════════════════════

def check_file(instruction: dict, code: str, target_file: str
               ) -> tuple[list[str], list[str]]:
    """
    Everything wrong with this file that can be found without spending a call,
    split into what is fatal and what is merely suspect.

    Fatal means there is no file here: an empty reply, or text that the
    language's own parser rejects. Writing that to disk is worse than not
    writing it, because the build then carries a syntax error that only
    surfaces at `pip install` -- sixty calls later.

    Suspect means the file is real but did not contain something the profile
    said it would: a Flask factory without `create_app`, a Vite config that
    never mentions a proxy. Those are worth recording and worth one retry, and
    not worth throwing the file away over -- the assertion list is a heuristic,
    and a false positive that halted the build would be expensive to be wrong
    about.
    """
    if not code.strip():
        return ["the reply contained no file"], []

    fatal: list[str] = []
    ext = os.path.splitext(target_file)[1].lower()
    broken = _parse_error(ext, code)
    if broken:
        fatal.append(f"the file does not parse ({broken})")
    else:
        # A file that decorates with a name it never defines parses perfectly
        # and is still not a file. This is exactly how `routes/admin_crud.py`
        # shipped as `@admin_crud_bp.route(...)` with no `admin_crud_bp =
        # Blueprint(...)` above it: valid Python, an immediate NameError on
        # import, and every static assertion satisfied because the asserted
        # substring appeared inside the decorator. Fatal, not suspect -- there
        # is no sense in which this file works.
        for name in _undefined_decorators(ext, code):
            fatal.append(f"decorates with `{name}` but never defines it")

    soft: list[str] = []
    test = instruction.get("test") or {}
    if test.get("kind") == "static":
        missing = [a for a in test.get("assertions") or [] if a and a not in code]
        if missing:
            soft.append("missing: " + ", ".join(f"`{m}`" for m in missing))
    return fatal, soft


def _module_level_binds(tree) -> set[str]:
    """
    Names bound at module scope, where import-time execution lives.

    Imports, assignments, def/class and `global` all count -- but only at
    module level: a name bound inside a function body does not exist at
    import time, and trusting it let `@app.route` pass on a file whose
    `app = Flask(...)` lived inside `create_app` -- the same NameError in a
    new costume. Module-level `if/try/with` blocks do count (they run on
    import), and a `global x` declared inside a function still binds `x` at
    module scope, so those are collected from the function's body too.

    A star-import can bind anything; the caller sees the `"*"` marker and
    stays conservative.
    """
    bound: set[str] = set()

    def visit(node) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef,
                                  ast.ClassDef, ast.Lambda)):
                # Function/class bodies never execute at import -- except a
                # `global` declaration, which names a module-scope binding.
                for sub in ast.walk(child):
                    if isinstance(sub, ast.Global):
                        bound.update(sub.names)
                continue
            if isinstance(child, (ast.Import, ast.ImportFrom)):
                for alias in child.names:
                    if alias.name == "*":
                        bound.add("*")
                    else:
                        bound.add(alias.asname or alias.name.split(".")[0])
            elif isinstance(child, ast.Assign):
                for target in child.targets:
                    if isinstance(target, ast.Name):
                        bound.add(target.id)
                    elif isinstance(target, (ast.Tuple, ast.List)):
                        for elt in ast.walk(target):
                            if isinstance(elt, ast.Name):
                                bound.add(elt.id)
            elif isinstance(child, ast.AnnAssign) \
                    and isinstance(child.target, ast.Name):
                bound.add(child.target.id)
            elif isinstance(child, ast.For) \
                    and isinstance(child.target, ast.Name):
                bound.add(child.target.id)
            elif isinstance(child, ast.Global):
                bound.update(child.names)
            elif isinstance(child, ast.NamedExpr) \
                    and isinstance(child.target, ast.Name):
                bound.add(child.target.id)
            visit(child)

    visit(tree)
    return bound


def _undefined_decorators(ext: str, code: str) -> list[str]:
    """
    Module-level decorator roots the file never binds at module level.

    Only names used as `@root.attr(...)` or `@root(...)` on a top-level def
    are considered, and a root counts as bound only by a module-scope import,
    assignment, def, class, or `global` -- see `_module_level_binds`. Anything
    less conservative would start rejecting real files over builtins and
    star-imports; anything more (counting function-scope binds) is what let
    the in-factory `app` decorate at module level and die on first import.
    """
    if ext not in (".py", ".pyi"):
        return []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []

    bound = _module_level_binds(tree)
    if "*" in bound:
        return []  # a star-import can bind anything; do not guess

    missing: list[str] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for decorator in node.decorator_list:
            root = decorator
            while isinstance(root, (ast.Call, ast.Attribute)):
                root = root.func if isinstance(root, ast.Call) else root.value
            if isinstance(root, ast.Name) and root.id not in bound:
                if root.id not in missing:
                    missing.append(root.id)
    return missing


_CORRECTION = """

# Correction — read this before replying again
Your previous reply was rejected for this reason:
{reasons}

Return the complete contents of `{target}` again, corrected, and nothing else:
no explanation, no markdown fences, no commentary after the file."""


def _severity(checked: tuple[list[str], list[str]]) -> int:
    """
    How bad a check result is, so two attempts can be compared.

    2 no file, 1 a file with something missing, 0 clean. Comparing rather than
    taking the later reply matters: a retry that comes back empty must not
    replace a first attempt that was merely imperfect.
    """
    fatal, soft = checked
    if fatal:
        return 2
    return 1 if soft else 0


# ══════════════════════════════════════════════════════════════════════
#  The executor
# ══════════════════════════════════════════════════════════════════════

class Executor:
    """
    Runs one compiled program into one project directory.

    `ask` is injected rather than imported so the whole loop can be exercised
    against a stub: a test drives every instruction in the program and writes a real
    project tree without spending a call.
    """

    def __init__(self, project, *, ask=None, job=None, editor=None,
                 blueprint: dict | None = None, program: dict | None = None):
        self.project = project
        self.ask = ask or lib.ask_ai
        self.job = job
        self.editor = editor or Editor(str(project.src))
        self.blueprint = blueprint if blueprint is not None else self._load(
            project.blueprint_path, "blueprint")
        self.program = program if program is not None else self._load(
            project.program_path, "program")
        self.profile = profiles.get(
            (self.program.get("target") or {}).get("profile") or profiles.DEFAULT)
        self.artifacts: dict[str, str] = {}

    # ===== loading =====

    @staticmethod
    def _load(path, what: str) -> dict:
        data = projects.read_json(path)
        if not isinstance(data, dict):
            raise ExecutionError(f"no usable {what} at {path}")
        return data

    def _save(self) -> None:
        projects.write_json(self.project.program_path, self.program)

    # ===== progress =====

    def _log(self, line: str) -> None:
        if self.job is not None:
            self.job.log(line)

    def _step(self, line: str) -> None:
        if self.job is not None:
            self.job.step(line)

    # ===== artifacts =====

    def _remember(self, instruction: dict, code: str) -> None:
        """
        File a produced file under every address that names it.

        An instruction writes two kinds of address for one file:
        `fs:backend/models/post.py` and `ram:model.Post`. The assembler looks
        up whichever the reading instruction asked for, so both have to point
        at the same text or a consumer gets the declaration back after the
        definition already exists.
        """
        for address in instruction.get("writes") or []:
            if address.startswith("ram:"):
                head = address.split(":", 1)[1].split(".", 1)[0]
                if head in ("checkpoint", "verified"):
                    continue  # ordering only; there is no file behind these
            self.artifacts[address] = code

    def _reload_artifacts(self) -> None:
        """Rebuild the artifact store for a resumed build, from disk."""
        for instruction in self.program.get("instructions") or []:
            if instruction.get("status") not in (DONE, FLAWED):
                continue
            path = _target_of(instruction)
            if not path:
                continue
            existing = self.editor.read_or_none(path)
            if existing is not None:
                self._remember(instruction, existing)

    # ===== the loop =====

    def _rearm_stuck_instructions(self) -> int:
        """
        Give every stuck instruction a fresh attempt budget for this build.

        MAX_ATTEMPTS bounds what ONE build spends on a file that will not
        produce. It used to be a life sentence: a provider that flapped
        mid-build -- a 503 inside an EMIT, a gate failure on a half-written
        reply -- left `failed` on the instruction forever, every later build
        skipped it, and the project shipped with the hole. The only way out
        was hand-editing program.json, which is the opposite of an agent
        that repairs itself.

        The build is the retry: each new run re-arms the stuck instructions
        (FAILED and FLAWED alike) once, so a recovered provider heals the
        project without a human. Within this build nothing changes -- the
        cap still applies, a stuck file costs at most one attempt here.
        """
        count = 0
        for instruction in self.program.get("instructions") or []:
            if (instruction.get("status") in (FAILED, FLAWED)
                    and (instruction.get("attempts") or 0) >= MAX_ATTEMPTS):
                instruction["attempts"] = 0
                count += 1
        return count

    def run(self) -> dict:
        """
        Execute every unfinished instruction and report what happened.

        Returns a summary rather than raising on a flawed file: one missing
        substring is not a reason to throw away sixty files that are fine. It
        does stop at a checkpoint whose section produced nothing for a file,
        because everything after that point would be built on a hole.
        """
        instructions = self.program.get("instructions") or []
        if not instructions:
            raise ExecutionError("the program has no instructions")

        # `_reload_artifacts` only reads statuses off the same list, so one
        # fetch serves both the emptiness gate and the loop below.
        self._reload_artifacts()
        # RUN-REARM-009: a new build is a new chance. Stuck instructions get
        # their budget back before the loop can skip them.
        rearmed = self._rearm_stuck_instructions()
        if rearmed:
            self._log(f"  ~ {rearmed} stuck instruction(s) re-armed for "
                      f"this build (one fresh attempt each)")
            self._save()
        # CMP-UI-001: the frozen primitives package is engine-authored
        # bootstrap output. It exists BEFORE the first model call, so the
        # first page that imports Button finds the real file on disk.
        self._materialize_ui_package()
        total = len(instructions)
        remaining = [i for i in instructions if i.get("status") != DONE]
        if self.job is not None:
            self.job.plan(total)
            # Start the progress bar from the absolute number of already-done
            # instructions, so a resumed build shows "31/81" rather than "0/50".
            done_before = total - len(remaining)
            if done_before:
                self.job.at(done_before, f"resumed at {done_before}/{total}")
        self._log(f"{len(instructions)} instructions, {len(remaining)} to run")

        # SELF-HEAL rollback: the pre-run content of every file any
        # instruction can touch. An aborted run (the provider died after
        # every endpoint's retries) restores the files its not-DONE
        # instructions wrote, so the tree on disk matches program.json and
        # the next build resumes from a consistent state instead of on top
        # of suspect wreckage -- the exact shape the owner's failed bundle
        # shipped in.
        prestate: dict[str, str | None] = {}
        for instruction in instructions:
            path = _target_of(instruction)
            if path and path not in prestate:
                prestate[path] = self.editor.read_or_none(path)

        halted = ""
        try:
            halted = self._run_loop(instructions)
        except lib.AIError:
            restored = self._rollback_aborted_run(prestate)
            if restored:
                self._log(f"  ↩ rolled back {restored} file(s) the aborted "
                          f"run had written")
            self._save()
            raise
        return self.report(halted)

    def _run_loop(self, instructions: list) -> str:
        """The instruction walk proper; `run()` wraps it in rollback."""
        halted = ""
        for instruction in instructions:
            if instruction.get("status") == DONE:
                continue
            # A file that has already failed (or landed flawed) MAX_ATTEMPTS
            # times across resumes is not paid for again: the failure is
            # recorded and the section's checkpoint keeps stopping the build
            # on the hole. Spending more calls on the same prompt is how a
            # build bleeds quota at one checkpoint.
            if (instruction.get("status") in (FAILED, FLAWED)
                    and (instruction.get("attempts") or 0) >= MAX_ATTEMPTS):
                self._log(f"  = {instruction['label']}: failed "
                          f"{MAX_ATTEMPTS} times, not attempting again")
                continue
            if self.job is not None and self.job.stopping:
                self._log("stopped on request")
                break

            self._step(f"{instruction['addr']:>3} {instruction['op']} "
                       f"{instruction['label']}")
            halted = ""
            # SELF-HEAL: bracket the attempt with an editor savepoint. One
            # instruction is not one file -- a split EMIT writes a file and
            # extends it, REGISTER_ROUTE edits a factory -- so when the
            # attempt dies, whatever it managed to write is rolled back as a
            # unit. The tree on disk then always matches program.json: a
            # failed instruction leaves no file behind for consumers to
            # import, which is exactly how the owner's bundle ended up with
            # an unbootable backend and empty controllers.
            mark = self.editor.mark()
            try:
                halted = self._execute(instruction)
            except EditorError as exc:
                instruction["status"] = FAILED
                instruction["note"] = str(exc)
                self._log(f"  ! {exc}")
                self._revert(mark)
            except lib.AIError:
                # Transport is already retried inside `ask_ai` -- and since
                # SELF-HEAL failover, across every configured endpoint.
                # Reaching here means every candidate is out, not that this
                # instruction is bad. The rollback + save in `run()` is what
                # makes the next attempt resume from a consistent tree.
                raise
            self._save()
            if halted:
                self._log(f"halted: {halted}")
                break
        return halted

    def _rollback_aborted_run(self, prestate: dict) -> int:
        """
        Undo what THIS aborted run wrote, and only that.

        A file backed by a DONE instruction is finished work and stays --
        that is what makes a post-recovery resume cheap. A file whose
        instruction ended FAILED or FLAWED is suspect by definition: it
        goes back to its pre-run content (deleted if the file did not exist
        before the run) and the instruction loses its status, so the next
        build re-executes it from a tree that matches program.json.
        """
        restored = 0
        for instruction in self.program.get("instructions") or []:
            if instruction.get("status") == DONE:
                continue
            path = _target_of(instruction)
            if not path or path not in prestate:
                continue
            before = prestate[path]
            current = self.editor.read_or_none(path)
            if current == before:
                continue  # this run never changed it
            try:
                if before is None:
                    if self.editor.exists(path):
                        self.editor.delete(path)
                else:
                    if self.editor.exists(path):
                        self.editor.overwrite(path, before)
                    else:
                        self.editor.create(path, before)
                instruction.pop("status", None)
                restored += 1
                self._log(f"  ↩ {path}: restored to pre-build state")
            except EditorError as exc:
                # A rollback that cannot write leaves the honest trace it
                # can: the instruction keeps its failure status and the
                # note says the tree is suspect.
                instruction["note"] = f"rollback failed: {exc}"
                self._log(f"  ! rollback of {path} failed: {exc}")
        return restored

    def _revert(self, mark: int) -> None:
        """Undo the partial writes of a dying attempt (SELF-HEAL).

        Best effort by design: the failure that got us here must reach the
        caller, and a rollback that cannot complete (a pruned backup) is
        logged, never allowed to mask the original error or to half-undo.
        `revert_to` is instruction-granular, so a rollback never touches
        what earlier, finished instructions wrote."""
        try:
            undone = self.editor.revert_to(mark)
        except EditorError as exc:
            self._log(f"  ! rollback itself failed: {exc}")
            return
        if undone:
            self._log("  ↩ rolled back " + ", ".join(undone))

    def _execute(self, instruction: dict) -> str:
        """Run one instruction. Returns a halt reason, or "" to continue."""
        op = instruction["op"]
        if op == "CHECKPOINT":
            return self._checkpoint(instruction)
        if op == "VERIFY":
            self._verify(instruction)
            return ""
        self._emit(instruction)
        return ""

    # ===== opcodes =====

    def _prompt_for(self, instruction: dict):
        return assemble(instruction, self.blueprint, self.program,
                        artifacts=self.artifacts, profile=self.profile)

    def _budget(self, instruction: dict) -> int:
        """
        Room for the reply.

        Three times the compiler's estimate: a model that reasons out loud
        spends tokens before the first line of the file, and a file cut off at
        the last brace costs a whole extra call to notice.
        """
        return min(8000, max(1500, int(instruction.get("est_tokens") or 0) * 3))

    def _emit(self, instruction: dict) -> None:
        prompt = self._prompt_for(instruction)
        target = prompt.target_file
        if not target:
            instruction["status"] = SKIPPED
            instruction["note"] = "no file to write"
            return

        # Feedback from an earlier attempt: the import-graph gate at a
        # checkpoint, or a fatal retry, left a note on the instruction.
        # Without it, a resumed build asks the model to write the same
        # broken file again and the checkpoint halts forever.
        # (Built by hand: Prompt overrides `__len__` to mean text length,
        # which breaks namedtuple._replace.)
        note = instruction.get("note")
        had_note = bool(note)
        original_user = prompt.user
        if note:
            correction = _CORRECTION.format(reasons=f"- {note}", target=target)
            prompt = Prompt(
                prompt.addr, prompt.op, prompt.label, prompt.target_file,
                prompt.system, prompt.user + correction,
                prompt.est_tokens + max(1, len(correction) // 4))

        budget = self._budget(instruction)
        reply = self.ask(prompt.user, system=prompt.system, max_tokens=budget)
        code = extract_code(reply, target)
        fatal, soft = check_file(instruction, code, target)

        if fatal or soft:
            self._log(f"  retrying {target}: {'; '.join(fatal + soft)}")
            # One correction block, rebuilt from the untouched prompt: when
            # the instruction already carried a gate note, prompt.user held
            # a correction and appending another doubled it in the reply.
            retry = original_user + _CORRECTION.format(
                reasons="\n".join(f"- {p}" for p in fatal + soft), target=target)
            reply = self.ask(retry, system=prompt.system, max_tokens=budget)
            second = extract_code(reply, target)
            again = check_file(instruction, second, target)
            # Keep the better of the two rather than the later one: a retry
            # that comes back worse should not overwrite a near miss.
            if _severity(again) < _severity((fatal, soft)):
                code, (fatal, soft) = second, again

        if fatal:
            instruction["attempts"] = instruction.get("attempts", 0) + 1
            instruction["status"] = FAILED
            instruction["note"] = "; ".join(fatal)
            self._note_todo(instruction["section"], instruction["label"], fatal)
            self._log(f"  ! {target}: {fatal[0]}")
            return

        self._write(instruction, target, code)
        self._remember(instruction, self.editor.read(target))

        if soft:
            instruction["attempts"] = instruction.get("attempts", 0) + 1
            instruction["status"] = FLAWED
            instruction["note"] = "; ".join(soft)
            self._note_todo(instruction["section"], instruction["label"], soft)
            self._log(f"  ~ {target} ({len(code)} bytes, {soft[0]})")
        else:
            instruction["status"] = DONE
            instruction.pop("note", None)
            # Do not pop attempts if this retry was driven by a gate/feedback note.
            # The gate will re-check and may increment attempts again; popping here
            # would reset the counter and allow infinite retries.
            if not had_note:
                instruction.pop("attempts", None)
            self._log(f"  + {target} ({len(code)} bytes)")

    def _write(self, instruction: dict, target: str, code: str) -> None:
        """
        Put the file on disk with the verb the opcode means.

        EXTEND is rendered two ways by the assembler, and the two want opposite
        calls: given the file so far, the model returns the whole file and this
        overwrites; given nothing, it returns only the new part and this
        appends. `artifacts` is what tells them apart, so the executor asks the
        same question the assembler did rather than guessing.
        """
        if instruction["op"] == "EXTEND" and self.editor.exists(target):
            if self.artifacts.get(f"fs:{target}"):
                self.editor.overwrite(target, code)
            else:
                self.editor.extend(target, code)
            return
        if self.editor.exists(target):
            # A retried or resumed instruction. `create` refuses this on
            # purpose, and it is right to: it means the file was written by an
            # attempt that did not get as far as recording itself.
            self._log(f"  . replacing an earlier attempt at {target}")
            self.editor.overwrite(target, code)
            return
        self.editor.create(target, code)

    def _verify(self, instruction: dict) -> None:
        """An audit: no file, one JSON report, straight into the todo list."""
        prompt = self._prompt_for(instruction)
        reply = self.ask(prompt.user, system=prompt.system,
                         max_tokens=self._budget(instruction))
        report = lib.extract_json(reply, want="object")
        check = (instruction.get("operands") or {}).get("check") or \
            instruction["label"]

        if not isinstance(report, dict):
            # Same accounting as every other failure path: an unreadable
            # audit reply is an attempt, otherwise this one instruction
            # burns a fresh call on every resume, forever past the
            # MAX_ATTEMPTS cap the rest of the loop obeys.
            instruction["attempts"] = instruction.get("attempts", 0) + 1
            instruction["status"] = FLAWED
            instruction["note"] = "the audit did not return JSON"
            self._log(f"  ? {check}: unreadable reply")
            return

        findings = [f for f in (report.get("findings") or [])
                    if isinstance(f, dict)]
        self._record_audit(check, instruction["section"], findings)
        instruction["status"] = DONE
        instruction.pop("note", None)
        self._log(f"  = {check}: "
                  + (f"{len(findings)} finding(s)" if findings else "clean"))

    def _project_pkg(self) -> str:
        """
        The generated project's Python package root, from the compiler's plan.

        The most common first component among the `fs:` paths that end in
        `.py` ("backend" in this profile). Deriving the root from each file's
        own directory instead left every *root* file -- `app.py`, `wsgi.py`,
        `serve.py` -- with an empty package, and an empty package matched
        nothing, so a root file importing a module the project never wrote
        skipped the absolute gate entirely.
        """
        counts: dict[str, int] = {}
        for instruction in self.program.get("instructions") or []:
            target = _target_of(instruction)
            if target.endswith(".py") and "/" in target:
                head = target.split("/", 1)[0]
                counts[head] = counts.get(head, 0) + 1
        return max(counts, key=counts.get) if counts else ""

    def _checkpoint(self, instruction: dict) -> str:
        """
        The barrier at the end of a section.

        The assembler skips these deliberately -- there is no question here for
        a model. The question is for the executor: is what this section
        produced fit to build eighteen more instructions on top of?

        A file that is merely suspect does not stop the build; it is already
        recorded, and stopping would throw away every good file for one missing
        substring. A file that was never written does stop it, because
        everything downstream would import a hole.
        """
        section = (instruction.get("operands") or {}).get("section") \
            or instruction["section"]
        section_work = [i for i in self.program.get("instructions") or []
                        if i.get("section") == section and i["op"] != "CHECKPOINT"]

        # The import-graph gate, before the barrier decides. Every .py this
        # section wrote is scanned for imports of local modules that do not
        # exist -- the `m_` bug class -- and, when the module exists, for
        # imported names it does not define. It costs nothing, and finding
        # it here beats finding it at pip install, sixty calls later.
        pkg = self._project_pkg()
        for i in section_work:
            path = _target_of(i)
            if not path or not path.endswith(".py"):
                continue
            content = self.editor.read_or_none(path)
            if content is None:
                continue
            missing = _missing_local_imports(path, content, self.editor, pkg)
            missing_names = _missing_local_names(
                path, content, self.editor, pkg)
            # The class B gate: a module-level load of a name nothing binds.
            module_ghosts = _undefined_module_names(path, content)
            combine = missing + missing_names + module_ghosts
            if combine:
                # Increment attempts when flipping from DONE (new attempt),
                # or when re-checking a file that previously failed the gate
                # (each resume is a new attempt). Do not increment when
                # flipping from FLAWED, as that attempt was already counted.
                was_done = i.get("status") == DONE
                was_gate_failed = (i.get("status") == FAILED and
                                   i.get("note", "").startswith("imports a module or name"))
                if was_done or was_gate_failed:
                    i["attempts"] = i.get("attempts", 0) + 1
                i["status"] = FAILED
                i["note"] = ("imports a module or name this project does "
                             "not have: " + ", ".join(combine))
                self._log(f"  ! {path}: {i['note']}")

        # The ui gate (CMP-UI-001): same accounting, the .jsx twin. Every
        # import from the frozen primitives package must resolve against
        # the engine-authored files on disk.
        self._ui_import_gate(section_work)

        broken = [i["label"] for i in section_work
                  if i.get("status") == FAILED and i.get("attempts", 0) < MAX_ATTEMPTS]
        permanently_broken = [i["label"] for i in section_work
                              if i.get("status") == FAILED and i.get("attempts", 0) >= MAX_ATTEMPTS]
        suspect = [i["label"] for i in section_work if i.get("status") == FLAWED
                   and i.get("attempts", 0) < MAX_ATTEMPTS]

        # If there are permanently broken files, keep checkpoint FAILED so it
        # runs again on resume (to increment attempt counters for logging).
        # Only mark DONE when there are no failed files at all.
        if broken or permanently_broken:
            instruction["status"] = FAILED
        else:
            instruction["status"] = DONE

        if permanently_broken:
            self._log(f"  | {section}: {len(permanently_broken)} file(s) failed "
                      f"{MAX_ATTEMPTS}+ times, passing over")
        if suspect:
            self._log(f"  | {section}: {len(suspect)} file(s) to revisit")
        if broken:
            instruction["note"] = "missing: " + ", ".join(broken)
            return (f"the {section} section did not produce "
                    f"{len(broken)} of its files: {', '.join(broken)}")
        self._log(f"  | {section} complete")
        return ""

    # ===== the ui package gate and bootstrap (CMP-UI-001) =====

    def _ui_import_gate(self, section_work: list[dict]) -> None:
        """
        The .jsx twin of the import-graph gate: every import from the
        frozen ui package must resolve against the engine-authored files
        on disk. A miss flips the writing instruction to FAILED with the
        same attempt accounting as the Python gate.
        """
        for i in section_work:
            path = _target_of(i)
            if not path or not path.endswith(".jsx"):
                continue
            content = self.editor.read_or_none(path)
            if content is None:
                continue
            missing = _missing_ui_imports(path, content, self.editor)
            if not missing:
                continue
            was_done = i.get("status") == DONE
            was_gate_failed = (i.get("status") == FAILED and
                               i.get("note", "").startswith(
                                   "imports ui primitives"))
            if was_done or was_gate_failed:
                i["attempts"] = i.get("attempts", 0) + 1
            i["status"] = FAILED
            i["note"] = ("imports ui primitives this package does not "
                         "ship: " + ", ".join(missing))
            self._log(f"  ! {path}: {i['note']}")

    def _materialize_ui_package(self) -> int:
        """
        Write the engine-authored primitives package before any instruction
        runs (CMP-UI-001). Idempotent and resume-safe: an existing file is
        never rewritten, so a resumed build pays nothing and a finished tree
        is left exactly as it was. Profiles without a ui package are a no-op.
        """
        producer = getattr(self.profile, "ui_primitive_sources", None)
        if producer is None:
            return 0
        written = 0
        for path, content in producer().items():
            if self.editor.exists(path):
                continue
            self.editor.create(path, content)
            written += 1
        if written:
            self._log(f"  ui package: {written} engine-authored file(s) "
                      f"written before the first instruction")
        return written

    # ===== the todo ledger =====

    def _todo(self) -> list:
        todo = self.program.setdefault("todo", [])
        if not isinstance(todo, list):
            todo = self.program["todo"] = []
        return todo

    def _record_audit(self, check: str, section: str, findings: list) -> None:
        """Fold an audit's findings into the entry the compiler left open."""
        for entry in self._todo():
            if isinstance(entry, dict) and entry.get("check") == check:
                entry["findings"] = findings
                entry["status"] = "open" if findings else "clear"
                return
        self._todo().append({"check": check, "section": section,
                             "status": "open" if findings else "clear",
                             "findings": findings})

    def _note_todo(self, section: str, label: str, problems: list) -> None:
        """A file that was written but did not satisfy its own checks."""
        self._todo().append({
            "check": label, "section": section, "status": "open",
            "findings": [{"severity": "warning", "where": label, "what": p,
                          "fix": "regenerate this file"} for p in problems],
        })

    # ===== reporting =====

    def report(self, halted: str = "") -> dict:
        instructions = self.program.get("instructions") or []
        counts: dict[str, int] = {}
        for instruction in instructions:
            state = instruction.get("status") or PENDING
            counts[state] = counts.get(state, 0) + 1
        open_todo = [t for t in self._todo()
                     if isinstance(t, dict) and t.get("status") == "open"]
        return {
            "total": len(instructions),
            "counts": counts,
            "done": counts.get(DONE, 0),
            "flawed": counts.get(FLAWED, 0),
            "failed": counts.get(FAILED, 0),
            "pending": counts.get(PENDING, 0),
            "halted": halted,
            "complete": not halted and counts.get(PENDING, 0) == 0
            and counts.get(FAILED, 0) == 0,
            "files": self.editor.files(),
            "todo": open_todo,
        }


def _target_of(instruction: dict) -> str:
    """The one file an instruction writes, or "" for the ones that write none."""
    return next((w[3:] for w in instruction.get("writes") or []
                 if w.startswith("fs:")), "")


# CMP-UI-001: an ES import whose specifier ends in a `ui/<Name>` segment --
# `from '../ui/Button'`, `from '../../ui/Modal'`, `from 'src/ui/Card'`. The
# ui package is engine-authored, so every one of these resolves or nothing
# does; the checkpoint refuses to build a section on a primitive hole.
_UI_IMPORT = re.compile(
    r"from\s+['\"](?:[\w./-]*/)?ui/([A-Za-z][\w-]*)['\"]", re.MULTILINE)
# The barrel: `from '../ui'` or `from '../ui/index.js'`.
_UI_BARREL = re.compile(
    r"from\s+['\"][\w./-]*/ui(?:\.js)?['\"]", re.MULTILINE)


def _missing_ui_imports(relative: str, content: str, editor) -> list[str]:
    """
    ui-package primitives a .jsx imports that the package does not ship.

    The sibling of the Python ghost-module gate, for the exact bug class
    CMP-UI-001 shipped with: the contract promised frontend/src/ui and
    nothing was there. Costs nothing, and finding it at the frontend
    checkpoint beats finding it at `npm run build`.
    """
    del relative  # the package lives at one fixed root; the caller's depth
    #              only shows up in the specifier, which the regex eats.
    missing: list[str] = []
    seen: set[str] = set()
    for name in _UI_IMPORT.findall(content):
        if name in seen:
            continue
        seen.add(name)
        if not editor.exists(f"frontend/src/ui/{name}.jsx"):
            missing.append(f"ui/{name}")
    if _UI_BARREL.search(content) and not editor.exists(
            "frontend/src/ui/index.js"):
        missing.append("ui/index.js")
    return missing


_RELATIVE_IMPORT = re.compile(
    r"^\s*from\s+(\.+)([\w.]*)\s+import\s+(.+?)\s*$", re.MULTILINE)
_ABSOLUTE_IMPORT = re.compile(
    r"^\s*from\s+([a-zA-Z_][\w.]*)\s+import\s+(.+?)\s*$", re.MULTILINE)
# Plain `import x.y` -- the form the first gates never looked at, so
# `import backend.services.ghost` sailed through every check to pip install.
_PLAIN_IMPORT = re.compile(
    r"^\s*import\s+([a-zA-Z_][\w.]*(?:\.\w+)+)\s*(?:as\s+\w+)?\s*$",
    re.MULTILINE)


def _missing_local_imports(relative: str, content: str, editor,
                          project_pkg: str) -> list[str]:
    """
    Local modules a file imports that no file on disk provides.

    This is the failure that shipped: a registry importing `m_admin_crud`
    when the file on disk is `admin_crud.py`. It parses, it satisfies every
    substring assertion, and it raises on the first import -- sixty calls
    after the file was written. Relative imports are local by definition, so
    each one can be checked against the tree for nothing, at the checkpoint
    where the section's files are all on disk.

    `project_pkg` is the generated project's package root, derived from the
    compiler's planned writes. Deriving it from the importing file's own
    directory instead made every *root* file (no directory, no package)
    skip the absolute gate entirely -- the same blind spot the plain-import
    form had.
    """
    missing: list[str] = []
    package = os.path.dirname(relative)  # "" for a root file, POSIX form
    for match in _RELATIVE_IMPORT.finditer(content):
        dots = len(match.group(1))
        module = match.group(2)
        names = match.group(3)
        base = package
        for _ in range(dots - 1):
            base = os.path.dirname(base) if base else ""
        targets: list[str] = []
        if module:
            targets.append(module.replace(".", "/") if not base
                           else os.path.join(base, module.replace(".", "/")))
        else:
            for name in (n.split(" as ")[0].strip() for n in names.split(",")):
                if name:
                    targets.append(name.replace(".", "/") if not base
                                   else os.path.join(base, name.replace(".", "/")))
        for target in targets:
            if (not editor.exists(target + ".py")
                    and not editor.exists(target + "/__init__.py")):
                missing.append(target)
    # Absolute imports of the project's own package: a route importing
    # `from backend.dto import X` when no `backend/dto/` exists is the same
    # failure as the relative `m_` bug -- the model invented a module.
    for match in _ABSOLUTE_IMPORT.finditer(content):
        dotted = match.group(1)
        if dotted.split(".", 1)[0] != project_pkg:
            continue  # stdlib or third-party, or not this project's package
        module = dotted.replace(".", "/")
        if (not editor.exists(module + ".py")
                and not editor.exists(module + "/__init__.py")):
            missing.append(module)
    # Plain `import x.y.z` lines: same gate, the form nobody scanned.
    for match in _PLAIN_IMPORT.finditer(content):
        dotted = match.group(1)
        if dotted.split(".", 1)[0] != project_pkg:
            continue
        module = dotted.replace(".", "/")
        if (not editor.exists(module + ".py")
                and not editor.exists(module + "/__init__.py")):
            missing.append(module)
    return missing


def _defined_names(source: str) -> set[str]:
    """Top-level names a module defines: classes, functions, imports and
    module-level assignments (a re-export, or `db = SQLAlchemy()`)."""
    names: set[str] = set()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return names
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif isinstance(node, (ast.ImportFrom, ast.Import)):
            for alias in node.names:
                names.add(alias.asname or alias.name.split(".")[0])
    return names


def _module_target(module: str, relative: str, project_pkg: str) -> str | None:
    """`backend.services.blog_query_service` + the importing file's path ->
    `backend/services/blog_query_service.py` (or .../__init__.py). Returns
    None when the module is not part of this project's package."""
    root = module.split(".", 1)[0]
    if not project_pkg or root != project_pkg:
        return None  # stdlib or third-party
    return module.replace(".", "/")


def _missing_local_names(relative: str, content: str, editor,
                         project_pkg: str) -> list[str]:
    """
    Names a file imports from local modules that those modules do not define.

    The name-graph gate. `from backend.services.blog_query_service import
    BlogQueryService` passes the module gate when the file exists, but the
    build still dies at import if that module defines no `BlogQueryService`
    (a model wrote `class Admin` into the auth service). Resolving the names
    against the actual module source costs nothing and catches the mismatch
    at the checkpoint.
    """
    missing: list[str] = []
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return missing  # the parse gate already owns this file
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level and not node.module:
            continue  # `from . import x` handled by the module gate
        module = node.module or ""
        target = _module_target(module, relative, project_pkg)
        if target is None:
            continue
        if not (editor.exists(target + ".py")
                or editor.exists(target + "/__init__.py")):
            continue  # the module gate already owns this file
        source = editor.read_or_none(target + ".py") \
            or editor.read_or_none(target + "/__init__.py")
        if source is None:
            continue
        defined = _defined_names(source)
        for alias in node.names:
            if alias.name == "*":
                continue
            if alias.name in defined:
                continue
            # `from backend import services` binds the *submodule*, not a
            # definition inside `__init__.py` -- accept it when that submodule
            # exists on disk. Without this the gate failed code that worked.
            sub = f"{target}/{alias.name}"
            if (editor.exists(sub + ".py")
                    or editor.exists(sub + "/__init__.py")):
                continue
            missing.append(f"{alias.name} (from {module})")
    return missing


def _undefined_module_names(ext: str, code: str) -> list[str]:
    """
    Names *used* by module-level statements that nothing binds at module
    level -- the class B bug.

    `bp = admin_blueprint` imports nothing, decorates nothing and imports no
    names, so it passed all three earlier gates and died at the first import
    of the file -- which import_check only reaches after the whole build is
    paid for. This is `_undefined_decorators` without the decorator
    restriction: every name a module-level statement *loads* must be bound
    somewhere at module scope (or be a builtin/dunder). Function and class
    bodies are not executed at import and stay out of scope.
    """
    if ext not in (".py", ".pyi"):
        return []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []  # the parse gate already owns this file
    bound = _module_level_binds(tree)
    if "*" in bound:
        return []  # a star-import can bind anything; do not guess

    missing: list[str] = []

    def loads(node) -> None:
        for child in ast.walk(node):
            if (isinstance(child, ast.Name)
                    and isinstance(child.ctx, ast.Load)):
                yield child

    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef,
                            ast.ClassDef)):
            # A def/class statement runs at import, but only its decorators
            # and defaults do -- the decorator gate owns those.
            continue
        seen: set[str] = set()
        for name in loads(stmt):
            if name.id in seen:
                continue
            seen.add(name.id)
            if (name.id in bound or name.id in _BUILTINS
                    or (name.id.startswith("__") and name.id.endswith("__"))):
                continue
            missing.append(f"{name.id} (undefined at module level)")
    return missing
