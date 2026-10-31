"""
CLI-WIPE: the factory-reset command.

`lazarus wipe` erases every trace of a Lazarus install so that a
reinstall starts virgin. It is the one command whose whole job is to
undo the job of every other command, so it is written to be boring:

  * `~/.lazarus/` goes entirely -- config.json (the username, password
    hash, session secret_key, provider API keys, credential epoch),
    memory/ (conversations, facts), output/ (built sites), engine/ and
    projects/ (build state), guard.json + guard-global.json (rate-limit
    state), and every .lock/.broken/.tmp sibling those writers leave;
  * the engine workspace goes too when LAZARUS_WORKSPACE points it
    outside `~/.lazarus`;
  * with --deep ROOTS..., the artifacts a built site carries inside
    itself are swept from those roots: `.lazarus/` (editor journal,
    repair state), `.lazarus-publish.json`, `.lazarus-serve.json`,
    `.lazarus-serve.log`.

The Flask session cookie is signed with config.json's secret_key, so
deleting that file is what revokes every old browser cookie: the
reinstalled Lazarus mints a fresh key and each previous cookie fails
its signature -- the WEBCLI-05 revocation, one level stronger, because
the key itself no longer exists.

Two refusals keep the command honest. It refuses unsafe targets (the
filesystem root, the home directory, any ancestor of the home), and it
refuses to delete anything before an explicit confirmation -- `--yes`
for scripts, `--dry-run` to see the plan first. `--uninstall` finishes
the job by removing the package itself once the state is gone.

This module imports nothing but the standard library on purpose: the
wipe must work even when the rest of the package (Flask included) is
half-uninstalled or broken.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

# Every artifact a built site carries inside itself (toolchain.py's
# publish manifest, runtime.py's pidfile/serve log, editor.py's and
# repair.py's state dir). --deep looks for exactly these names and
# nothing else.
SITE_ARTIFACT_NAMES = (
    ".lazarus",
    ".lazarus-publish.json",
    ".lazarus-serve.json",
    ".lazarus-serve.log",
)

# Directories --deep walks through but never descends into: no build
# artifact of ours lives there, and they can hold tens of thousands of
# unrelated files.
_PRUNE_DIRS = {"node_modules", ".git", "__pycache__", "venv", ".venv",
               ".tox", ".mypy_cache", ".pytest_cache", "dist", "build"}

PACKAGE_NAME = "lazarus-cms"


# ── where state lives ─────────────────────────────────────────────────

def lazarus_home() -> Path:
    """The state directory (~/.lazarus), honoring $HOME."""
    return Path.home() / ".lazarus"


def override_workspace() -> Path | None:
    """The engine workspace when LAZARUS_WORKSPACE moved it elsewhere."""
    raw = os.environ.get("LAZARUS_WORKSPACE", "").strip()
    if not raw:
        return None
    return Path(os.path.abspath(os.path.expanduser(raw)))


def _is_inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False
    except OSError:
        return False


# ── the safety guard ──────────────────────────────────────────────────

def _is_unsafe(path: Path) -> str | None:
    """Why this target must never be deleted, or None when it is sane.

    The wipe deletes whole trees, so the guard is checked against the
    resolved path and refuses the filesystem root, the home directory
    itself and any ancestor of the home -- the three mistakes a bad
    environment variable or a bad expansion can produce.
    """
    try:
        resolved = path.resolve()
        home = Path.home().resolve()
    except OSError:
        return f"cannot resolve {path}"
    if resolved == Path(resolved.anchor):
        return "would delete the filesystem root"
    if resolved == home or resolved in home.parents:
        return "would delete the home directory (or an ancestor of it)"
    return None


# ── the plan ──────────────────────────────────────────────────────────

def _home_label(home: Path) -> str:
    """The state-directory label, naming what is actually inside.

    A wipe plan that only says "~/.lazarus" makes the user guess; the
    plan names the real entries (config.json, memory/, ...) so the
    dry-run shows exactly which secrets and artifacts would go.
    """
    try:
        entries = sorted(p.name for p in home.iterdir())
    except OSError:
        return "Lazarus state directory (~/.lazarus)"
    suffix = ", ".join(entries[:10]) + (", ..." if len(entries) > 10 else "")
    return f"Lazarus state directory (~/.lazarus: {suffix})"


def collect_targets(deep_roots=None) -> list[tuple[Path, str]]:
    """Everything a wipe would remove, as (path, label) pairs."""
    targets: list[tuple[Path, str]] = []
    home = lazarus_home()
    if home.exists() or home.is_symlink():
        targets.append((home, _home_label(home)))
    workspace = override_workspace()
    if (workspace is not None
            and (workspace.exists() or workspace.is_symlink())
            and not _is_inside(workspace, home)):
        targets.append((workspace,
                        "engine workspace ($LAZARUS_WORKSPACE)"))
    for root in deep_roots or []:
        targets.extend((path, "in-project artifact (--deep)")
                       for path in collect_deep(root))
    # One path, one line: a duplicate target would be reported (and
    # attempted) twice.
    unique: list[tuple[Path, str]] = []
    seen: set[str] = set()
    for path, label in targets:
        key = str(path)
        if key not in seen:
            seen.add(key)
            unique.append((path, label))
    return unique


def collect_deep(root) -> list[Path]:
    """Our artifacts under `root`, without descending into site trees.

    Only exact artifact names match, junk directories are pruned, and
    an artifact directory (`.lazarus/`) is a target but never a place
    to keep walking.
    """
    base = Path(os.path.abspath(os.path.expanduser(str(root))))
    if not base.exists() and not base.is_symlink():
        return []
    if base.name in SITE_ARTIFACT_NAMES:
        return [base]
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(
            base, topdown=True, followlinks=False):
        artifact_dirs = [d for d in dirnames if d in SITE_ARTIFACT_NAMES]
        dirnames[:] = [d for d in dirnames
                       if d not in _PRUNE_DIRS and d not in SITE_ARTIFACT_NAMES]
        found.extend(Path(dirpath) / name for name in artifact_dirs)
        found.extend(Path(dirpath) / name for name in filenames
                     if name in SITE_ARTIFACT_NAMES)
    return found


# ── the deletion ──────────────────────────────────────────────────────

def _tree_stats(path: Path) -> tuple[int, int]:
    """(files, bytes) under `path`, best effort."""
    files, size = 0, 0
    try:
        for child in path.rglob("*"):
            try:
                if child.is_file() and not child.is_symlink():
                    files += 1
                    size += child.stat().st_size
            except OSError:
                continue
    except OSError:
        pass
    return files, size


def _remove(path: Path, stats: dict) -> None:
    if path.is_symlink() or path.is_file():
        try:
            stats["bytes"] += path.stat().st_size
        except OSError:
            pass
        path.unlink()
        stats["files"] += 1
        return
    if path.is_dir():
        files, size = _tree_stats(path)
        shutil.rmtree(path)
        stats["files"] += files
        stats["dirs"] += 1
        stats["bytes"] += size
        return
    raise OSError(f"nothing to remove at {path}")


def _pip_uninstall() -> int:
    """Remove the package itself, after the state is already gone."""
    cmd = [sys.executable, "-m", "pip", "uninstall", "-y", PACKAGE_NAME]
    print(f"  $ {' '.join(cmd)}")
    try:
        proc = subprocess.run(cmd, check=False)
        return int(proc.returncode or 0)
    except OSError as exc:
        print(f"  ! pip could not run: {exc}")
        print(f"    finish by hand:  pip uninstall {PACKAGE_NAME}")
        return 1


# ── the command ───────────────────────────────────────────────────────

def run(dry_run: bool = False, assume_yes: bool = False,
        deep_roots=None, uninstall: bool = False) -> int:
    """Erase every trace of Lazarus state. Returns the exit code."""
    targets = collect_targets(deep_roots)
    print()
    print("  🧹 Lazarus factory reset")
    print()
    if not targets:
        print("  Nothing to remove — this install is already clean.")
        return 0 if not uninstall else _pip_uninstall()

    unsafe = [(path, why) for path, _ in targets
              if (why := _is_unsafe(path))]
    if unsafe:
        print("  ✋ Refusing to continue — these targets are not safe:")
        for path, why in unsafe:
            print(f"     {path}: {why}")
        print()
        print("     Fix LAZARUS_WORKSPACE / the --deep roots and try again.")
        return 2

    for path, label in targets:
        print(f"  🗑  {path}")
        print(f"       {label}")
    total = sum(1 for _ in targets)
    print()
    print(f"  {total} target(s). Wiping removes config, API keys, memory,")
    print("  built sites, projects, build state — everything.")

    if dry_run:
        print()
        print("  [dry-run] Nothing has been deleted.")
        return 0

    if not assume_yes:
        try:
            answer = input("  Type WIPE to confirm (anything else aborts): ")
        except (EOFError, KeyboardInterrupt):
            answer = ""
        if answer.strip().lower() not in ("wipe", "y", "yes"):
            print()
            print("  Aborted — nothing was deleted.")
            return 1

    stats = {"files": 0, "dirs": 0, "bytes": 0}
    failures: list[str] = []
    for path, _ in targets:
        try:
            _remove(path, stats)
        except OSError as exc:
            failures.append(f"{path}: {exc}")
    print()
    print(f"  ✅ Removed {stats['dirs']} directorie(s), "
          f"{stats['files']} file(s), {stats['bytes'] / 1024:.1f} KiB.")
    if failures:
        print("  ⚠️  Some targets could not be removed:")
        for line in failures:
            print(f"     {line}")
    print()
    print("  Fresh install contract: the next `lazarus` run is a first run —")
    print("  new credentials, new session secret. Every old browser cookie")
    print("  and every saved API key died with the config that signed it.")
    print()
    if uninstall:
        return _pip_uninstall()
    return 1 if failures else 0
