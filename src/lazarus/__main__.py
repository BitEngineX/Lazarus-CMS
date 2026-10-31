"""Lazarus - AI-Powered CMS entry point."""
import argparse
import os

from . import __version__


def _bind_gate(host: str, allow_insecure: bool) -> bool:
    """Whether this --host may boot the built-in dev servers directly.

    Anything beyond loopback puts the session cookie, the CSRF token and
    every chat word on the network in plaintext (WEBCLI-02): Werkzeug has
    no TLS and the session cookie ships without Secure over plain http.
    The supported production contract is loopback plus a TLS reverse proxy
    in front; binding wider is refused unless explicitly acknowledged for
    this one run with --expose-insecure.
    """
    if host in ("127.0.0.1", "localhost", "::1"):
        return True
    return allow_insecure


def _debug_allowed(host: str, debug: bool) -> bool:
    """Whether the Werkzeug debugger may run for this host.

    The debugger is a remote code execution hole: it lets anyone who can reach
    the port run Python in this process. On loopback that is the developer's
    own machine, which is the only place the flag is meant for. Anywhere else
    the flag is refused rather than obeyed.
    """
    if not debug:
        return False
    return host in ("127.0.0.1", "localhost", "::1")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lazarus", description="AI-Powered CMS",
        epilog="Trust model: this app serves a SINGLE trusted administrator. "
               "There is no user/tenant separation -- every authenticated "
               "session shares the history, jobs, config and output. Keep "
               "the instance private (audit finding WEBCLI-09).")
    parser.add_argument("--host", default="127.0.0.1",
                        help="bind address (default: 127.0.0.1; anything "
                             "beyond loopback needs --expose-insecure)")
    parser.add_argument("--port", type=int, default=5000, help="port (default: 5000)")
    parser.add_argument("--expose-insecure", action="store_true",
                        help="allow a non-loopback bind despite plain-HTTP "
                             "transport (no TLS, no Secure cookie). The "
                             "supported contract is loopback + TLS proxy.")
    parser.add_argument("--version", action="version",
                        version=f"lazarus-cms {__version__}")
    # CLI-WIPE: subcommands are optional -- no subcommand means the
    # historical serve behavior, so every existing invocation keeps
    # working verbatim.
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    wipe_p = sub.add_parser(
        "wipe", aliases=("purge", "factory-reset"),
        help="erase every trace of this install (factory reset)",
        description="Remove ~/.lazarus (config, API keys, session secret, "
                    "memory, output, projects, build state) so a reinstall "
                    "starts virgin. Old browser cookies die with the "
                    "session secret that signed them.")
    wipe_p.add_argument("--yes", "-y", action="store_true",
                        help="skip the interactive confirmation")
    wipe_p.add_argument("--dry-run", action="store_true",
                        help="list what would be deleted and stop")
    wipe_p.add_argument(
        "--deep", nargs="*", default=None, metavar="ROOT",
        help="also sweep in-project artifacts (.lazarus/, "
             ".lazarus-publish.json, .lazarus-serve.*) under these roots "
             "-- sites that were moved out of ~/.lazarus/output")
    wipe_p.add_argument(
        "--uninstall", action="store_true",
        help="after wiping, also run: pip uninstall lazarus-cms")
    return parser


def main():
    parser = _build_parser()
    args = parser.parse_args()

    if args.command in ("wipe", "purge", "factory-reset"):
        # Wipe never imports Flask or the web layer: it must work even
        # when the rest of the package is half-uninstalled or broken.
        from .core.wipe import run as run_wipe
        raise SystemExit(run_wipe(
            dry_run=args.dry_run, assume_yes=args.yes,
            deep_roots=args.deep, uninstall=args.uninstall))

    if not _bind_gate(args.host, args.expose_insecure):
        print()
        print(f"  ✋ Refusing to bind {args.host} without TLS.")
        print("     The built-in server speaks plain HTTP: the session cookie,")
        print("     CSRF token and chat text would cross the network unencrypted")
        print("     (independent audit finding WEBCLI-02).")
        print()
        print("     Supported contract: keep the default 127.0.0.1 and put a TLS")
        print("     reverse proxy (nginx/caddy) in front.")
        print("     To accept the risk for this run only: --expose-insecure")
        print()
        raise SystemExit(2)

    from .core.config import Config
    from .web.app import create_app, start_output_app

    config = Config()
    is_first = config.data.get("is_first_run", False)
    generated_password = getattr(config, "generated_password", None)
    config.save()

    app = create_app()
    # Generated content gets its own origin (T1.2): the admin app never
    # serves output files, so a model-written page cannot reach the admin
    # API same-origin. The URL lands in app.config for the templates.
    # admin_port feeds the output CSP's frame-ancestors (FD): the chat page's
    # preview iframe is the one embedder allowed to frame the output origin.
    output_url = start_output_app(config, host=args.host, admin_port=args.port)
    app.config["OUTPUT_URL"] = output_url

    print()
    print("╔═══════════════════════════════════════╗")
    print(f"║   🔧 L A Z A R U S   v{__version__:<15}║")
    print("║   AI-Powered CMS                      ║")
    print("╚═══════════════════════════════════════╝")
    print()

    if is_first and generated_password:
        print("  ⚠️  FIRST RUN — Setup Required!")
        print()
        print("  Use these credentials once, then set your own:")
        print(f"  👤 Username:   {config.data['username']}")
        print(f"  🔑 Password:   {generated_password}")
        print()
        print("  ⚠️  This password is shown ONLY now and is NOT saved anywhere.")
        print()

    shown_host = "localhost" if args.host in ("127.0.0.1", "0.0.0.0") else args.host
    print(f"  🌐 Site:       http://{shown_host}:{args.port}")
    print(f"  ⚙️  Admin:      http://{shown_host}:{args.port}/admin")
    if output_url:
        print(f"  🖼  Output:     {output_url}")
    else:
        print("  🖼  Output:     not running — no free port in "
              f"{5200}-{5299}; built sites are unreachable")
    if not is_first:
        print(f"  👤 Username:   {config.data['username']}")
        print("  🔑 Password:   (hashed — use the one you set)")
    if args.host == "0.0.0.0":
        print()
        print("  ⚠️  Bound to 0.0.0.0 — reachable from the network.")
        print("      Anyone who can reach this port sees the login page.")
        print("      Plain HTTP: the session cookie travels without Secure —")
        print("      put a TLS reverse proxy in front for anything real.")
    print()
    print("  💡 Press Ctrl+C to stop")
    print()

    debug = os.environ.get("LAZARUS_DEBUG") == "1"
    if debug and not _debug_allowed(args.host, debug):
        print("  ⚠️  LAZARUS_DEBUG=1 is ignored: the debugger is refused on")
        print("      any host but loopback — it is a remote code execution hole.")
        print()
    app.run(host=args.host, port=args.port, debug=_debug_allowed(args.host, debug))


if __name__ == "__main__":
    main()
