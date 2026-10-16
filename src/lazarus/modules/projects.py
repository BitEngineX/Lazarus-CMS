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

from ..core.atomic import atomic_write_text
from ..engine import paths

PROJECTS_DIRNAME = "projects"
CURRENT_POINTER = ".current"

_SLUG_MAX = 48
# MRT-06: a disambiguated slug is the 48-char prefix, a hyphen and the
# 12-char name digest -- 61 characters. The shape check `load` applies must
# admit that form while still refusing anything that is not a plain ASCII
# slug (the old `slug == slugify(slug)` round-trip silently rejected every
# hash-suffixed slug, because slugify truncates the digest off again).
_SLUG_SHAPE = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")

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
                # MRT-06: the lossless identity of the FULL name -- the slug
                # is a 48-char truncation and two different names can agree
                # on it. Existing metadata is never rewritten, so a project
                # created before this key existed simply keeps its shape.
                "name_key": _name_key(self._name or self.slug),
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


def _name_key(name: str) -> str:
    """
    The identity of a project name, over its FULL normalized text (MRT-06).

    The slug is a 48-character truncation, so it is a lossy key: two distinct
    names can agree on it. This is the lossless twin -- the same normalization
    slugify applies, minus the truncation, hashed. Recorded in the project's
    metadata at creation, it lets `get()` tell "the project you already have"
    from "a different request that happens to share your first 48 characters".
    """
    text = (name or "").strip().lower()
    normalized = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()[:12]


def _same_project(project: Project, name: str) -> bool:
    """
    Does an existing directory belong to this name?

    The metadata's `name_key` decides. Projects created before MRT-06 carry
    no key, so the recorded display name is the identity of last resort --
    a legacy project whose meta name matches is still the same project.
    A directory with no readable metadata is nobody's: refuse to adopt it.
    """
    meta = project._read_meta()
    key = meta.get("name_key")
    if key:
        return key == _name_key(name)
    recorded = meta.get("name") or ""
    return bool(recorded) and recorded == name


def get(config, name: str) -> Project:
    """
    The project for a display name, created if it is not there yet.

    MRT-06: the slug truncates at 48 characters, so two different long
    names can map to one slug. Landing on an existing directory is only
    "the same project again" when the recorded identity matches; anything
    else gets a disambiguated slug -- the truncated prefix plus the full
    name's digest -- so its files never meet the other project's.
    """
    slug = slugify(name)
    project = Project(projects_dir(config) / slug, name=name)
    if project.exists() and not _same_project(project, name):
        slug = f"{slug}-{_name_key(name)}"
        project = Project(projects_dir(config) / slug, name=name)
    return project.create(name=name)


def load(config, slug: str) -> Project | None:
    """
    An existing project by slug, or None. Rejects anything but a slug.

    The gate is structural (MRT-06): plain lowercase ASCII with hyphens,
    short enough to be a real directory name, never a reserved device
    name. That admits both the classic 48-char slugs and the hash-
    suffixed ones collision disambiguation produces, and refuses `..`,
    separators and every other path game in one regex.
    """
    if not slug or not _SLUG_SHAPE.match(slug) or slug in _RESERVED:
        return None
    project = Project(projects_dir(config) / slug)
    return project if project.exists() else None


def set_current(config, project: Project) -> None:
    """
    Remember which project the chat is talking about.

    A pointer file rather than a config key: `config.data` is written by the
    settings page from the request thread while a build thread is running, and
    a slug is not worth the read-modify-write race.

    The pointer is written through a unique 0600 temp file + replace (MRT-05):
    the fixed `.current.tmp` name let two concurrent requests replace each
    other's temp file, and one of them died on a FileNotFoundError on its way
    to a 500.
    """
    base = projects_dir(config)
    base.mkdir(parents=True, exist_ok=True)
    atomic_write_text(base / CURRENT_POINTER, project.slug)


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
    because the next request would read it and fail to resume. The temp is
    unique per write (MRT-05): a fixed `.tmp` name made two concurrent savers
    -- two chat requests in one WSGI worker -- collide on the same file.
    """
    atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False))


def read_json(path, default=None):
    """JSON from disk, or `default` if it is missing or corrupt."""
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except (OSError, json.JSONDecodeError):
        return default
