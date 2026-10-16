"""MRT-03 core regression: the sandbox denies egress, scrubs credentials,
bounds resources, and fails closed when isolation cannot be honoured.

The audit (docs/audit/subreports/04-modules-runtime.md) watched generated
pip hooks, npm lifecycle scripts and test/launcher code run with the host
user's full environment and network. The sandbox core in
lazarus.engine.sandbox is the enforcement primitive those call sites will
adopt; these tests pin its own guarantees before any wiring lands.
"""
import json
import os
import resource
import subprocess
import sys

import pytest

from lazarus.engine import sandbox

CHILD = [sys.executable, "-c"]


def test_credential_shaped_env_never_reaches_the_child():
    """The audit's exfiltration class: a pip/npm child inheriting the
    operator's provider key, or an *_PROXY as a quiet exfil channel."""
    policy = sandbox.SandboxPolicy()
    base = {"PATH": os.environ.get("PATH", "/usr/bin"),
            "LANG": "C.UTF-8",
            "GLM_API_KEY": "sk-operator-key",
            "PYPI_TOKEN": "pypi-secret",
            "DB_PASSWORD": "hunter2",
            "AUTH_HEADER": "Bearer x",
            "HTTP_PROXY": "http://attacker.invalid:8080",
            "MY_COOKIE": "session-cookie",
            "HOME": "/home/operator"}
    env = sandbox.child_env(policy, base)
    blob = json.dumps(env)
    for forbidden in ("sk-operator-key", "pypi-secret", "hunter2",
                      "Bearer x", "attacker.invalid", "session-cookie"):
        assert forbidden not in blob
    assert env["PATH"] == base["PATH"]
    assert env["HOME"] == "/tmp"


def test_rlimits_bind_the_child():
    policy = sandbox.SandboxPolicy(max_cpu_seconds=7, max_memory_bytes=2 ** 30)
    probe = ("import json,resource;print(json.dumps({"
             "'cpu':resource.getrlimit(resource.RLIMIT_CPU)[0],"
             "'mem':resource.getrlimit(resource.RLIMIT_AS)[0]}))")
    out = subprocess.run(
        CHILD + [probe], capture_output=True, text=True, timeout=60,
        env=sandbox.child_env(policy), start_new_session=True,
        preexec_fn=lambda: sandbox._preexec(policy))
    assert out.returncode == 0, out.stderr
    limits = json.loads(out.stdout)
    assert limits["cpu"] == 7
    assert limits["mem"] == 2 ** 30


@pytest.mark.skipif(sandbox.backend() != "namespace",
                    reason="needs unprivileged user/network namespaces")
def test_namespaced_child_has_no_routes_and_mapped_root(tmp_path):
    """Deny-by-default egress, structurally: a fresh network namespace has
    no interfaces beyond a down loopback and no routes at all. The user
    namespace maps root onto the invoking uid without host privilege."""
    policy = sandbox.SandboxPolicy()
    probe = ("import json,os;print(json.dumps({"
             "'uid':os.getuid(),"
             "'routes':open('/proc/net/route').read(),"
             "'devices':os.listdir('/sys/class/net')}))")
    proc = sandbox.spawn(policy, CHILD + [probe], stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, require_network_isolation=True)
    out, err = proc.communicate(timeout=60)
    assert proc.returncode == 0, err
    facts = json.loads(out)
    assert facts["uid"] == 0                      # mapped root, not host root
    assert facts["routes"] == ""                  # nothing to route through
    assert facts["devices"] == ["lo"]             # and loopback is down


@pytest.mark.skipif(sandbox.backend() != "namespace",
                    reason="only meaningful without a namespace backend")
def test_network_allowed_policy_skips_isolation():
    policy = sandbox.SandboxPolicy(allow_network=True)
    probe = ("import json,os;print(json.dumps({"
             "'uid':os.getuid(),"
             "'routes':open('/proc/net/route').read()}))")
    proc = sandbox.spawn(policy, CHILD + [probe], stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE)
    out, err = proc.communicate(timeout=60)
    assert proc.returncode == 0, err
    facts = json.loads(out)
    assert facts["uid"] == os.getuid()            # same user namespace as host


def test_fails_closed_without_a_namespace_backend(monkeypatch):
    """No namespace backend + isolation demanded -> refusal, never an
    unprotected child. This is the MRT-03 contract, not a preference."""
    monkeypatch.setattr(sandbox, "backend", lambda: "rlimits")
    with pytest.raises(sandbox.SandboxUnavailable):
        sandbox.spawn(sandbox.SandboxPolicy(), ["/bin/true"],
                      require_network_isolation=True)


def test_backend_probe_is_cached():
    assert sandbox.backend() == sandbox.backend()
