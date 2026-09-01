"""
Where one project lives on disk.

The engine keeps its build state -- proposal, blueprint, program -- under a
workspace directory, and the editor writes the generated tree under a root.
Standalone, both were one directory shared by whatever happened to be building
at the time. A CMS builds more than one site, so each one gets its own:

    ~/.lazarus/projects/<slug>/
        project.json     slug, display name, created time
        session.json     conversation state (owned by modules.session)
        engine/          proposal.json, blueprint.json, program.json
        src/             the generated project tree -- the Editor root

`activate()` points `engine.paths` at that project's `engine/`, so the stage
functions write where they belong without every caller threading paths through
by hand.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

from ..engine import paths

PROJECTS_DIRNAME = "projects"
CURRENT_POINTER = ".current"

_SLUG_MAX = 48

# Names Windows refuses to use for a directory, whatever the filesystem says.
_RESERVED = {"con", "prn", "aux", "nul", "clock$"}
_RESERVED |= {f"com{i}" for i in range(1, 10)}
_RESERVED |= {f"lpt{i}" for i in range(1, 10)}


def slugify(name: str) -> str:
    """
    An ASCII directory name derived from a project name, stably.

    Persian survives `str.isalnum`, so a naive filter would hand back a Persian
    directory name -- and then pass it to `npm` and `pip` as a `cwd`, which is
    where non-ASCII paths start failing in ways that are miserable to diagnose.
    So the slug is ASCII or it is a hash: the same name always maps to the same
    slug, which is what lets a user ask for the same site twice and get the
    project they already have rather than a second empty one.
    """
    text = (name or "").strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:_SLUG_MAX].strip("-")
    if not slug or slug in _RESERVED:
        digest = hashlib.sha1((name or "").encode("utf-8")).hexdigest()[:8]
        slug = f"site-{digest}" if not slug else f"{slug}-{digest}"
    return slug


class Project:
    """One project's directories. Creating this does not touch the disk."""

    def __init__(self, root: Path, *, name: str = ""):
        self.root = Path(root)
        self.slug = self.root.name
        self._name = name

    # ===== layout =====

    @property
    def engine_dir(self) -> Path:
        return self.root / "engine"

    @property
    def src(self) -> Path:
        """The Editor root: everything the model writes lands under here."""
        return self.root / "src"

    @property
    def session_path(self) -> Path:
        return self.root / "session.json"

    @property
    def meta_path(self) -> Path:
        return self.root / "project.json"

    @property
    def proposal_path(self) -> Path:
        return self.engine_dir / "proposal.json"

    @property
    def blueprint_path(self) -> Path:
        return self.engine_dir / "blueprint.json"

    @property
    def program_path(self) -> Path:
        return self.engine_dir / "program.json"

    @property
    def name(self) -> str:
        """The display name. Falls back to the slug if no metadata was saved."""
        if not self._name:
            self._name = self._read_meta().get("name", "") or self.slug
        return self._name

    # ===== disk =====

    def create(self, *, name: str = "") -> "Project":
        """Make the directories. Safe to call on a project that exists."""
        self.engine_dir.mkdir(parents=True, exist_ok=True)
        self.src.mkdir(parents=True, exist_ok=True)
        if name:
            self._name = name
        if not self.meta_path.exists():
            self._write_meta({
                "slug": self.slug,
                "name": self._name or self.slug,
                "created": time.time(),
            })
        return self

    def exists(self) -> bool:
        return self.meta_path.exists()

    def set_name(self, name: str) -> None:
        """
        Record the display name, leaving the slug alone.

        The slug is fixed when the directory is made, which is before anyone
        knows what the project is called -- the name arrives with the proposal,
        several minutes and one API stage later. Renaming the directory then
        would invalidate every path already open on it, so only the label moves.
        """
        if not name or name == self._name:
            return
        self._name = name
        meta = self._read_meta()
        meta["name"] = name
        self._write_meta(meta)

    def activate(self) -> "Project":
        """
        Point the engine's artifact paths at this project.

        `paths.artifact()` is read at call time by the stage functions, so this
        is enough for anything that takes an explicit path *and* for the few
        module-level defaults bound at import -- those were bound before any
        project existed, which is exactly why every caller here passes paths in
        explicitly rather than trusting them.
        """
        self.engine_dir.mkdir(parents=True, exist_ok=True)
        paths.set_workspace(str(self.engine_dir))
        return self

    def _read_meta(self) -> dict:
        try:
            data = json.loads(self.meta_path.read_text("utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        return data if isinstance(data, dict) else {}

    def _write_meta(self, data: dict) -> None:
        write_json(self.meta_path, data)

    def __repr__(self) -> str:
        return f"Project({self.slug!r})"


# ===== module-level helpers =====

def projects_dir(config) -> Path:
    return Path(config.base_dir) / PROJECTS_DIRNAME


def get(config, name: str) -> Project:
    """The project for a display name, created if it is not there yet."""
    slug = slugify(name)
    project = Project(projects_dir(config) / slug, name=name)
    return project.create(name=name)


def load(config, slug: str) -> Project | None:
    """An existing project by slug, or None. Rejects anything but a slug."""
    if not slug or slug != slugify(slug):
        return None
    project = Project(projects_dir(config) / slug)
    return project if project.exists() else None


def listing(config) -> list[Project]:
    """Every project, newest first."""
    base = projects_dir(config)
    if not base.is_dir():
        return []
    found = []
    for entry in sorted(base.iterdir()):
        if not entry.is_dir():
            continue
        project = Project(entry)
        if project.exists():
            found.append(project)
    found.sort(key=lambda p: p._read_meta().get("created", 0), reverse=True)
    return found


def set_current(config, project: Project) -> None:
    """
    Remember which project the chat is talking about.

    A pointer file rather than a config key: `config.data` is written by the
    settings page from the request thread while a build thread is running, and
    a slug is not worth the read-modify-write race.
    """
    base = projects_dir(config)
    base.mkdir(parents=True, exist_ok=True)
    tmp = base / (CURRENT_POINTER + ".tmp")
    tmp.write_text(project.slug, "utf-8")
    tmp.replace(base / CURRENT_POINTER)


def current(config) -> Project | None:
    """The project the chat is talking about, or None on a fresh install."""
    pointer = projects_dir(config) / CURRENT_POINTER
    try:
        slug = pointer.read_text("utf-8").strip()
    except OSError:
        return None
    return load(config, slug)


def write_json(path, data) -> None:
    """
    Atomic JSON write, shared by the modules that keep state per project.

    Same discipline as `core.config.save` and the engine's own writers: a build
    that dies mid-write must not leave a half-written session or program behind,
    because the next request would read it and fail to resume.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), "utf-8")
    tmp.replace(path)


def read_json(path, default=None):
    """JSON from disk, or `default` if it is missing or corrupt."""
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except (OSError, json.JSONDecodeError):
        return default
