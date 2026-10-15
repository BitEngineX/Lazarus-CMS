"""Lazarus - AI-Powered CMS entry point."""
import argparse
import os

from . import __version__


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


def main():
    parser = argparse.ArgumentParser(prog="lazarus", description="AI-Powered CMS")
    parser.add_argument("--host", default="127.0.0.1",
                        help="bind address (default: 127.0.0.1, use 0.0.0.0 to expose)")
    parser.add_argument("--port", type=int, default=5000, help="port (default: 5000)")
    parser.add_argument("--version", action="version",
                        version=f"lazarus-cms {__version__}")
    args = parser.parse_args()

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
