"""
MRT-03 wiring — the executor cycle runs generated code through the sandbox.

Slice 1 (PR #38) shipped the enforcement core: policy, child_env
scrubbing, namespace/rlimits backends, fail-closed spawn. This slice
wires it into the ONE chokepoint every build command already flows
through (`toolchain.run_command`) plus the site launcher's Popen.

The policy split follows what each class of child legitimately needs:

* installs (pip/npm) talk to the network by definition -- they get the
  scrubbed env and the rlimits, and no namespace, so they can still
  download;
* generated-code execution (venv creation, npm build lifecycle, the
  project's pytest) needs no egress -- it runs with
  `allow_network=False`, which on a namespace host means a fresh
  network namespace with no routes, and on an rlimits-only host degrades
  to rlimits exactly as the core documents (such hosts count as
  `rlimits` backend, the slice-1 probe decision);
* the generated site's launcher must be REACHABLE by the parent's smoke
  check, so it gets the scrubbed env + rlimits without a network
  namespace -- listening on loopback is its purpose.

Per the SEC<->RUN contract this wiring merges only with RUN's review;
the PR stays open until then.
"""
import sys

import pytest

from lazarus.engine import sandbox
from lazarus.engine.sandbox import SandboxPolicy
from lazarus.modules import runtime, toolchain


def test_run_command_scrubs_credentials_from_child_env(tmp_path):
    """A credential in the parent env cannot reach the child anymore."""
    import os
    os.environ["LAZARUS_WIRING_PROBE_KEY"] = "hunter2"
    try:
        code, output = toolchain.run_command(
            [sys.executable, "-c",
             "import os; print('LAZARUS_WIRING_PROBE_KEY' in os.environ)"],
            tmp_path, timeout=120)
    finally:
        os.environ.pop("LAZARUS_WIRING_PROBE_KEY", None)
    assert code == 0, output
    assert "True" not in output, \
        f"the credential leaked into the sandboxed child: {output!r}"


def test_run_command_applies_rlimits(tmp_path):
    """The child runs under the policy's address-space ceiling."""
    code, output = toolchain.run_command(
        [sys.executable, "-c",
         "import resource; print(resource.getrlimit(resource.RLIMIT_AS)[0])"],
        tmp_path, timeout=120)
    assert code == 0, output
    limit = int(output.strip().splitlines()[-1])
    assert limit <= 8 * 1024 ** 3, \
        f"the child's RLIMIT_AS is not the policy's: {limit}"


def test_run_command_output_contract_unchanged(tmp_path):
    """The seam keeps its (code, tail) contract for every existing caller."""
    code, output = toolchain.run_command(
        [sys.executable, "-c", "print('hello from the child')"],
        tmp_path, timeout=120)
    assert code == 0
    assert "hello from the child" in output


def test_policies_split_network_access():
    """Installs may egress; generated code may not."""
    assert toolchain.INSTALL_POLICY.allow_network is True
    assert toolchain.BUILD_POLICY.allow_network is False
    # Both scrub credential-shaped names regardless.
    env = sandbox.child_env(toolchain.INSTALL_POLICY,
                            {"LAZARUS_PROBE_TOKEN": "x", "PATH": "/usr/bin"})
    assert "LAZARUS_PROBE_TOKEN" not in env
    assert env["PATH"] == "/usr/bin"


def test_serve_launcher_policy_is_reachable_but_scrubbed():
    """The generated site's server must stay reachable by the smoke check,
    so no network namespace -- but its env is still rebuilt."""
    assert runtime.SERVE_POLICY.allow_network is True
    env = sandbox.child_env(runtime.SERVE_POLICY,
                            {"SECRET_SAUCE": "x", "PATH": "/usr/bin"})
    assert "SECRET_SAUCE" not in env


def test_preexec_for_is_safe_without_fork(monkeypatch):
    """Platforms without fork get no preexec (subprocess would refuse)."""
    import os
    monkeypatch.delattr(os, "fork", raising=False)
    assert sandbox.preexec_for(SandboxPolicy()) is None


def test_import_check_child_is_sandboxed(tmp_path, monkeypatch):
    """RUN review amendment: the import smoke test runs generated code, so
    its child inherits the SAME scrubbed env -- a credential in the parent
    cannot ride into the import probe anymore."""
    import os

    backend = tmp_path / "backend"
    backend.mkdir()
    (backend / "app.py").write_text(
        "import os, sys\n"
        "print('LEAK' if 'LAZARUS_IMPORT_PROBE_KEY' in os.environ "
        "else 'CLEAN')\n"
        "sys.exit(3)\n",
        encoding="utf-8")

    monkeypatch.setenv("LAZARUS_IMPORT_PROBE_KEY", "hunter2")
    step = runtime.import_check(tmp_path)
    assert not step.ok
    assert "LEAK" not in step.detail, \
        f"the credential leaked into the import probe: {step.detail!r}"
    assert "CLEAN" in step.detail
