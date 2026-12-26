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
import signal
import subprocess
import sys
from pathlib import Path

from ..engine import sandbox
from ..engine.sandbox import SandboxPolicy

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

# ══════════════════════════════════════════════════════════════════════
#  Fast Mode: the quick path's ceilings (docs/fast-mode-spec.md §2)
# ══════════════════════════════════════════════════════════════════════

# The build stage in quick mode: the whole stage -- repair rounds, audits,
# everything -- spends at most these calls and these seconds. Whichever runs
# out first flips the stage to its rule-based fallback instead of failing.
QUICK_MAX_CALLS = 8
QUICK_MAX_SECONDS = 720.0

# Repair in quick mode: two rounds, total, across every step it is handed.
# A failure that survives two real attempts is reported to the UI, never
# allowed to block the publish that follows.
QUICK_REPAIR_ROUNDS = 2

# The runtime agent (the owner's `modules/runtime_agent.py`, merged by T0) in
# quick mode: two rounds, ≤4 calls, 240 seconds -- spec §2 row 6.
QUICK_AGENT_ROUNDS = 2
QUICK_AGENT_MAX_CALLS = 4
QUICK_AGENT_MAX_SECONDS = 240.0


# ══════════════════════════════════════════════════════════════════════
#  The frontend safety net (SELF-HEAL)
# ══════════════════════════════════════════════════════════════════════


def has_real_frontend(src) -> tuple[bool, str]:
    """
    Whether the tree's `frontend/dist` holds a real site, and if not, why.

    Three states are told apart. No `index.html` at all -- nothing shipped.
    One orphan document and no built bundle -- the model's demo/API probe
    page, or a build that never happened: exactly what the owner's bundle
    contained. Real: a built bundle (`assets/*.js`, the Vite output) or at
    least a second page beside the index.
    """
    dist = Path(src) / "frontend" / "dist"
    index = dist / "index.html"
    if not index.is_file():
        return False, "frontend/dist/index.html does not exist -- the site " \
                      "has no front page"
    extra = [p.name for p in sorted(dist.glob("*.html"))
             if p.name != "index.html"]
    assets = dist / "assets"
    bundle = assets.is_dir() and any(assets.glob("*.js"))
    if bundle or extra:
        return True, ("a built bundle and index.html" if bundle else
                      f"index.html + {len(extra)} more page(s)")
    return False, "the only page is a single document -- no real UI beyond it"


def ensure_frontend_pages(project, *, job=None) -> Step:
    """
    The standard build's last line of defence for the frontend.

    The model was asked for real pages; when none arrived -- a dead provider
    ate the EMIT_PAGE instructions, or the build ran at a depth that emits
    none -- the rule-based template pack stands in: home, one page per
    blueprint screen, plus the login/admin floor. Zero model calls, so this
    step essentially cannot fail; when it somehow does, the failed step
    stops the publish rather than shipping a site with no UI.

    A real bundle or real pages are never touched -- a built React app
    survives this step byte for byte.
    """
    from . import quickbuild  # local: quickbuild reads the projects module
    from ..engine.editor import Editor  # local: the storage layer

    src = Path(project.src)
    ok, why = has_real_frontend(src)
    if ok:
        return Step("frontend", True, f"already present: {why}")

    if job is not None:
        job.step("rendering the fallback frontend pages")
    try:
        pages = quickbuild.render_fallback_site(project)
    except Exception as exc:  # noqa: BLE001 -- a failed fill must fail the step, not the build
        return Step("frontend", False, f"the template pack failed: {exc}")
    if not pages:
        return Step("frontend", False,
                    f"the template pack produced no pages ({why})")

    editor = Editor(str(src))
    for relative, text in sorted(pages.items()):
        editor.overwrite(relative, text)
    return Step("frontend", True,
                f"{len(pages)} page(s) rendered from the template pack "
                f"(the build emitted no real UI: {why})")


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


# ── MRT-03 wiring (slice 2): every build command is a sandboxed child ──
#
# run_command is the one funnel all of pip, npm, venv and the generated
# project's tests already flow through. The policy split follows what each
# child legitimately needs (contracts: prompts/team-SEC.md, reviewed by
# RUN before merge):
#
# * INSTALL_POLICY -- pip/npm installs talk to the network by definition,
#   so no network namespace; they still get the rebuilt (credential-free)
#   env and the rlimits.
# * BUILD_POLICY -- venv creation, npm build lifecycle and the generated
#   project's tests need no egress. On a namespace host that means a fresh
#   network namespace with no routes; on an rlimits-only host it degrades
#   to rlimits (the slice-1 probe decision: such hosts report backend()
#   == "rlimits" and builds must still succeed there).
INSTALL_POLICY = SandboxPolicy(allow_network=True)
BUILD_POLICY = SandboxPolicy(allow_network=False)


def run_command(argv: list[str], cwd, *, timeout: int, job=None,
                policy: SandboxPolicy | None = None
                ) -> tuple[int, str]:
    """
    Run one command and return (exit code, output).

    No `shell=True`: the arguments come from paths on disk, and a project
    directory containing a quote or an ampersand must be an odd directory name
    rather than an injection point.

    MRT-03 (slice 2): the child is sandboxed -- env rebuilt from the policy
    (credential-shaped names dropped before any allowlist), rlimits applied,
    and network namespaces where the policy refuses egress and the host can
    provide them. Install-type callers pass INSTALL_POLICY; the default is
    the stricter BUILD_POLICY.

    MRT-04: the child gets its own session (POSIX setsid), so a timeout can
    signal the WHOLE process group -- `subprocess.run`'s timeout kills only
    the direct child, and the descendants (npm lifecycles, pip hooks, a
    pytest run that starts a server) survived as orphans holding the build
    directory. Now: SIGTERM to the group, a short grace window, SIGKILL.
    """
    active = policy or BUILD_POLICY
    _log(job, f"$ {' '.join(argv)}   (in {cwd})")
    try:
        proc = subprocess.Popen(
            argv, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace", shell=False,
            # Some npm and pip subcommands wait on stdin when they detect a
            # terminal. There is no one to answer here, so give them EOF.
            stdin=subprocess.DEVNULL,
            env=sandbox.child_env(active),
            preexec_fn=sandbox.preexec_for(active),
            # MRT-04: one session per build command -- the handle the
            # timeout kills through. (POSIX only; Windows has no group.)
            start_new_session=(os.name == "posix"),
        )
    except FileNotFoundError:
        return 127, f"{argv[0]} is not installed or not on PATH"
    except OSError as exc:
        return 1, str(exc)

    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_group(proc)
        stdout, stderr = proc.communicate()
        return 124, f"timed out after {timeout}s"
    except OSError as exc:
        _kill_group(proc)
        proc.communicate()
        return 1, str(exc)

    output = ((stdout or "") + (stderr or "")).strip()
    return proc.returncode, output[-_OUTPUT_TAIL:]


# MRT-04: how long a SIGTERM'd group has to exit on its own before the
# escalation to SIGKILL. Long enough for npm to tear down workers, short
# enough that a hung build does not hold the one build slot forever.
_KILL_GRACE_SECONDS = 5


def _kill_group(proc: subprocess.Popen) -> None:
    """
    Terminate the child's whole process group, then make sure it is gone.

    The child runs in its own session (see run_command), so its PID *is*
    the group ID and `killpg` reaches every descendant -- including the ones
    that would otherwise be re-parented as orphans. SIGTERM first (npm and
    pip clean up after it), then, after a grace window, SIGKILL. On hosts
    without process groups this degrades to the plain single-process kill.
    """
    if os.name != "posix":
        proc.kill()
        return
    try:
        group = os.getpgid(proc.pid)
    except ProcessLookupError:
        return  # already gone -- nothing left to signal
    except OSError:
        group = proc.pid
    try:
        os.killpg(group, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        pass
    try:
        proc.wait(timeout=_KILL_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(group, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            proc.wait(timeout=_KILL_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            pass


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
        src, timeout=TIMEOUT_PIP, job=job, policy=INSTALL_POLICY)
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
                               frontend, timeout=TIMEOUT_NPM_INSTALL, job=job,
                               policy=INSTALL_POLICY)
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
#  Fast Mode: the quick path (no venv, no npm, SSR pages)
# ══════════════════════════════════════════════════════════════════════

def _program_record(project) -> dict:
    """The whole program record -- source and the recorded profile target."""
    from . import projects  # local: projects imports nothing from here
    return projects.read_json(project.program_path, default={}) or {}


def _program_source(project) -> dict:
    """The program's `source` block -- where the compiler recorded the depth."""
    return _program_record(project).get("source") or {}


def _is_quick_build(project) -> bool:
    """
    True when this project's build should take the quick path.

    Two independent signals, both read off *this project's recorded program*
    (integration fix, Agent A: a module being importable says nothing about
    the program at hand -- the standard-path repair tests proved it, failing
    with ``failed == "ssr"`` the moment FA and FC shared a tree):

    * the compiler recorded ``depth: "quick"`` in the program (the settings
      page's default; a quick program writes no ``frontend/`` files at all);
    * the compiler recorded the quick profile's ``target`` for this program
      -- `program["target"] = profile.describe()` -- and that describe says
      ``no_venv: True``. The profile being *selected* for this program is
      the contract `prompts/agent-A-fastmode.md` names; the profile merely
      *existing* on main is not.

    The flag is only honoured when the tree really has no frontend to build:
    a no-venv run against a React tree would publish nothing. The disk is the
    judge, not the flag.
    """
    program = _program_record(project)
    if (program.get("source") or {}).get("depth") == "quick":
        return True
    if (program.get("target") or {}).get("no_venv") is not True:
        return False
    src = Path(project.src)
    return not (src / "frontend" / "package.json").is_file()


def _quick_converge(name: str, check, fixer, *, rounds_left: int, budget,
                    job=None) -> tuple[Step, int, dict]:
    """
    The quick path's repair loop: progress-driven, hard-capped at two rounds.

    Same contract as the standard `converge` -- keep going while each pass
    still rewrites a file and budget lasts -- but the round count is the
    quick path's own, spent across every step that is handed here, and every
    call the fixer makes goes through the stage budget's wrapped `ask`, which
    refuses outright once the stage's 8 calls are spent.
    """
    step = check()
    outcome: dict = {}
    if step.ok or fixer is None or rounds_left <= 0:
        return step, rounds_left, outcome
    if job is not None:
        job.step(f"{name} failed -- repairing (quick cap: {rounds_left})")
    while rounds_left > 0 and fixer.calls_left > 0 and not budget.expired:
        before = len(fixer.fixed)
        outcome = fixer.run(check, rounds=rounds_left)
        step = outcome.get("step") or step
        used = outcome.get("rounds") or 0
        budget.retry(used)
        rounds_left -= max(1, used)
        if outcome.get("ok") or len(fixer.fixed) == before:
            break
    return step, rounds_left, outcome


def _run_runtime_agent_quick(project, *, ask, job, site_url: str = "") -> Step:
    """
    The owner's runtime agent, under the quick cap: 2 rounds, ≤4 calls, 240s.

    Direct typed call (audit MRT-09): the old introspective adapter mapped
    kwargs by name, never matched the real signature, caught the TypeError
    and reported the corpse green -- and never registered the site URL, so
    even a living agent had nothing to probe. Now the module's own `run` is
    called with the project object, the URL is registered first, and every
    outcome is an honest Step: failed when the site never answers, failed
    when the agent crashes or reports errors, green only for a clean pass.
    Whatever happens, the quick build is never blocked: the outcome is a
    recorded step, not an exception.
    """
    from . import budget as budget_module, runtime_agent

    stage = budget_module.StageBudget("runtime_agent", QUICK_AGENT_MAX_CALLS,
                                      QUICK_AGENT_MAX_SECONDS)

    def _no_channel(*_a, **_k):
        # Repair would fall back to the real ask_ai on a None channel; a
        # probing-only agent must never spend hidden calls (audit MRT-09).
        raise RuntimeError("no ask channel in this build: probing only")

    capped_ask = stage.wrap_ask(ask) if ask is not None else _no_channel
    if not site_url:
        stage.degrade("runtime agent: no site URL registered; never ran")
        return Step("runtime_agent", False,
                    "no site URL: the agent never ran (unverified)")
    runtime_agent.install_site(site_url)
    if job is not None:
        job.step("running the runtime agent (capped: 2 rounds, 4 calls)")
    try:
        agent = runtime_agent.run(project, capped_ask, job=job,
                                  max_rounds=QUICK_AGENT_ROUNDS)
    except Exception as exc:  # noqa: BLE001 -- a capped agent must not block
        stage.degrade(f"runtime agent crashed: {exc}")
        return Step("runtime_agent", False, f"crashed under the cap: {exc}")
    finally:
        runtime_agent.install_site("")
    if not agent.get("ok"):
        reason = "; ".join(agent.get("errors", []))[:300] or "no clean pass"
        stage.degrade(f"runtime agent reported: {reason}")
        return Step("runtime_agent", False,
                    f"reported after {agent.get('rounds')} round(s): {reason}")
    return Step("runtime_agent", True,
                f"clean pass in {agent.get('rounds')} round(s), "
                f"{len(agent.get('fixed', []))} file(s) fixed")


def _build_quick(project, output_dir, *, job=None, ask=None,
                 repair: bool = True) -> dict:
    """
    The whole quick build: SSR pages, capped repair, publish, serve, smoke.

    Order is chosen by what must survive what. The pages are rendered first
    (rule-based, no calls, essentially cannot fail); the backend is then
    imported and repaired under the two-round cap; and the publish that
    follows happens whichever way the import went. A backend that still does
    not import does not block anything: the static pages are published and
    the result comes back ``degraded`` with the reason -- quick has no
    "complete failure", per spec §3.3.

    The stage budget (≤8 calls / 720s) wraps every model call the repair
    pass and the audits make. Telemetry for every sub-step rides out in the
    result, in the spec's `{stage, calls, retries, seconds, degraded}` shape.
    """
    from ..engine.editor import Editor  # local: the storage layer
    from . import projects, quickbuild, runtime  # local
    from .budget import StageBudget  # local
    from .repair import Repair  # local: repair imports the engine

    src = Path(project.src)
    budget = StageBudget("build", QUICK_MAX_CALLS, QUICK_MAX_SECONDS)
    steps: list[Step] = []
    repairs: dict = {}
    fixer = None
    if repair and ask is not None:
        fixer = Repair(project, ask=budget.wrap_ask(ask), job=job,
                       budget=QUICK_MAX_CALLS)

    def record(step: Step) -> Step:
        steps.append(step)
        if step.detail:
            _log(job, f"  {step.name}: {step.detail}")
        return step

    _log(job, "quick build: no venv, no npm/vite -- the interpreter that runs "
              "Lazarus also runs the site, and the pages are rendered from "
              "the template pack")
    if job is not None and job.stopping:
        return _quick_result(budget, steps, repairs, False,
                             ["stopped before anything ran"])

    # 1. The frontend, into frontend/dist -- where publish already looks.
    #    First ask the model for a real, per-prompt page set in ONE bounded
    #    call (the build budget wraps it); the rule-based template pack is
    #    the fallback when that call is refused, fails or returns junk.
    pages: dict[str, str] = {}
    editor = Editor(str(src))
    authored: dict[str, str] = {}
    if ask is not None and not budget.expired and fixer is not None:
        try:
            from . import author as author_mod  # local: author reads quickbuild
            _step(job, "writing the site pages (one model call)")
            authored, meta = author_mod.generate_site(
                project, budget.wrap_ask(ask))
            if not authored:
                # A refused or unusable reply is not a build degradation: the
                # template pack is the supported baseline and renders next.
                _log(job, "  model pages not used: "
                          + str(meta.get("reason") or "empty reply"))
        except Exception as exc:  # noqa: BLE001 -- authoring degrades, never fails
            authored = {}
            _log(job, f"  model pages not used: {exc}")
    if authored:
        try:
            for relative, text in sorted(authored.items()):
                editor.overwrite(relative, text)
            pages = authored
            record(Step("ssr", True,
                        f"{len(pages)} page(s) written by the model"))
        except Exception as exc:  # noqa: BLE001 -- fall through to templates
            _log(job, f"  writing the model pages failed: {exc}")
            pages = {}
    if not pages:
        try:
            _step(job, "rendering the SSR frontend from the template pack")
            pages = quickbuild.render_site(project)
            for relative, text in sorted(pages.items()):
                editor.overwrite(relative, text)
            record(Step("ssr", True, f"{len(pages)} page(s) rendered"))
        except Exception as exc:  # noqa: BLE001 -- rendering degrades, never fails
            budget.degrade(f"SSR render failed: {exc}")
            record(Step("ssr", False, str(exc)))

    # 1b. Post-build diagnosis on the pages that actually shipped: the site's
    #     own doctor files every hard finding into program["todo"], which the
    #     repair pass below reads. Quick used to skip this entirely.
    if pages:
        try:
            from . import diagnose as diagnose_mod  # local: diagnose reads toolchain
            diag = diagnose_mod.diagnose(project, job=job, backend=False)
            count = len(diag.get("findings") or [])
            record(Step("diagnosis", bool(diag.get("ok")),
                        "clean" if diag.get("ok") else f"{count} finding(s)"))
            if not diag.get("ok"):
                detail = ""
                for side in ("frontend", "content"):
                    part = diag.get(side) or {}
                    if part and not part.get("ok", True):
                        detail = str(part.get("detail") or "")
                        break
                budget.degrade("diagnosis: " + (detail or "findings filed"))
        except Exception as exc:  # noqa: BLE001 -- a doctor crash never stops publish
            _log(job, f"  diagnosis skipped: {exc}")

    # 2. The backend must import -- repaired under the two-round cap, and a
    #    failure that survives is recorded, not fatal.
    imported = runtime.import_check(src, job=job)
    if not imported.ok:
        rounds_left = QUICK_REPAIR_ROUNDS
        imported, rounds_left, outcome = _quick_converge(
            "import", lambda: runtime.import_check(src, job=job),
            fixer, rounds_left=rounds_left, budget=budget, job=job)
        if outcome:
            repairs["import"] = outcome
    record(imported)
    if not imported.ok:
        first_line = (imported.detail or "").strip().splitlines()
        budget.degrade("the backend does not import; the static pages are "
                       "published without the API: "
                       + (first_line[-1] if first_line else "unknown error"))

    # 3. The generated tests. Quick has no venv by design, so the suite
    #    never runs here: the step comes back failed with the
    #    "tests skipped: ... the suite never ran" label and is recorded as
    #    it is -- visible in the steps and the job log, never silently
    #    green (audit TDC-02). Quick still ships: its own ok rides on the
    #    publish and the serve, not on this gate.
    if imported.ok:
        record(runtime.run_tests(src, job=job))

    # 4. Audit findings, only while budget lasts, never blocking.
    if imported.ok and fixer is not None and fixer.calls_left > 0 \
            and not budget.expired and not (job is not None and job.stopping):
        program = projects.read_json(project.program_path, default={}) or {}
        if program.get("todo"):
            outcome = fixer.from_todo(program)
            if outcome.get("fixed"):
                projects.write_json(project.program_path, program)
                repairs["todo"] = outcome
                record(runtime.import_check(src, job=job))

    # 5. Publish and serve -- the part that must survive everything above.
    published = False
    if pages or (src / "frontend" / "dist").is_dir():
        published = record(publish(src, output_dir, job=job)).ok
    if imported.ok:
        served = record(runtime.start(src, job=job))
        if served.ok:
            smoked = record(runtime.smoke_probe(src, job=job))
            if not smoked.ok:
                budget.degrade(f"smoke probe: {smoked.detail}")
            site_url = str(served.detail or "") \
                if str(served.detail or "").startswith("http") else ""
            record(_run_runtime_agent_quick(project, ask=ask, job=job,
                                            site_url=site_url))
        else:
            budget.degrade(f"the server did not start: {served.detail}")
    elif published:
        _log(job, "serving the static pages only -- the API is not up in "
                  "this degraded preview")

    ok = published or any(s.ok and s.name == "serve" for s in steps)
    return _quick_result(budget, steps, repairs, ok)


def _quick_result(budget, steps: list[Step], repairs: dict, ok: bool,
                  extra_degradations: list[str] | None = None) -> dict:
    """The quick build's report: the standard shape, plus mode and honesty."""
    degradations = list(budget.reasons) + list(extra_degradations or [])
    failed = next((s.name for s in steps if not s.ok), "")
    return {
        "ok": ok,
        "mode": "quick",
        "degraded": bool(degradations),
        "degradations": degradations,
        "steps": [{"name": s.name, "ok": s.ok, "detail": s.detail}
                  for s in steps],
        "failed": failed if not ok else "",
        "reason": next((s.detail for s in steps if not s.ok), ""),
        "url": next((s.detail for s in steps if s.name == "serve" and s.ok), ""),
        "repairs": repairs,
        "telemetry": budget.telemetry(),
    }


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


def hot_publish(src: Path, output_dir: Path, relatives: list[str], *,
                job=None) -> Step:
    """
    Copy only the named frontend files to the preview directory.

    This is the edit loop's rebuild: one page changed, one page copied. The
    manifest is merged rather than rewritten -- a hot publish must never
    un-publish a file a full build put there. Paths are dist-relative and
    vetted the same way `publish` vets its own output: anything that climbs
    out of the output directory is skipped, not clamped.
    """
    from . import projects  # local: projects imports nothing from here

    dist = Path(src) / "frontend" / "dist"
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / PUBLISH_MANIFEST

    previous = projects.read_json(manifest_path, default={}) or {}
    files = [str(f) for f in (previous.get("files") or [])]

    copied = 0
    for relative in relatives:
        text = str(relative).replace("\\", "/").lstrip("/")
        if ".." in text.split("/"):
            _log(job, f"  hot publish skipped a climbing path: {relative}")
            continue
        source = dist / text
        if not source.is_file():
            continue
        target = output_dir / text
        if not _inside(output_dir, target):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        if text not in files:
            files.append(text)
        copied += 1

    projects.write_json(manifest_path, {"files": sorted(files)})
    _log(job, f"hot-published {copied} file(s) to {output_dir}")
    return Step("hot_publish", True, f"{copied} files")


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

def build(project, output_dir, *, job=None, ask=None, repair: bool = True,
          allow_unverified: bool = False) -> dict:
    """
    Install, build, verify that it imports, prove the tests answer, publish,
    and start it.

    The generated test suite is a gate (audit TDC-02): when it never ran --
    no venv, no generated tests, an uninstallable pytest -- the build stops
    before publish instead of shipping a site nobody exercised.
    `allow_unverified=True` is the explicit operator bypass: the pipeline
    keeps going and every skipped step says "(unverified)" on its face.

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

    # Fast Mode: a quick program takes the whole different road -- no venv,
    # no npm, SSR pages, capped repair, degrade-instead-of-fail. The standard
    # path below is untouched, byte for byte.
    if _is_quick_build(project):
        return _build_quick(project, output_dir, job=job, ask=ask,
                            repair=repair)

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
            # The tests gate (audit TDC-02): a suite that never ran is not
            # a pass. The skip shapes (no venv, no generated tests, an
            # uninstallable pytest) name no file, so repair has nothing to
            # converge on -- they are recorded as they are, failed unless
            # the operator explicitly opted into shipping unverified. A
            # suite that ran and went red is the repairable kind and goes
            # through the same progress-driven loop as imports.
            def _tests() -> Step:
                return runtime.run_tests(src, job=job,
                                         unverified_ok=allow_unverified)

            probed = _tests()
            if probed.detail.startswith(runtime.TESTS_SKIPPED):
                record(probed)
            else:
                record(converge("tests", _tests))

            # SELF-HEAL: whatever happened to the model's page instructions,
            # the site ships a real page. Empty dist or an API-doc-only one
            # gets filled from the template pack; a built bundle passes
            # untouched. A failed fill blocks the publish below.
            record(ensure_frontend_pages(project, job=job))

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
                # SELF-DIAGNOSIS: the build's last look at its own output,
                # recorded on its face. Backend imports are already gated
                # above, so the doctor runs with the expensive check off;
                # anything it finds is filed into program["todo"], where
                # the repair pass reads it on the next run.
                from . import diagnose  # local: diagnose reads toolchain
                _diag = diagnose.diagnose(project, job=job, backend=False)
                _why = str(_diag.get("frontend", {}).get("detail") or "")
                _found = len(_diag.get("findings") or [])
                record(Step("diagnosis", bool(_diag.get("ok")),
                            f"{_why or 'clean'}"
                            + (f"; {_found} finding(s) filed" if _found else "")))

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
                            try:
                                agent = runtime_agent.run(
                                    project, ask, job=job)
                            except Exception as exc:  # noqa: BLE001
                                # The agent is the last verification pass, not
                                # a gate. An unexpected crash here used to
                                # escape build() and kill the install job with
                                # the site already serving, so the session
                                # never reached LIVE (audit MRT-01). The crash
                                # is recorded honestly instead of swallowed.
                                repairs["runtime_agent"] = {
                                    "ok": False, "fixed": [],
                                    "reason": f"runtime agent crashed: {exc}"[:500],
                                }
                                _log(job, "  runtime agent crashed and was "
                                          "recorded as a failed verification: "
                                          f"{exc}")
                            else:
                                repairs["runtime_agent"] = {
                                    "ok": agent["ok"],
                                    "fixed": agent.get("fixed", []),
                                    "reason": "; ".join(
                                        agent.get("errors", []))[:500],
                                }
                                if agent.get("fixed"):
                                    _log(job, "  runtime agent fixed: "
                                         + ", ".join(agent["fixed"]))
                                    # Re-probe after the agent's repairs.
                                    record(runtime.smoke_probe(src, job=job))
                                # MRT-10: the verdict is a build step -- an
                                # agent that probed to the last round and
                                # never got a clean pass does not leave the
                                # build green. (A crash above stays
                                # non-gating: that is the MRT-01 contract.)
                                verdict_ok = bool(agent.get("ok"))
                                verdict_detail = (
                                    f"clean pass in {agent.get('rounds')} "
                                    f"round(s), {len(agent.get('fixed', []))} "
                                    "file(s) fixed"
                                    if verdict_ok else
                                    ("; ".join(agent.get("errors", []))[:300]
                                     or "no clean pass"))
                                record(Step("runtime agent", verdict_ok,
                                            verdict_detail))
                            finally:
                                # The agent's URL registration is per-build
                                # module state: left behind it poisons the
                                # next build in the same process.
                                runtime_agent.install_site("")
        else:
            blocked = next((s for s in steps if not s.ok), None)
            if blocked is not None and blocked.name == "tests":
                _log(job, "not publishing: the generated test suite is a "
                          "gate and did not pass -- ship deliberately "
                          "unverified only with allow_unverified=True")
            else:
                _log(job, "not publishing: the backend does not import, so "
                          "the site would answer no data")

    ok = all(step.ok for step in steps)
    # Record the repair history in the program so a restart or an audit shows
    # what was fixed during the install phase. The executor already records
    # its own retries in each instruction's `attempts` field.
    if repairs:
        program = projects.read_json(project.program_path, default={}) or {}
        # `ok` rides along with fixed/reason: every outcome dict here carries
        # it, and a restart or an audit should see that a recorded repair
        # actually converged -- the runtime agent's verdict especially, which
        # is the last verification pass the build makes (audit MRT-01/MRT-10).
        program["repairs"] = {
            k: {"ok": bool(v.get("ok", False)) if isinstance(v, dict) else False,
                "fixed": v.get("fixed", []) if isinstance(v, dict) else [],
                "reason": v.get("reason", "") if isinstance(v, dict) else ""}
            for k, v in repairs.items() if isinstance(v, dict)
        }
        projects.write_json(project.program_path, program)
    live = next((s.detail for s in steps if s.name == "serve" and s.ok), "")
    # MRT-10: the agent's restart may have moved the site to a fresh boot --
    # the live URL is what is serving NOW, not what the serve step recorded.
    _state_now = runtime.status(src)
    if _state_now.get("running") and _state_now.get("url"):
        live = _state_now["url"]
    return {
        "ok": ok,
        "steps": [{"name": s.name, "ok": s.ok, "detail": s.detail}
                  for s in steps],
        "failed": next((s.name for s in steps if not s.ok), ""),
        "reason": next((s.detail for s in steps if not s.ok), ""),
        "url": live,
        "repairs": repairs,
    }
