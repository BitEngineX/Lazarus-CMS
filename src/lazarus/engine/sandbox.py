"""Process confinement for generated code (MRT-03 core).

The executor runs model-written Python/Node, pip installs and npm lifecycles
with the host user's full powers today -- the audit (MRT-03, P0) proved pip
hooks, npm lifecycle scripts and test/launcher execution all reach the host
unchecked. This module is the enforcement core those call sites will use:

  * **credential hygiene** -- the child env is rebuilt, not inherited: every
    name that smells like a credential (key/token/secret/pass/auth/cookie)
    or a proxy endpoint is dropped, and only an explicit operational
    allowlist survives -- a pip hook cannot phone home with the operator's
    provider key even before egress is cut.
  * **network isolation** -- on Linux, the child runs in a fresh user +
    mount + network namespace (unshare(2) after fork, where the child is
    single-threaded and the operation is unprivileged). The new network
    namespace has no routes: egress is deny-by-default. The user namespace
    maps "root" onto the invoking uid, gaining no host privilege.
  * **resource bounds** -- rlimits for CPU, address space, processes and
    file size, always applied; a host whose own limits are tighter wins.

Backends: ``namespace`` (Linux, tested) falls back to ``rlimits``. spawn()
fails closed: a caller that demands network isolation gets
SandboxUnavailable on a host without namespaces, never an unprotected child.

Wiring spawn() into the executor/toolchain cycle is deliberately NOT here:
that step touches the RUN-owned process blocks and merges only with RUN's
review (contracts in prompts/team-SEC.md).
"""
from __future__ import annotations

import ctypes
import ctypes.util
import os
import resource
import subprocess
import sys
from dataclasses import dataclass

# unshare(2) flags, linux/sched.h.
CLONE_NEWNS = 0x00020000
CLONE_NEWUSER = 0x10000000
CLONE_NEWNET = 0x40000000

# Any env name containing one of these never reaches a sandboxed child.
_CRED_MARKERS = ("key", "token", "secret", "passwd", "password", "auth",
                 "credential", "cookie", "proxy")

# The only variables a sandboxed child needs to find its binaries and speak
# UTF-8; everything else is rebuilt by the caller when truly needed.
DEFAULT_ENV_KEEP = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "SHELL",
                    "TERM")


class SandboxUnavailable(RuntimeError):
    """The requested isolation cannot be provided on this host."""


@dataclass(frozen=True)
class SandboxPolicy:
    """What a sandboxed child may do; everything not listed is refused."""

    allow_network: bool = False
    max_cpu_seconds: int = 600
    max_memory_bytes: int = 2 * 1024 ** 3
    max_processes: int = 64
    max_file_bytes: int = 256 * 1024 ** 2
    env_keep: tuple = DEFAULT_ENV_KEEP


_LIBC = None
_BACKEND: str | None = None


def _libc():
    global _LIBC
    if _LIBC is None:
        path = ctypes.util.find_library("c") or "libc.so.6"
        _LIBC = ctypes.CDLL(path, use_errno=True)
    return _LIBC


def _unshare(flags: int) -> None:
    if _libc().unshare(ctypes.c_int(flags)) != 0:
        raise OSError(ctypes.get_errno(), "unshare failed")


def backend() -> str:
    """``namespace`` when unprivileged user/network namespaces work here
    *including* the root-to-self uid map, else ``rlimits``. Probed once, in
    a throwaway child (fork copies only the calling thread, which is exactly
    what unshare(CLONE_NEWUSER) needs). Some hardened runtimes allow
    unshare(2) but reject the map writes with EPERM -- a namespaced child
    without a map would own files as nobody(65534) and break the build
    workflow, so that combination counts as NOT usable."""
    global _BACKEND
    if _BACKEND is None:
        usable = False
        if sys.platform == "linux" and hasattr(os, "fork"):
            try:
                pid = os.fork()
            except OSError:
                pid = None
            if pid == 0:
                code = 1
                try:
                    _unshare(CLONE_NEWUSER | CLONE_NEWNET | CLONE_NEWNS)
                    _map_root_to_self()
                    code = 0
                except Exception:
                    code = 2
                finally:
                    os._exit(code)
            if pid:
                _, status = os.waitpid(pid, 0)
                usable = os.waitstatus_to_exitcode(status) == 0
        _BACKEND = "namespace" if usable else "rlimits"
    return _BACKEND


def _map_root_to_self() -> None:
    """Inside the new user namespace, name uid 0 -- mapped to the invoking
    user. No real privilege: capabilities inside the namespace do not reach
    the host, but paths stay sensibly owned and tools that insist on root
    keep running. Raises on a runtime that refuses the map writes, so the
    caller never keeps a half-isolated child."""
    uid, gid = os.getuid(), os.getgid()
    with open("/proc/self/setgroups", "w") as handle:
        handle.write("deny")
    with open("/proc/self/uid_map", "w") as handle:
        handle.write(f"0 {uid} 1\n")
    with open("/proc/self/gid_map", "w") as handle:
        handle.write(f"0 {gid} 1\n")


def _preexec(policy: SandboxPolicy) -> None:
    """Runs in the forked, single-threaded child: isolate, then bound.
    Isolation only when the cached probe proved the FULL sequence works; on
    an rlimits-only host the child stays unnamespaced (spawn() refuses the
    call when the caller demanded isolation) -- that residual is flagged in
    the module docstring and reviewed with RUN before wiring.
    """
    if not policy.allow_network and backend() == "namespace":
        _unshare(CLONE_NEWUSER | CLONE_NEWNET | CLONE_NEWNS)
        _map_root_to_self()
        # The fresh network namespace has no interfaces beyond a down
        # loopback and no routes: egress is gone, and bringing it up needs
        # CAP_NET_ADMIN over a host stack the namespace does not own.
    limits = (
        (resource.RLIMIT_CPU, policy.max_cpu_seconds),
        (resource.RLIMIT_AS, policy.max_memory_bytes),
        (resource.RLIMIT_NPROC, policy.max_processes),
        (resource.RLIMIT_FSIZE, policy.max_file_bytes),
    )
    for what, bound in limits:
        try:
            hard = resource.getrlimit(what)[1]
            # Never try to raise the host's hard ceiling; tightening is the
            # whole point, a host that is already tighter wins.
            cap = min(bound, hard) if hard != resource.RLIM_INFINITY else bound
            resource.setrlimit(what, (cap, cap if hard == resource.RLIM_INFINITY
                                      else hard))
        except (ValueError, OSError):
            pass


def preexec_for(policy: SandboxPolicy):
    """Public preexec hook for callers that drive subprocess themselves.

    The wiring slice (MRT-03 2/2) runs its own ``subprocess.run``/``Popen``
    through the same child setup ``spawn`` uses: pass this as
    ``preexec_fn`` alongside an ``env=child_env(policy)``. Returns None on
    platforms without fork, where subprocess refuses preexec anyway.
    """
    if not hasattr(os, "fork"):
        return None
    return lambda: _preexec(policy)


def child_env(policy: SandboxPolicy, base: dict | None = None) -> dict:
    """A fresh environment for the child: operational variables only.

    Credential-shaped names are dropped before any allowlist is consulted,
    so a leaked ``*API_KEY`` in the parent env cannot reach a pip hook, an
    npm lifecycle script, or a test runner -- and ``*_PROXY`` cannot become
    an exfiltration channel either.
    """
    source = dict(os.environ if base is None else base)
    env = {}
    for name, value in source.items():
        lowered = name.lower()
        if any(marker in lowered for marker in _CRED_MARKERS):
            continue
        if name in policy.env_keep:
            env[name] = value
    env.setdefault("HOME", "/tmp")
    env.setdefault("TMPDIR", "/tmp")
    return env


def spawn(policy: SandboxPolicy, argv, *, cwd=None, stdout=None, stderr=None,
          stdin=None, require_network_isolation=False) -> subprocess.Popen:
    """Popen with the policy applied inside the child.

    Fails closed: ``require_network_isolation=True`` with a host that has no
    namespace backend raises SandboxUnavailable instead of starting the
    child unprotected. The child leads its own process group
    (``start_new_session``), so the caller can end the whole tree, not just
    the direct child.
    """
    if (require_network_isolation and not policy.allow_network
            and backend() != "namespace"):
        raise SandboxUnavailable(
            "network isolation requested but this host has no namespace "
            "backend; refusing to start the child unprotected")
    return subprocess.Popen(
        argv, cwd=cwd, env=child_env(policy),
        stdout=stdout, stderr=stderr, stdin=stdin,
        start_new_session=True,
        preexec_fn=lambda: _preexec(policy))
