"""
Lazarus Engine - interactive command line.

Thin conversational shell around proposal_engine. All the generation logic
lives in the engine; this file only talks to the human.
"""

from __future__ import annotations

import json
import os
import sys
import time

# Without this the Windows console raises UnicodeEncodeError as soon as a
# Persian or Arabic proposal is printed.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except (AttributeError, OSError):
        pass

from . import paths
from .blueprint_engine import (  # noqa: E402
    blueprint_report,
    build_blueprint,
    load_blueprint,
    remaining_units,
)
from .intake import (  # noqa: E402
    MAX_USELESS,
    IntakeSession,
    canned,
    review_nudge,
    screen_message,
)
from .lib import STATS, AIError, ask_ai, ask_json  # noqa: E402
from .proposal_engine import (
    PROPOSAL_PATH,
    apply_change,
    build_proposal,
    iter_items,
    load_proposal,
    markdown_path_for,
    quality_report,
    reset_proposal,
    save_proposal,
)


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MEMORY_PATH = paths.artifact("memory.json")

RULE = "=" * 62


# ══════════════════════════════════════════════════════════════════════
#  Memory
# ══════════════════════════════════════════════════════════════════════


def load_memory() -> dict:
    try:
        with open(MEMORY_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError
    except (FileNotFoundError, json.JSONDecodeError, ValueError):
        data = {}
    data.setdefault("conversations", [])
    data.setdefault("current", [])
    return data


def save_memory(memory: dict) -> None:
    os.makedirs(os.path.dirname(MEMORY_PATH), exist_ok=True)
    tmp = MEMORY_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(memory, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, MEMORY_PATH)


def add_to_memory(memory: dict, role: str, content: str) -> None:
    memory["current"].append(
        {
            "role": role,
            "content": content,
            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
    )
    memory["current"] = memory["current"][-50:]
    save_memory(memory)


def end_conversation(memory: dict, summarize: bool = True) -> None:
    """
    Close the current conversation.

    `summarize=False` is for conversations that never became one - ten
    greetings and nothing else are not worth an API call, and a summary of
    them would only pollute long-term memory.
    """
    if memory["current"]:
        if summarize:
            transcript = "\n".join(
                f"{'User' if m['role'] == 'user' else 'AI'}: {m['content'][:150]}"
                for m in memory["current"][-12:]
            )
            try:
                summary = ask_ai(
                    f"Summarise this consultation in two sentences:\n{transcript}",
                    "Be concise and factual.",
                    max_tokens=200,
                )
            except AIError:
                # The original stored the literal string "Error: ..." as the
                # summary, permanently polluting memory.
                summary = "Conversation ended (summary unavailable)."
            memory["conversations"].append(
                {
                    "summary": summary,
                    "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "message_count": len(memory["current"]),
                }
            )
        memory["current"] = []

    memory["conversations"] = memory["conversations"][-20:]
    save_memory(memory)


# ══════════════════════════════════════════════════════════════════════
#  Intent detection
# ══════════════════════════════════════════════════════════════════════

_YES = {
    "y", "yes", "yeah", "yep", "yup", "ok", "okay", "sure", "correct",
    "right", "good", "great", "perfect", "confirm", "confirmed", "approve",
    "approved", "fine", "done",
    "بله", "بلی", "آره", "اره", "تایید", "تأیید", "تاييد", "درسته",
    "درست است", "خوبه", "خوب است", "عالیه", "عالی", "باشه", "موافقم",
    "قبول", "اوکی", "حله", "نعم", "تمام",
}
_QUIT = {"quit", "exit", "q", "cancel", "خروج", "بی‌خیال", "بیخیال", "لغو"}


def classify_intent(text: str, language: str) -> str:
    """Return 'confirm', 'quit', 'chat' or 'change'."""
    cleaned = text.strip().lower().rstrip(".!،؛")
    if cleaned in _QUIT:
        return "quit"
    if cleaned in _YES:
        return "confirm"

    # "سلام" is not a change request. Running the whole change pipeline over a
    # greeting used to rewrite a perfectly good proposal for no reason, so
    # chatter is recognised locally and answered locally.
    if screen_message(text) in ("greeting", "smalltalk", "about", "nonsense",
                                "filler", "empty"):
        return "chat"

    # Anything longer is almost certainly a change request; only ask the
    # model when the reply is short and ambiguous.
    if len(cleaned) > 25:
        return "change"

    question = (
        f'The user was asked "Does this proposal look right?" and replied: '
        f'"{text}" (language: {language}).\n'
        'Classify the reply. Return ONLY {"intent":"confirm"} or '
        '{"intent":"change"} or {"intent":"quit"}.'
    )
    try:
        payload = ask_json(
            question,
            "You classify short replies. JSON only.",

            want="object",
            temperature=0.0,
            max_tokens=50,
        )
        if isinstance(payload, dict):
            intent = str(payload.get("intent", "")).lower()
            if intent in ("confirm", "change", "quit"):
                return intent
    except AIError:
        pass
    return "change"


def translate(text: str, language: str) -> str:
    if language.lower().startswith("english"):
        return text
    try:
        return ask_ai(
            f'Translate into {language}. Reply with the translation only:\n{text}',
            "You are a translator. Output only the translation.",
            temperature=0.0,
            max_tokens=300,
        )
    except AIError:
        return text


# ══════════════════════════════════════════════════════════════════════
#  Display
# ══════════════════════════════════════════════════════════════════════


def show_summary(data: dict, full: bool = False) -> None:
    brief = data.get("project_brief") or {}
    report = quality_report(data)

    print("\n" + RULE)
    print(f"  {brief.get('project_name', 'PROPOSAL')}")
    print(RULE)
    if brief.get("one_liner"):
        print(f"  {brief['one_liner']}\n")

    if brief.get("stack"):
        print("  Stack: " + ", ".join(f"{k}={v}" for k, v in brief["stack"].items()))
    if brief.get("core_features"):
        print("  In scope: " + ", ".join(map(str, brief["core_features"][:6])))
    if brief.get("explicitly_out_of_scope"):
        print("  Out of scope: " + ", ".join(map(str, brief["explicitly_out_of_scope"][:5])))

    print(
        f"\n  Answered {report['answered']}/{report['total']}"
        f" | clean {report['gate_passed']}/{report['total']}"
        f" | contradictions {report['contradictions']}"
        f" | score {report['score']}/100"
    )

    if full:
        for section, items in data["project_proposal"].items():
            print(f"\n  --- {section.replace('_', ' ').title()} ---")
            for item in items:
                answer = str(item.get("answer") or "(empty)")
                flag = "" if item.get("sufficient") else "  [!]"
                print(f"    Q: {item['question']}{flag}")
                print(f"    A: {answer}\n")
    else:
        problems = [i for _, i in iter_items(data) if i.get("issues")]
        if problems:
            print(f"\n  {len(problems)} answers still need work:")
            for item in problems[:8]:
                print(f"    - {item['question'][:52]}: {'; '.join(item['issues'])[:70]}")
    print(RULE)


# ══════════════════════════════════════════════════════════════════════
#  Pipeline
# ══════════════════════════════════════════════════════════════════════


def collect_description(memory: dict) -> tuple[str, str] | None:
    """
    Talk to the user until there is an actual project to build.

    Returns (description, language), or None if the conversation should end -
    the user quit, or the gate gave up after too many content-free messages.
    Nothing reaches build_proposal() until this returns a description, which
    is what stops a bare "سلام" from becoming a 58-answer proposal.
    """
    session = IntakeSession()

    print("\n  Describe the website or app you want, in any language.")
    print("  The more detail you give, the sharper the proposal.")
    print("  Type 'exit' to leave.\n")

    while True:
        try:
            message = input("  You: ").strip()
        except (EOFError, KeyboardInterrupt):
            return None

        if message:
            add_to_memory(memory, "user", message)

        result = session.feed(message)

        if result["reply"]:
            print(f"\n  AI: {result['reply']}\n")
            add_to_memory(memory, "ai", result["reply"])

        if result["action"] in ("quit", "abort"):
            # A conversation that never had a project in it is not worth
            # summarising, and a summary of ten greetings only pollutes memory.
            end_conversation(memory, summarize=False)
            return None

        if result["action"] == "build":
            return result["description"], result["language"]


def run_full_pipeline() -> None:
    memory = load_memory()

    print("\n" + RULE)
    print("  LAZARUS ENGINE")
    print(RULE)
    if memory["conversations"]:
        print(f"  ({len(memory['conversations'])} previous conversations remembered)")

    collected = collect_description(memory)
    if collected is None:
        return
    description, _intake_language = collected

    print(f"\n{RULE}")

    print("  Building your proposal")
    print(RULE)

    started = time.time()
    try:
        data = build_proposal(description, progress=lambda m: print(m, flush=True))
    except AIError as exc:
        print(f"\n  Could not build the proposal: {exc}")
        return

    language = data.get("detected_language") or "English"
    elapsed = time.time() - started
    print(f"\n  Done in {elapsed:.0f}s ({STATS['calls']} API calls, {STATS['retries']} retries)")

    add_to_memory(memory, "ai", f"Built proposal: {(data.get('project_brief') or {}).get('project_name')}")

    # ── Review loop ───────────────────────────────────────────────────
    idle = 0          # consecutive replies that said nothing about the proposal
    show_full = True  # only redraw the header once per real change

    while True:
        if show_full:
            show_summary(data)
            prompt = translate(
                "Does this look right? Type yes to confirm, "
                "or tell me exactly what to change.",
                language,
            )
            print(f"\n  AI: {prompt}")
        show_full = True

        try:
            reply = input("\n  You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not reply:
            continue

        add_to_memory(memory, "user", reply)
        intent = classify_intent(reply, language)

        if intent == "quit":
            break

        if intent == "chat":
            # Chatter, not a review. Answer it here rather than running the
            # change pipeline over a greeting and rewriting good answers.
            idle += 1
            if idle >= MAX_USELESS:
                save_proposal(data)
                print(f"\n  AI: {canned(language, 'review_end')}")
                end_conversation(memory, summarize=False)
                break
            print(f"\n  AI: {review_nudge(language, idle)}")
            show_full = False
            continue

        idle = 0


        if intent == "confirm":
            data["confirmed"] = True
            data["user_confirmed"] = True
            save_proposal(data)
            end_conversation(memory)
            print("\n" + RULE)
            print("  PROPOSAL CONFIRMED")
            print(RULE)
            show_summary(data, full=True)
            print(f"  Saved to {PROPOSAL_PATH}")
            print(f"       and {markdown_path_for(PROPOSAL_PATH)}")
            break

        # A change request. The user already said what they want, so apply it
        # directly instead of asking them to repeat themselves.
        print("\n  Applying your change...")
        result = apply_change(data, reply, progress=lambda m: print(m, flush=True))

        if result["ok"]:
            save_proposal(data)
            print(f"  Updated {result['updated']} answers. {result.get('summary', '')}")
            add_to_memory(memory, "ai", f"Applied change: {reply[:80]}")
        else:
            print(f"  Could not apply that change: {result.get('error')}")
            print("  Try naming the part you want changed, e.g. 'change the database to MySQL'.")


def run_blueprint() -> None:
    """
    Turn the confirmed proposal into the design model.

    Deliberately resumable and budgeted: this stage makes far more API calls
    than the proposal does, so the user gets to cap the run and continue later
    rather than losing everything to a quota error.
    """
    data = load_proposal()
    brief = data.get("project_brief") or {}

    if not data.get("user_confirmed"):
        print("\n  This proposal is not confirmed yet. Build and confirm it first (option 1),")
        print("  or run blueprint_runner.py directly if you want to build from it anyway.")
        return

    existing = load_blueprint()
    left = remaining_units(existing)
    if existing["progress"]["completed"]:
        print(f'\n  A blueprint is already in progress for '
              f'{(existing.get("source") or {}).get("project_name")}: '
              f'{len(existing["progress"]["completed"])} units built, ~{left} left.')

    print(f'\n  Building a design model for {brief.get("project_name", "this project")}.')
    print("  This makes many small API calls. Enter a call limit to stop early,")
    print("  or press Enter for no limit. You can always rerun to continue.")

    try:
        answer = input("\n  Call limit (blank for none): ").strip()
    except (EOFError, KeyboardInterrupt):
        return
    max_calls = int(answer) if answer.isdigit() and int(answer) > 0 else None

    print("\n" + RULE)
    started = time.time()
    try:
        blueprint = build_blueprint(
            data,
            proposal_path=PROPOSAL_PATH,
            max_calls=max_calls,
            progress=lambda message: print(message, flush=True),
        )
    except AIError as exc:
        print(f"\n  Could not build the blueprint: {exc}")
        print("  The checkpoint on disk is intact - choose 7 again to continue.")
        return
    except KeyboardInterrupt:
        print("\n  Stopped. The checkpoint on disk is intact - choose 7 again to continue.")
        return

    report = blueprint_report(blueprint)
    print(f"\n  Done in {time.time() - started:.0f}s")
    print(RULE)
    print(f'  {report["classes"]} classes | '
          f'{report["contracted"]}/{report["methods"]} methods contracted | '
          f'{report["tables"]} tables | {report["endpoints"]} endpoints')
    print(f'  Validation: {report["status"]} ({report["errors"]} errors)')
    remaining = remaining_units(blueprint)
    if remaining:
        print(f"  ~{remaining} units still to build - choose 7 again to continue.")
    print("  Saved to json/blueprint.json")


# ══════════════════════════════════════════════════════════════════════
#  Menu
# ══════════════════════════════════════════════════════════════════════


def main() -> None:
    options = {
        "1": "Build a proposal",
        "2": "View current proposal",
        "3": "View full proposal (all answers)",
        "4": "View memory",
        "5": "Reset proposal",
        "6": "Clear memory",
        "7": "Build blueprint from proposal",
    }
    print("\n" + RULE)
    print("  LAZARUS ENGINE")
    print(RULE)
    for key, label in options.items():
        print(f"  {key}. {label}")

    try:
        choice = input("\n  Choice: ").strip()
    except (EOFError, KeyboardInterrupt):
        return

    if choice == "1":
        run_full_pipeline()
    elif choice in ("2", "3"):
        show_summary(load_proposal(), full=(choice == "3"))
    elif choice == "4":
        memory = load_memory()
        print("\n  --- Previous conversations ---")
        for index, conv in enumerate(memory["conversations"], 1):
            print(f"  {index}. [{conv.get('time', '?')}] {conv.get('summary', '')}")
        print("\n  --- Current conversation ---")
        for message in memory["current"][-10:]:
            who = "You" if message["role"] == "user" else "AI"
            print(f"  {who}: {message['content'][:110]}")
    elif choice == "5":
        reset_proposal()
        print("  Proposal reset to blank.")
    elif choice == "6":
        save_memory({"conversations": [], "current": []})
        print("  Memory cleared.")
    elif choice == "7":
        run_blueprint()
    else:
        print("  Unknown choice.")


if __name__ == "__main__":
    main()
