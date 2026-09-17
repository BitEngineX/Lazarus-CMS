"""
Lazarus Engine - compiler command line.

Turns a validated blueprint into the instruction program in json/program.json:
the ordered list of prompts that builds the site, one API call each.

Run it as a module, from `src/` -- the engine's imports are relative since it
was merged into the `lazarus` package, so running the file directly fails
before it reaches any of its own code.

    python -m lazarus.engine.compiler_runner              # compile the blueprint
    python -m lazarus.engine.compiler_runner --blueprint a_blueprint.json
    python -m lazarus.engine.compiler_runner --reference  # the reference ROM
    python -m lazarus.engine.compiler_runner --disassemble         # read it back
    python -m lazarus.engine.compiler_runner --disassemble --verbose
    python -m lazarus.engine.compiler_runner --show 42    # one instruction
    python -m lazarus.engine.compiler_runner --render 42  # that one as a prompt
    python -m lazarus.engine.compiler_runner --render-all # every prompt + sizes
    python -m lazarus.engine.compiler_runner --render-all --out-dir prompts/
    python -m lazarus.engine.compiler_runner --verify     # re-check, no compiling

Nothing here calls the API. Compiling is arithmetic over the blueprint, and it
is meant to stay that way: you can run it a hundred times while the quota is
dead and see exactly what the hundred-and-first call would say.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

# The Windows console defaults to cp1252 and raises UnicodeEncodeError the
# moment a Persian project name is printed.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except (AttributeError, OSError):
        pass

from . import isa
from . import paths  # noqa: E402
from . import profiles  # noqa: E402
from .blueprint_engine import BLUEPRINT_PATH, load_blueprint  # noqa: E402
from .compiler_engine import (  # noqa: E402
    CompileError,
    compile_blueprint,
    disassemble,
    load_program,
    program_report,
    save_program,
)

PROGRAM_PATH = paths.artifact("program.json")
RULE = "=" * 62


def show_report(program: dict) -> None:
    report = program_report(program)

    print("\n" + RULE)
    print(f'  {report["project"] or "PROGRAM"}  ->  {report["profile"]}')
    print(RULE)
    print(f'  {report["instructions"]} instructions | {report["files"]} files '
          f'| {report["checks"]} checks')
    print(f'  ~{report["est_tokens"]:,} output tokens across the whole build')

    order = ["bootstrap", "data", "backend", "frontend", "admin", "release"]
    line = "  ".join(f'{name}:{report["sections"][name]}'
                     for name in order if name in report["sections"])
    print(f"  {line}")

    # The three things the compiler noticed that the blueprint did not say.
    for label, key in (("overrides", "overrides"), ("gaps", "gaps"),
                       ("cycles", "cycles"), ("synthesized", "synthesized")):
        count = report[key]
        if count:
            print(f"\n  {count} {label}:")
            for entry in (program.get(key) or [])[:6]:
                print(f"    - {_one_line(entry)}")
            if count > 6:
                print(f"    ... and {count - 6} more")

    todo = program.get("todo") or []
    if todo:
        open_checks = [t for t in todo if t.get("status") == "open"]
        print(f"\n  {len(open_checks)} of {len(todo)} quality checks still open:")
        for entry in todo[:8]:
            print(f'    [{entry["status"]:>6}] {entry["section"]:<9} {entry["check"]}')
        if len(todo) > 8:
            print(f"    ... and {len(todo) - 8} more")

    validation = program.get("validation") or {}
    issues = validation.get("issues") or []
    print(f'\n  Validation: {report["status"]} | {len(issues)} problems')
    for issue in issues[:10]:
        print(f"    ! {issue}")
    if len(issues) > 10:
        print(f"    ... and {len(issues) - 10} more")
    print(RULE)


def _one_line(entry: dict) -> str:
    """Squash any of the four note shapes onto one readable line.

    Order matters: an override and a gap both carry "where", so the override's
    distinctive key has to be tested first or every override prints as a gap.
    """
    if "was" in entry:                        # override
        return f'{entry["where"]}: {entry["was"]} -> {entry["now"]} ({entry["why"]})'
    if "where" in entry:                      # gap
        return f'{entry["where"]}: {entry["what"]}'
    if "members" in entry:                    # cycle
        return (f'{" <-> ".join(entry["members"])} | cut at {entry["entry"]}, '
                f'forward declaring {", ".join(entry["forward_declared"])}')
    return f'{entry.get("what")}: {entry.get("why")}'    # synthesized


def show_instruction(program: dict, addr: int) -> None:
    """One instruction in full - what would actually be assembled into a prompt."""
    match = next((i for i in program.get("instructions", [])
                  if i["addr"] == addr), None)
    if match is None:
        raise SystemExit(f"  No instruction at address {addr}")

    plan = match["prompt_plan"]
    print("\n" + RULE)
    print(f'  {addr}  {match["op"]}  {match["label"]}')
    print(RULE)
    print(f'  {isa.describe(match["op"])}')
    print(f'\n  section   {match["section"]}')
    print(f'  goal      {plan["goal"]}')
    if match.get("operands"):
        print(f'  operands  {json.dumps(match["operands"], ensure_ascii=False)}')
    print(f'\n  reads     {", ".join(match["reads"]) or "-"}')
    print(f'  writes    {", ".join(match["writes"]) or "-"}')
    print(f'  after     {", ".join(str(d) for d in match["depends_on"]) or "-"}')

    if plan.get("forward_declared"):
        print(f'\n  forward   {", ".join(plan["forward_declared"])}')
    print(f'\n  prompt sections, in order:')
    for name in plan["sections"]:
        print(f"    - {name}")
    for name, key in (("must include", "must_include"), ("must not", "forbid")):
        for item in plan.get(key) or []:
            print(f"  {name:>12}  {item}")

    test = match.get("test") or {}
    print(f'\n  test      {test.get("kind")} | est {match.get("est_tokens")} tokens')
    for assertion in test.get("assertions") or []:
        print(f'    must contain  {assertion}')
    print(RULE)


def _blueprint_for(program: dict, override: str | None):
    """
    The ROM a saved program was compiled from.

    Rendering a prompt needs the blueprint, not just the program: the program
    holds addresses, and the blueprint holds what is at them. `--reference`
    compiles from the built-in fixture and records no path, so a missing path
    means the fixture rather than a missing file.
    """
    path = override or (program.get("source") or {}).get("blueprint_path")
    if not path:
        from . import reference_rom
        return reference_rom.blueprint()
    if os.path.isfile(path):
        return load_blueprint(path)
    raise SystemExit(f"  The blueprint this program was compiled from is gone: "
                     f"{path}\n  Pass --blueprint to point at it.")


def render_prompt(program: dict, blueprint: dict, addr: int) -> None:
    """One instruction as the exact text that would go on the wire."""
    from . import assembler

    match = next((i for i in program.get("instructions", [])
                  if i["addr"] == addr), None)
    if match is None:
        raise SystemExit(f"  No instruction at address {addr}")
    if match["op"] == "CHECKPOINT":
        raise SystemExit(f"  {addr} is a CHECKPOINT - a barrier for the "
                         f"executor, not a prompt for the model")

    prompt = assembler.assemble(match, blueprint, program)
    print("\n" + RULE)
    print(f'  {addr}  {prompt.op}  {prompt.label}')
    print(f'  -> {prompt.target_file or "(no file)"}')
    print(f'  {len(prompt):,} characters | ~{prompt.est_tokens:,} output tokens')
    print(RULE + "\n")
    print(prompt.text)


def render_all(program: dict, blueprint: dict, out_dir: str | None) -> None:
    """Every prompt, as a size table - and optionally as files on disk.

    The table is the point of the dry run: it is the whole build costed and
    inspectable before a single call is paid for.
    """
    from . import assembler

    prompts = assembler.assemble_program(blueprint, program)
    print("\n" + RULE)
    print(f"  {len(prompts)} prompts")
    print(RULE)
    for prompt in prompts:
        print(f'  {prompt.addr:>4}  {prompt.op:<16} {len(prompt):>7,} chars  '
              f'{prompt.target_file or "-"}')

    total = sum(len(p) for p in prompts)
    output = sum(p.est_tokens for p in prompts)
    print(RULE)
    print(f"  {total:,} characters of prompt in, "
          f"~{output:,} tokens of code out")
    print(f"  largest: {max(len(p) for p in prompts):,} characters")

    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        for prompt in prompts:
            name = f'{prompt.addr:03d}_{prompt.label.replace("/", "_")}.txt'
            with open(os.path.join(out_dir, name), "w", encoding="utf-8") as handle:
                handle.write(prompt.text)
        print(f"  written to {out_dir}")
    print(RULE)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compile a blueprint into an instruction program.")
    parser.add_argument("--blueprint", default=BLUEPRINT_PATH,
                        help="blueprint JSON to compile (default: json/blueprint.json)")
    parser.add_argument("--reference", action="store_true",
                        help="compile the built-in reference ROM instead of a file")
    parser.add_argument("--out", default=PROGRAM_PATH,
                        help="program JSON to write (default: json/program.json)")
    parser.add_argument("--profile", default=profiles.DEFAULT,
                        choices=profiles.available(),
                        help="target stack profile")
    parser.add_argument("--lenient", action="store_true",
                        help="compile even when the blueprint's own recorded "
                             "validation reports errors; they will surface in "
                             "the generated code instead of here")
    parser.add_argument("--disassemble", action="store_true",
                        help="print the saved program as a call list and exit")
    parser.add_argument("--verbose", action="store_true",
                        help="with --disassemble, show goals and reads too")
    parser.add_argument("--show", type=int, metavar="ADDR",
                        help="print one saved instruction in full and exit")
    parser.add_argument("--render", type=int, metavar="ADDR",
                        help="render one instruction as a sendable prompt and exit")
    parser.add_argument("--report", action="store_true",
                        help="print the saved program's status and exit")
    parser.add_argument("--verify", action="store_true",
                        help="re-run every ISA check on the saved program")
    parser.add_argument("--render-all", action="store_true",
                        help="render every prompt and report their sizes")
    parser.add_argument("--out-dir", metavar="DIR",
                        help="with --render-all, also write each prompt to DIR")
    args = parser.parse_args()

    # Everything that reads an existing program rather than making one.
    if (args.disassemble or args.show is not None or args.report or args.verify
            or args.render is not None or args.render_all):
        if not os.path.isfile(args.out):
            raise SystemExit(f"  No program at {args.out} - compile one first")
        program = load_program(args.out)

        if args.render is not None:
            given = args.blueprint if args.blueprint != BLUEPRINT_PATH else None
            render_prompt(program, _blueprint_for(program, given), args.render)
        elif args.render_all:
            given = args.blueprint if args.blueprint != BLUEPRINT_PATH else None
            render_all(program, _blueprint_for(program, given), args.out_dir)
        elif args.show is not None:
            show_instruction(program, args.show)
        elif args.disassemble:
            for line in disassemble(program, verbose=args.verbose):
                print(line)
        elif args.verify:
            problems = isa.validate_program(program.get("instructions", []))
            print(f"\n  {len(problems)} problems in {args.out}")
            for problem in problems[:40]:
                print(f"    ! {problem}")
            if len(problems) > 40:
                print(f"    ... and {len(problems) - 40} more")
            raise SystemExit(1 if problems else 0)
        else:
            show_report(program)
        return

    if args.reference:
        from . import reference_rom
        from .blueprint_engine import validate

        blueprint = reference_rom.blueprint()
        # The fixture ships with its validation unrun, because a hand-written
        # "status": "ok" would be a claim rather than a result. Run it here, so
        # the reference ROM goes through the same gate as any other blueprint.
        validate(blueprint)
        origin = "reference_rom.py"
    else:
        if not os.path.isfile(args.blueprint):
            raise SystemExit(f"  No blueprint at {args.blueprint}")
        blueprint = load_blueprint(args.blueprint)
        origin = args.blueprint

    status = ((blueprint.get("validation") or {}).get("status") or "not run")
    if status != "ok":
        print(f"  ! this blueprint's validation says '{status}' - "
              f"compiling it anyway, but the program inherits its holes")

    print("\n" + RULE)
    print("  COMPILING")
    print(RULE)
    print(f"  from {origin}")
    print(f"  to   {args.out}")
    print(f"  for  {args.profile}")

    try:
        program = compile_blueprint(
            blueprint, profile_name=args.profile, strict=not args.lenient,
            blueprint_path=None if args.reference else args.blueprint)
    except CompileError as exc:
        print(f"\n  Could not compile: {exc}")
        raise SystemExit(1)

    save_program(program, args.out)
    show_report(program)


if __name__ == "__main__":
    main()
