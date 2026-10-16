"""Packaging-gate structural locks (TDC-04 + TDC-05).

pytest runs against the working tree via ``pythonpath=src``, so a packaging
omission is invisible to it while everything stays green -- that is exactly
why TDC-05 required a real artifact gate in CI. These tests lock the *gate
itself*: the CI workflow must keep building/checking/installing/smoking the
artifacts, third-party actions must stay SHA-pinned (TDC-04), dependency
versions must stay locked by the constraints file, and the license metadata
must stay on the PEP 639 SPDX form before the 2027 setuptools deadline.

Everything here is offline and reads only tracked files.
"""

from __future__ import annotations

import re
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10: the dev extra ships tomli
    import tomli as tomllib  # type: ignore[no-redef]

REPO_ROOT = Path(__file__).resolve().parent.parent
CI_YML = REPO_ROOT / ".github" / "workflows" / "ci.yml"
CONSTRAINTS = REPO_ROOT / "requirements" / "ci-constraints.txt"
PYPROJECT = REPO_ROOT / "pyproject.toml"
GITIGNORE = REPO_ROOT / ".gitignore"

# Runtime deps whose behavior the suite depends on: CI must never float
# above a version a human reviewed.
MUST_BE_LOCKED = (
    "flask", "requests", "pytest", "build", "twine",
    "werkzeug", "jinja2", "urllib3",
)


def _ci_text() -> str:
    return CI_YML.read_text(encoding="utf-8")


def test_ci_actions_are_pinned_to_commit_shas() -> None:
    """TDC-04: no `uses:` may point at a mutable tag or branch.

    A retagged third-party action would silently change what runs in CI.
    Every reference must be `<owner>/<repo>@<40-hex-sha>`; the human-readable
    version lives in the trailing comment next to it.
    """
    uses = re.findall(r"uses:\s*(\S+)", _ci_text())
    assert uses, "no actions found in ci.yml -- gate disappeared?"
    for ref in uses:
        owner_repo, _, version = ref.partition("@")
        assert "/" in owner_repo, f"unexpected action ref: {ref}"
        assert re.fullmatch(r"[0-9a-f]{40}", version), (
            f"action ref is not SHA-pinned: {ref} -- mutable tags/branches "
            "let a retagged action change CI behavior (TDC-04)"
        )


def test_ci_runs_the_package_gate() -> None:
    """TDC-05: CI must build, check, install and smoke the real artifacts."""
    text = _ci_text()
    assert re.search(r"^  package:", text, re.M), "package job missing from ci.yml"
    for required, why in [
        (r"python -m build", "sdist+wheel build step"),
        (r"twine check --strict", "strict metadata check step"),
        (r"python -m venv .*wheel-venv", "fresh-venv install step"),
        (r"dist/\*\.whl", "installing the built wheel"),
        (r"lazarus --version", "CLI smoke step"),
        (r"Resource smoke", "resource smoke step"),
    ]:
        assert re.search(required, text), f"package gate lost its {why}"


def test_ci_installs_are_locked_by_the_constraints_file() -> None:
    """TDC-04: every CI pip install consumes the exact-version lock."""
    install_lines = [
        ln for ln in _ci_text().splitlines() if "pip install" in ln
    ]
    assert install_lines, "no pip install steps in ci.yml"
    for ln in install_lines:
        assert "-c requirements/ci-constraints.txt" in ln, (
            f"unlocked pip install in ci.yml: {ln.strip()} -- CI would float "
            "above the reviewed dependency tree (TDC-04)"
        )


def test_constraints_pin_every_version_the_suite_depends_on() -> None:
    """The lock file must pin exact versions for the deps that matter."""
    lines = [
        ln.strip() for ln in CONSTRAINTS.read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    pinned = set()
    for ln in lines:
        m = re.fullmatch(r"([A-Za-z0-9_.-]+)==([^\s]+)", ln)
        assert m, f"constraints entry is not an exact pin: {ln}"
        pinned.add(m.group(1).lower().replace("_", "-"))
    for dep in MUST_BE_LOCKED:
        assert dep in pinned, (
            f"{dep} is not locked in requirements/ci-constraints.txt -- "
            "CI runs would be irreproducible (TDC-04)"
        )


def test_pyproject_license_is_spdx_expression_with_license_files() -> None:
    """TDC-04: the deprecated `license = { text = ... }` table must stay gone.

    setuptools deprecates the table form with a removal deadline inside 2027;
    the PEP 639 SPDX string + license-files form is the migration.
    """
    project = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]
    assert project["license"] == "MIT", (
        "project.license must be the SPDX expression string (PEP 639) -- "
        f"got {project['license']!r}"
    )
    assert "LICENSE" in project["license-files"]


def test_build_backend_supports_the_spdx_license_form() -> None:
    """setuptools < 77 rejects PEP 639 metadata; the floor must stay >= 77."""
    build_system = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["build-system"]
    requires = build_system["requires"]
    assert any(
        req.replace(" ", "").startswith("setuptools>=77") for req in requires
    ), f"build backend floor dropped below PEP 639 support: {requires}"


def test_build_artifacts_are_gitignored() -> None:
    """dist/ and build/ must never be committed (the gate builds fresh)."""
    ignored = GITIGNORE.read_text(encoding="utf-8")
    assert re.search(r"^dist/$", ignored, re.M), "dist/ missing from .gitignore"
    assert re.search(r"^build/$", ignored, re.M), "build/ missing from .gitignore"
