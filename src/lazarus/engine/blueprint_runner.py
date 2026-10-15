"""
Lazarus Engine - blueprint command line.

Turns an approved proposal into the object-oriented design model in
json/blueprint.json. Thin shell around blueprint_engine; all the generation
logic lives there.

Run it as a module, from `src/`. The engine moved inside the `lazarus` package
when it was merged into the CMS, so its imports are relative and
`python blueprint_runner.py` now fails with "attempted relative import with no
known parent package" before it reaches a single line of its own code.

    python -m lazarus.engine.blueprint_runner
    python -m lazarus.engine.blueprint_runner --proposal a_proposal.json
    python -m lazarus.engine.blueprint_runner --max-calls 12   # stop at 12 calls
    python -m lazarus.engine.blueprint_runner                  # resumes there
    python -m lazarus.engine.blueprint_runner --only methods
    python -m lazarus.engine.blueprint_runner --validate-only  # free, no calls
    python -m lazarus.engine.blueprint_runner --quick          # Fast Mode: 1 call, <= 12 pages
"""

from __future__ import annotations

import argparse
import os
import sys
import time

# The Windows console defaults to cp1252 and dies on Persian output; the
# shared helper forces UTF-8 before anything prints.
from . import lib

lib.utf8_console()

from .blueprint_engine import (  # noqa: E402
    BLUEPRINT_PATH,
    QUICK_DEFAULT_MAX_CALLS,
    QUICK_DEFAULT_MAX_SECONDS,
    STAGES,
    blueprint_report,
    build_blueprint,
    load_blueprint,
    quick_blueprint,
    remaining_units,
    save_blueprint,
    validate,
)
from .lib import STATS, AIError  # noqa: E402
from .proposal_engine import PROPOSAL_PATH, load_proposal  # noqa: E402

RULE = "=" * 62


def _load(path: str) -> dict:
    if not os.path.exists(path):
        raise SystemExit(f"  No proposal at {path}")
    return load_proposal(path)


def show_report(data: dict) -> None:
    report = blueprint_report(data)
    source = data.get("source") or {}

    print("\n" + RULE)
    print(f'  {source.get("project_name") or "BLUEPRINT"}')
    print(RULE)
    print(f'  {report["modules"]} modules | {report["classes"]} classes '
          f'| {report["enums"]} enums')
    print(f'  {report["contracted"]}/{report["methods"]} methods with a full contract')
    print(f'  {report["tables"]} tables | {report["screens"]} screens '
          f'| {report["endpoints"]} endpoints | {report["use_cases"]} use cases')

    quick = report.get("quick")
    if quick:
        print(f'\n  FAST MODE: {quick["calls"]} call(s) '
              f'| {quick["seconds"]}s'
              f' | {"DEGRADED" if quick.get("degraded") else "complete"}')
        for reason in (quick.get("degraded_reasons") or [])[:6]:
            print(f'    ~ {reason}')

    validation = data.get("validation") or {}
    print(f'\n  Validation: {report["status"]}'
          f' | {validation.get("error_count", 0)} errors'
          f' | {validation.get("warning_count", 0)} warnings')

    for issue in (validation.get("issues") or [])[:12]:
        tag = "!" if issue.get("severity") != "warning" else "~"
        print(f'    {tag} [{issue["unit"]}] {issue["detail"]}')
    if len(validation.get("issues") or []) > 12:
        print(f'    ... and {len(validation["issues"]) - 12} more')

    failed = data["progress"]["failed"]
    if failed:
        waiting = sum(1 for r in failed.values()
                      if isinstance(r, dict) and r.get("transient"))
        stuck = len(failed) - waiting
        if waiting:
            print(f"\n  {waiting} units waiting on the API quota "
                  f"(they will be retried in full on the next run):")
            for unit, record in list(failed.items())[:4]:
                if isinstance(record, dict) and record.get("transient"):
                    print(f"    ~ {unit}")
        if stuck:
            print(f"\n  {stuck} units failed on their own merits:")
            for unit, record in list(failed.items())[:8]:
                if isinstance(record, dict) and record.get("transient"):
                    continue
                reason = record.get("reason") if isinstance(record, dict) else record
                attempts = record.get("attempts", 1) if isinstance(record, dict) else 1
                print(f"    ! {unit} (x{attempts}): {reason}")

    left = remaining_units(data)
    print(f'\n  {report["units_done"]} units built, {report["calls_used"]} calls used'
          + (f", ~{left} units left" if left else ", nothing left to build"))
    print(RULE)


def quick(args) -> None:
    """
    The Fast Mode path: one model call for the whole design, no unit loop.

    The output is an ordinary blueprint JSON - the same schema, the same
    gates downstream - just smaller (at most twelve pages) and honest
    about what was filled from the templates instead of designed.
    """
    proposal = _load(args.proposal)
    if not proposal.get("user_confirmed") and not proposal.get("confirmed"):
        if not args.yes_unconfirmed:
            raise SystemExit(
                "  this proposal has not been confirmed yet.\n"
                "  Confirm it in the app first, or pass --yes-unconfirmed "
                "to build from it anyway.")

    print("\n" + RULE)
    print("  BUILDING BLUEPRINT - FAST MODE")
    print(RULE)
    print(f"  from {args.proposal}")
    print(f"  to   {args.out}")
    print(f"  budget: {args.max_calls} call(s), {args.max_seconds}s")

    started = time.time()
    data = quick_blueprint(
        proposal,
        path=args.out,
        proposal_path=args.proposal,
        max_calls=args.max_calls,
        max_seconds=args.max_seconds,
        progress=lambda message: print(message, flush=True),
    )

    print(f'\n  Done in {time.time() - started:.0f}s '
          f'({STATS["calls"]} requests, {STATS["retries"]} retries)')
    show_report(data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a design blueprint from a proposal.")
    parser.add_argument("--proposal", default=PROPOSAL_PATH,
                        help="proposal JSON to read (default: json/proposal.json)")
    parser.add_argument("--out", default=BLUEPRINT_PATH,
                        help="blueprint JSON to write (default: json/blueprint.json)")
    parser.add_argument("--quick", action="store_true",
                        help="Fast Mode: one model call, at most 12 pages, "
                             "degrade instead of retry (default budget: "
                             f"{QUICK_DEFAULT_MAX_CALLS} calls / "
                             f"{QUICK_DEFAULT_MAX_SECONDS}s)")
    parser.add_argument("--max-seconds", type=int, default=None,
                        help="quick only: give up on the model after this "
                             "many seconds and fill from the templates")
    parser.add_argument("--resume", action="store_true",
                        help="explicit form of the default: skip units already built")
    parser.add_argument("--fresh", action="store_true",
                        help="discard any existing blueprint and start over")
    parser.add_argument("--retry-failed", action="store_true",
                        help="re-attempt units that have failed repeatedly")
    parser.add_argument("--only", choices=STAGES,
                        help="run a single stage")
    parser.add_argument("--max-calls", type=int, default=None,
                        help="stop cleanly after this many model calls")
    parser.add_argument("--validate-only", action="store_true",
                        help="re-run local validation on the saved blueprint, no API calls")
    parser.add_argument("--report", action="store_true",
                        help="print the saved blueprint's status and exit")
    parser.add_argument("--yes-unconfirmed", action="store_true",
                        help="build from a proposal the user has not "
                             "confirmed (you are accepting the blueprint may "
                             "describe a project nobody agreed to)")
    args = parser.parse_args()

    if args.report:
        show_report(load_blueprint(args.out))
        return

    if args.validate_only:
        data = load_blueprint(args.out)
        result = validate(data)
        save_blueprint(data, args.out)
        print(f'  {result["error_count"]} errors, {result["warning_count"]} warnings')
        show_report(data)
        return

    if args.quick:
        args.max_calls = args.max_calls or QUICK_DEFAULT_MAX_CALLS
        args.max_seconds = args.max_seconds or QUICK_DEFAULT_MAX_SECONDS
        quick(args)
        return

    proposal = _load(args.proposal)
    if not proposal.get("user_confirmed") and not proposal.get("confirmed"):
        if not args.yes_unconfirmed:
            # A warning the run then ignored was theatre: the build went
            # ahead exactly as if the user had approved it.
            raise SystemExit(
                "  this proposal has not been confirmed yet.\n"
                "  Confirm it in the app first, or pass --yes-unconfirmed "
                "to build from it anyway.")

    print("\n" + RULE)
    print("  BUILDING BLUEPRINT")
    print(RULE)
    print(f"  from {args.proposal}")
    print(f"  to   {args.out}")
    if args.max_calls:
        print(f"  budget: {args.max_calls} calls")

    started = time.time()
    try:
        data = build_blueprint(
            proposal,
            path=args.out,
            proposal_path=args.proposal,
            resume=not args.fresh,
            retry_failed=args.retry_failed,
            max_calls=args.max_calls,
            only=args.only,
            progress=lambda message: print(message, flush=True),
        )
    except AIError as exc:
        print(f"\n  Could not build the blueprint: {exc}")
        print("  The checkpoint on disk is intact - rerun to continue.")
        raise SystemExit(1)
    except KeyboardInterrupt:
        print("\n  Stopped. The checkpoint on disk is intact - rerun to continue.")
        raise SystemExit(130)

    print(f'\n  Done in {time.time() - started:.0f}s '
          f'({STATS["calls"]} requests, {STATS["retries"]} retries)')
    show_report(data)


if __name__ == "__main__":
    main()
