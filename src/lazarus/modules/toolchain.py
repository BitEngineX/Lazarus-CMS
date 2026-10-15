"""
The toolchain: turning a generated tree into something that runs.

The build's model calls produce a repository. A repository is not a website --
`backend/requirements.txt` lists packages nobody installed, `frontend/` holds
JSX no browser can read. This module runs the four commands that close that
gap, and copies the result where the preview route can serve it:

    python -m venv .venv
    .venv/…/pip install -r backend/requirements.txt
    npm install                     in frontend/
    npm run build                   in frontend/
    frontend/dist/*  ->  config.output_dir

Two things are said plainly rather than buried.

*These commands execute third-party code.* `pip install` and `npm install`
fetch packages named by a file a language model wrote and run their install
hooks. That is inherent to building a real project, not a detail of this
implementation, so every step is announced in the job log before it runs --
what is about to execute, and in which directory.

*The preview is the frontend only.* Publishing `dist/` gives a browsable site,
but nothing here starts the Flask API. Pages that fetch `/api/...` will not
find it. The log says so at the end rather than letting a working-looking
preview imply a working backend.

*That last paragraph is now historical.* `build()` calls `runtime.start()`,
which serves the built frontend and the Flask API from one process on one
origin, and `runtime.import_check()` before it -- so a tree that does not
import is reported as a failure instead of published as a site.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

# Long enough for a cold npm cache on a slow link, short enough that a hung
# command fails the job instead of holding the one build slot forever.
TIMEOUT_VENV = 180
TIMEOUT_PIP = 900
TIMEOUT_NPM_INSTALL = 1200
TIMEOUT_NPM_BUILD = 900

# Calls of the repair budget the import/tests convergence loops keep for
# themselves (of repair.MAX_FIX_CALLS). The install-step repairs -- pip, npm
# install, npm run build -- each get a bounded number of rounds, and a build
# with one broken dependency could spend the whole budget there, leaving the
# phase that actually decides whether the site works with nothing.
RESERVE_FOR_CONVERGENCE = 8

# What a Vite build emits and the preview route is willing to serve.
PUBLISH_MANIFEST = ".lazarus-publish.json"

# How much of a failing command's output to keep. Enough to see the error,
# bounded so an npm stack trace cannot fill the log.
_OUTPUT_TAIL = 4000


class Step:
    """One command's outcome, kept so the caller can report rather than guess."""

    def __init__(self, name: str, ok: bool, detail: str = ""):
        self.name = name
        self.ok = ok
        self.detail = detail

    def __repr__(self) -> str:
        return f"Step({self.name!r}, {'ok' if self.ok else 'failed'})"


def _log(job, line: str) -> None:
    if job is not None:
        job.log(line)


def _step(job, line: str) -> None:
    if job is not None:
        job.step(line)


def run_command(argv: list[str], cwd, *, timeout: int, job=None
                ) -> tuple[int, str]:
    """
    Run one command and return (exit code, output).

    No `shell=True`: the arguments come from paths on disk, and a project
    directory containing a quote or an ampersand must be an odd directory name
    rather than an injection point.
    """
    _log(job, f"$ {' '.join(argv)}   (in {cwd})")
    try:
        finished = subprocess.run(
            argv, cwd=str(cwd), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout, shell=False,
            # Some npm and pip subcommands wait on stdin when they detect a
            # terminal. There is no one to answer here, so give them EOF.
            stdin=subprocess.DEVNULL,
        )
    except FileNotFoundError:
        return 127, f"{argv[0]} is not installed or not on PATH"
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"
    except OSError as exc:
        return 1, str(exc)

    output = ((finished.stdout or "") + (finished.stderr or "")).strip()
    return finished.returncode, output[-_OUTPUT_TAIL:]


# ══════════════════════════════════════════════════════════════════════
#  Locating the tools
# ══════════════════════════════════════════════════════════════════════

def venv_python(root: Path) -> Path:
    """The interpreter inside the project's venv, on either platform."""
    if os.name == "nt":
        return root / ".venv" / "Scripts" / "python.exe"
    return root / ".venv" / "bin" / "python"


def find_npm() -> str | None:
    """
    npm's real path.

    On Windows `npm` is a `.cmd` shim, which `subprocess` will not find without
    the extension -- and adding `shell=True` to make it work would be trading a
    lookup problem for an injection one. `shutil.which` resolves it properly.
    """
    return shutil.which("npm") or shutil.which("npm.cmd")


# ══════════════════════════════════════════════════════════════════════
#  The steps
# ══════════════════════════════════════════════════════════════════════

def install_backend(src: Path, *, job=None) -> Step:
    """A private venv for the generated backend, and its requirements in it."""
    requirements = src / "backend" / "requirements.txt"
    if not requirements.is_file():
        return Step("pip", True, "no backend/requirements.txt, nothing to install")

    python = venv_python(src)
    if not python.is_file():
        _step(job, "creating the virtual environment")
        _log(job, "a virtual environment keeps the generated project's packages "
                  "out of the one running Lazarus")
        code, output = run_command([sys.executable, "-m", "venv", ".venv"], src,
                                   timeout=TIMEOUT_VENV, job=job)
        if code != 0 or not python.is_file():
            return Step("venv", False, output or "venv was not created")

    _step(job, "installing backend packages")
    _log(job, "pip install runs setup code from the packages "
              "backend/requirements.txt names")
    code, output = run_command(
        [str(python), "-m", "pip", "install", "--disable-pip-version-check",
         "-r", "backend/requirements.txt"],
        src, timeout=TIMEOUT_PIP, job=job)
    if code != 0:
        return Step("pip", False, output)
    return Step("pip", True)


def install_frontend(src: Path, *, job=None) -> Step:
    frontend = src / "frontend"
    if not (frontend / "package.json").is_file():
        return Step("npm install", True, "no frontend/package.json")

    npm = find_npm()
    if not npm:
        return Step("npm install", False, "npm is not installed or not on PATH")

    _step(job, "installing frontend packages")
    _log(job, "npm install downloads and runs install scripts from the packages "
              "frontend/package.json names")
    code, output = run_command([npm, "install", "--no-fund", "--no-audit"],
                               frontend, timeout=TIMEOUT_NPM_INSTALL, job=job)
    if code != 0:
        return Step("npm install", False, output)
    return Step("npm install", True)


def build_frontend(src: Path, *, job=None) -> Step:
    frontend = src / "frontend"
    if not (frontend / "package.json").is_file():
        return Step("npm run build", True, "no frontend to build")

    npm = find_npm()
    if not npm:
        return Step("npm run build", False, "npm is not installed or not on PATH")

    _step(job, "building the frontend")
    code, output = run_command([npm, "run", "build"], frontend,
                               timeout=TIMEOUT_NPM_BUILD, job=job)
    if code != 0:
        return Step("npm run build", False, output)
    if not (frontend / "dist").is_dir():
        return Step("npm run build", False,
                    "the build reported success but produced no dist/")
    return Step("npm run build", True)


# ══════════════════════════════════════════════════════════════════════
#  Publishing
# ══════════════════════════════════════════════════════════════════════

def publish(src: Path, output_dir: Path, *, job=None) -> Step:
    """
    Copy the built frontend to where `/preview/` serves from.

    Only files this function put there before are removed first, recorded in a
    manifest beside them. Emptying the whole directory would be simpler and
    would also delete whatever else the user keeps in `~/.lazarus/output` --
    which is not this function's to throw away.
    """
    from . import projects  # local: projects imports nothing from here

    dist = src / "frontend" / "dist"
    if not dist.is_dir():
        # A quick build never had a frontend to build: no package.json, so
        # nothing was supposed to land in dist. That is not a failure -- the
        # site serves the API only. A *standard* build with no dist is one
        # whose frontend never got built, which is a real failure.
        if not (src / "frontend" / "package.json").is_file():
            return Step("publish", True, "no frontend to publish (quick build)")
        return Step("publish", False, "there is no frontend/dist to publish")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / PUBLISH_MANIFEST

    previous = projects.read_json(manifest_path, default={}) or {}
    emptied: list[Path] = []      # dirs that held files now gone
    for relative in previous.get("files") or []:
        stale = output_dir / relative
        try:
            if stale.is_file() and _inside(output_dir, stale):
                stale.unlink()
                emptied.append(stale.parent)
        except OSError:
            pass

    _step(job, "publishing the site")
    written: list[str] = []
    for path in sorted(dist.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(dist)
        target = output_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        written.append(str(relative).replace("\\", "/"))

    projects.write_json(manifest_path, {"files": written})
    _prune_empty(emptied, output_dir)
    _log(job, f"published {len(written)} file(s) to {output_dir}")
    return Step("publish", True, f"{len(written)} files")


def _inside(base: Path, target: Path) -> bool:
    """True when `target` really is under `base`, symlinks resolved."""
    try:
        base = base.resolve()
        target = target.resolve()
    except OSError:
        return False
    return base == target or base in target.parents


def _prune_empty(dirs: list[Path], root: Path) -> None:
    """
    Remove directories a publish emptied, deepest first, walking up while a
    parent is empty too.

    Only directories that actually held published files are candidates. The
    previous sweep rglob-ed the whole output tree and rdir-ed every empty
    directory in it -- including one the user created for their own reasons.
    The output dir serves the generated site, but it is not ours to tidy.
    """
    seen: set[Path] = set()
    for start in sorted(set(dirs), key=lambda p: len(p.parts), reverse=True):
        path = start
        while path != root and path not in seen:
            seen.add(path)
            if not path.is_dir():
                break
            try:
                path.rmdir()          # succeeds only when empty
            except OSError:
                break                 # not empty, which is the normal case
            path = path.parent


# ══════════════════════════════════════════════════════════════════════
#  The whole sequence
# ══════════════════════════════════════════════════════════════════════

def build(project, output_dir, *, job=None, ask=None, repair: bool = True
          ) -> dict:
    """
    Install, build, verify that it imports, publish, and start it.

    Steps run in order and stop at the first hard failure: `npm run build`
    after a failed `npm install` would only produce a second, more confusing
    error about a module that was never fetched.

    Three of the steps are more than commands -- they are checks, and a
    failing check is handed to the repair pass before the build gives up:

    * `pip install` -- an error that names a project file (a broken import
      inside an install hook, a "No module named" traceback) gets that file
      rewritten against the real error. A plain "no such package" resolution
      error names no file, so repair declines it rather than guess.
    * `npm install` -- same rule.
    * `npm run build` -- Vite's "Could not resolve './x' from src/App.jsx"
      is a file problem and a file path, so the failing component is
      rewritten and the build runs again. This is the loop that turns a
      broken React build into a working one without a human.

    Then the same repair loop closes on the interpreter's opinion:
    `import_check` is the first moment the generated code is executed, and it
    is where every failure the last build shipped surfaced -- a decorator
    using a name nothing defined, a registry importing a module under a name
    no file has.

    `runtime.start` is what makes the result a website. Publishing `dist/`
    alone produced a page that rendered and then failed every `/api` request
    it made, because nothing had started Flask. One process serves both, so
    the built site behaves the way the dev server did.
    """
    from . import runtime  # local: runtime imports from here
    from . import projects  # local: projects imports nothing from here
    from .repair import Repair  # local: repair imports the engine

    src = Path(project.src)
    steps: list[Step] = []
    repairs: dict = {}
    fixer = Repair(project, ask=ask, job=job) if ask is not None else None

    _log(job, "the next commands run third-party code from the generated "
              "project's dependency lists")

    def record(step: Step) -> bool:
        steps.append(step)
        if step.detail:
            _log(job, f"  {step.name}: {step.detail}")
        return step.ok

    def run_with_repair(name: str, check) -> Step:
        """Run one step; on failure, let the repair pass try to fix the file
        the error names, then run the step again. A failure that names no
        file (a package that does not exist) costs nothing: `_blame` declines
        it before any call is spent. Every attempt is recorded, success or
        not -- the report and program.json show what was fixed."""
        step = check()
        if (not step.ok and repair and fixer is not None
                and (job is None or not job.stopping)):
            if fixer.calls_left <= RESERVE_FOR_CONVERGENCE:
                # The import/tests loops are why repair exists -- that is
                # where every failure of the last build surfaced. pip/npm
                # repairs must not eat the budget they depend on.
                _log(job, f"  {name}: keeping the repair reserve for "
                          "import/tests, not repairing here")
                repairs[name] = {"ok": False, "rounds": 0, "fixed": [],
                                 "reason": "budget reserve kept for "
                                           "import/tests convergence"}
                return step
            _step(job, f"{name} failed -- trying to repair what it names")
            outcome = fixer.run(check)
            repairs[name] = outcome
            # Repair.run re-ran the check after its last rewrite; trust that
            # final step instead of paying for one more full pip/npm pass to
            # learn the same thing twice.
            step = outcome.get("step") or step
            if outcome["ok"]:
                _log(job, f"  {name} fixed after repair: "
                          + ", ".join(outcome["fixed"]))
        return step

    def converge(name: str, check) -> Step:
        """The progress-driven repair loop, shared by the import and the
        tests phases. One run() is three rounds and a cascade of undefined
        names surfaces one file per round, so a single run() cannot converge
        on the failure class that motivated repair at all. Keep going while
        each pass still rewrites at least one file and the call budget
        lasts; a pass that fixes nothing means the blame is not landing, and
        more passes will not change that. The last outcome is the recorded
        one, whatever way the loop ends."""
        step = check()
        if step.ok or not repair or fixer is None:
            return step
        _step(job, f"{name} failed -- repairing")
        outcome = fixer.run(check)
        step = outcome.get("step") or check()
        while not step.ok and fixer.calls_left > 0:
            before = len(fixer.fixed)
            outcome = fixer.run(check)
            step = outcome.get("step") or check()
            if len(fixer.fixed) == before:
                break
        repairs[name] = outcome
        return step

    for name, check in (
            ("pip", lambda: install_backend(src, job=job)),
            ("npm install", lambda: install_frontend(src, job=job)),
            ("npm run build", lambda: build_frontend(src, job=job))):
        if job is not None and job.stopping:
            steps.append(Step(name, False, "stopped on request"))
            break
        if not record(run_with_repair(name, check)):
            break
    else:
        # The generated backend has to import before there is any point
        # publishing a frontend that will call it.
        imported = converge("import",
                            lambda: runtime.import_check(src, job=job))
        record(imported)

        # The tree imports; now prove it answers. The generated project ships
        # its own pytest suite, and a red test is the same kind of signal a
        # failed import is -- a traceback naming a file. Same progress-driven
        # loop, same shared budget: the old one-shot here was the reason a
        # cascade of test failures got three files while imports got fifteen.
        if imported.ok:
            tested = converge("tests",
                              lambda: runtime.run_tests(src, job=job))
            record(tested)

        if imported.ok and all(s.ok for s in steps):
            # The audits already found these and filed them; acting on them is
            # what makes those eight calls worth anything. Only once the tree
            # imports, so a repair is never asked to reason about a file whose
            # module cannot even load.
            if repair and fixer is not None:
                program = projects.read_json(project.program_path, default={}) or {}
                if program.get("todo"):
                    outcome = fixer.from_todo(program)
                    if outcome["fixed"]:
                        projects.write_json(project.program_path, program)
                        _log(job, "  addressed audit findings in: "
                                  + ", ".join(outcome["fixed"]))
                        # A rewrite driven by an opinion still has to import.
                        check = lambda: runtime.import_check(src, job=job)
                        again = check()
                        if not again.ok:
                            outcome = fixer.run(check)
                            repairs["import"] = outcome
                            again = outcome.get("step") or check()
                        record(again)
                    repairs = {**(repairs or {}), "todo": outcome}

            if all(s.ok for s in steps):
                if record(publish(src, output_dir, job=job)):
                    if record(runtime.start(src, job=job)):
                        record(runtime.smoke_probe(src, job=job))
                        # The site answers; now prove it works like a user
                        # would. The runtime agent hits every route, reads
                        # any traceback, and repairs what breaks -- this is
                        # what turns "the build succeeded" into "the site
                        # actually works."
                        if repair and fixer is not None and ask is not None:
                            from . import runtime_agent, runtime as _rt
                            _step(job, "runtime agent: testing the deployed site")
                            _state = _rt.status(src)
                            if _state["running"]:
                                runtime_agent.install_site(_state["url"])
                            agent = runtime_agent.run(
                                src, ask, job=job)
                            repairs["runtime_agent"] = {
                                "ok": agent["ok"],
                                "fixed": agent.get("fixed", []),
                                "reason": "; ".join(agent.get("errors", []))[:500],
                            }
                            if agent.get("fixed"):
                                _log(job, "  runtime agent fixed: "
                                     + ", ".join(agent["fixed"]))
                                # Re-probe after the agent's repairs.
                                record(runtime.smoke_probe(src, job=job))
        else:
            _log(job, "not publishing: the backend does not import, so the "
                      "site would answer no data")

    ok = all(step.ok for step in steps)
    # Record the repair history in the program so a restart or an audit shows
    # what was fixed during the install phase. The executor already records
    # its own retries in each instruction's `attempts` field.
    if repairs:
        program = projects.read_json(project.program_path, default={}) or {}
        program["repairs"] = {
            k: {"fixed": v.get("fixed", []) if isinstance(v, dict) else [],
                "reason": v.get("reason", "") if isinstance(v, dict) else ""}
            for k, v in repairs.items() if isinstance(v, dict)
        }
        projects.write_json(project.program_path, program)
    live = next((s.detail for s in steps if s.name == "serve" and s.ok), "")
    return {
        "ok": ok,
        "steps": [{"name": s.name, "ok": s.ok, "detail": s.detail}
                  for s in steps],
        "failed": next((s.name for s in steps if not s.ok), ""),
        "reason": next((s.detail for s in steps if not s.ok), ""),
        "url": live,
        "repairs": repairs,
    }
