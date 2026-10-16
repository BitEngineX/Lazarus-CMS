"""
MRT-06 -- two different long names must never land in one project directory.

The audit's repro: `slugify` truncates to 48 characters, so two distinct
names that agree on their first 48 normalized characters (`a`*48 + `x` and
`a`*48 + `y`) map to the SAME slug -- and the second `get()` reuses the
first project's tree: its blueprint, its venv, its built site. Two separate
requests sharing one output directory is an isolation break, not a nicety.

The fix keeps the two guarantees the slug already carried -- stable (the
same name maps to the same project) and ASCII -- and adds the third: an
identity check at collision time. The full (untruncated) normalized name is
hashed into the project metadata; when a `get()` lands on an existing
directory whose identity differs, the slug is disambiguated with the full
name's digest instead of silently adopting someone else's tree.
"""
import hashlib
import re

from lazarus.modules import projects


def _long_name(tail: str) -> str:
    """A name whose normalized form is well past the 48-char slug cap."""
    return "a" * 48 + tail


class FakeConfig:
    def __init__(self, base):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": "k", "model": "m"}}


# ─────────────────────────── the collision itself ──────────────────────────


def test_two_long_names_sharing_their_prefix_get_different_projects(tmp_path):
    first = projects.get(FakeConfig(tmp_path), _long_name("-alpha"))
    second = projects.get(FakeConfig(tmp_path), _long_name("-beta"))
    assert first.slug != second.slug, (
        f"two different names collapsed onto {first.slug!r} -- the audit's bug")
    assert first.src != second.src


def test_their_files_never_meet(tmp_path):
    """Isolation, not just distinct slugs: writes stay in their own tree."""
    first = projects.get(FakeConfig(tmp_path), _long_name("-alpha"))
    second = projects.get(FakeConfig(tmp_path), _long_name("-beta"))
    probe_a = first.src / "marker.txt"
    probe_b = second.src / "marker.txt"
    probe_a.write_text("a", encoding="utf-8")
    probe_b.write_text("b", encoding="utf-8")
    assert probe_a.read_text(encoding="utf-8") == "a"
    assert probe_b.read_text(encoding="utf-8") == "b"


def test_a_third_request_with_the_second_name_reuses_the_second_project(tmp_path):
    """Disambiguation is deterministic -- no third directory for the same name."""
    second_name = _long_name("-beta")
    projects.get(FakeConfig(tmp_path), _long_name("-alpha"))
    once = projects.get(FakeConfig(tmp_path), second_name)
    twice = projects.get(FakeConfig(tmp_path), second_name)
    assert once.slug == twice.slug


# ─────────────────── the stability the slug already had ────────────────────


def test_the_same_name_still_maps_to_the_same_project(tmp_path):
    a = projects.get(FakeConfig(tmp_path), _long_name("-alpha"))
    b = projects.get(FakeConfig(tmp_path), _long_name("-alpha"))
    assert a.slug == b.slug


def test_a_short_name_is_untouched(tmp_path):
    """Names that fit stay exactly as slugify always made them."""
    p = projects.get(FakeConfig(tmp_path), "My Shop!")
    assert p.slug == "my-shop"


def test_slugify_itself_is_unchanged():
    """The pure function keeps its contract; identity lives in get()."""
    assert projects.slugify("My Site") == "my-site"
    assert projects.slugify("") .startswith("site-")


# ───────────────────── the identity is on the record ───────────────────────


def test_the_metadata_carries_the_full_name_identity(tmp_path):
    p = projects.get(FakeConfig(tmp_path), _long_name("-alpha"))
    meta = p._read_meta()
    normalized = re.sub(r"[^a-z0-9]+", "-", _long_name("-alpha")).strip("-")
    expected = hashlib.sha1(normalized.encode("utf-8")).hexdigest()[:12]
    assert meta.get("name_key") == expected


def test_a_legacy_directory_with_the_same_name_is_reused(tmp_path):
    """
    Projects created before the fix have no name_key. A request for the
    same name still finds them; the display name recorded in their meta
    is the identity of last resort.
    """
    config = FakeConfig(tmp_path)
    slug = projects.slugify(_long_name("-alpha"))
    legacy = projects.Project(projects.projects_dir(config) / slug,
                              name=_long_name("-alpha")).create(
                                  name=_long_name("-alpha"))
    # strip the key to simulate a pre-fix project
    meta = legacy._read_meta()
    meta.pop("name_key", None)
    legacy._write_meta(meta)

    again = projects.get(config, _long_name("-alpha"))
    assert again.slug == slug


# ────────────────────────────── round trips ────────────────────────────────


def test_a_disambiguated_slug_round_trips_through_load(tmp_path):
    config = FakeConfig(tmp_path)
    first = projects.get(config, _long_name("-alpha"))
    second = projects.get(config, _long_name("-beta"))
    assert projects.load(config, second.slug) is not None
    assert projects.load(config, second.slug).slug == second.slug
    assert projects.load(config, first.slug) is not None
