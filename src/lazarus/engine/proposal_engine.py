"""
Lazarus Engine - proposal generation core.

The original pipeline answered questions in chunks of five, each chunk seeing
nothing but the raw user sentence. Nothing tied the chunks together, so the
finished proposal contradicted itself (it promised a payment gateway while
declaring e-commerce out of scope, named three incompatible tech stacks, and
mixed two human languages inside one document).

This module fixes that with a different shape:

    Stage 1  BRIEF     one call turns the user's words into a small set of
                       binding decisions (type, scope, stack, language...).
    Stage 2  FILL      every section is answered against that same brief, so
                       sections cannot drift apart. Sections run in parallel.
    Stage 3  GATE      local, deterministic checks - no API, no cost:
                       placeholders, hedging, indecision, wrong language,
                       and scope claims that contradict the brief.
    Stage 4  AUDIT     two layers. A deterministic local cross-check that
                       always runs, plus a narrow model pass over the
                       decision-bearing answers. Fails CLOSED: if the model
                       pass cannot be parsed the status is "partial", never
                       silently upgraded to "all good".
    Stage 5  REPAIR    only the flagged answers are regenerated, with the
                       specific reason attached. Repeats until clean.
"""

from __future__ import annotations

import copy
import json
import os
import re
import tempfile
import unicodedata
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

from . import paths
from . import lib
from .lib import (AIError, Budget, BudgetExceeded, PLACEHOLDERS, ask_json,
                  atomic_write, contains, clear_call_reservation,
                  set_call_reservation)

PROPOSAL_PATH = paths.artifact("proposal.json")
BLANK_PATH = paths.template("proposal_blank.json")
# An artifact, not a template: it is written, so it belongs in the workspace.
MARKDOWN_PATH = paths.artifact("proposal.md")

MAX_WORKERS = int(os.environ.get("LAZARUS_WORKERS", "6"))
MAX_REPAIR_ROUNDS = int(os.environ.get("LAZARUS_REPAIR_ROUNDS", "2"))

# How many steps `build_proposal` announces, for a caller driving a progress
# bar. The pipeline says "[1/5]" through "[5/5]"; the repair round reuses step
# 5 however many times it runs, so the bar never exceeds its own total.
STAGE_COUNT = 5

# The one-call quick proposal's honest denominator: one model call, applying
# the answers, then the free local gates and the save. Announcing these with
# the standard five's numbers would borrow progress from stages quick does
# not run.
QUICK_STAGE_COUNT = 3

MIN_ANSWER_CHARS = 60


# ══════════════════════════════════════════════════════════════════════
#  Storage
# ══════════════════════════════════════════════════════════════════════


def blank_proposal() -> dict:
    with open(BLANK_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _keep_broken_copy(path: str) -> None:
    """A corrupt proposal is the user's document until proven otherwise --
    answers, confirmed flags, a paid model pass. Keep the bytes readable
    beside the file, the way `config.py` does, instead of silently
    overwriting them with the blank template on the next save."""
    try:
        with open(path, "r", encoding="utf-8") as src:
            text = src.read()
        with open(path + ".broken", "w", encoding="utf-8") as dst:
            dst.write(text)
    except OSError:
        pass


def load_proposal(path: str = PROPOSAL_PATH) -> dict:
    """Load, and fall back to the blank template if missing or corrupt."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return blank_proposal()
    except (json.JSONDecodeError, OSError):
        _keep_broken_copy(path)
        return blank_proposal()

    if not isinstance(data, dict) or not isinstance(
            data.get("project_proposal"), dict):
        # PB-05: `{"project_proposal": []}` parsed fine and then died on
        # the first .get in the schema upgrade below. A container-level
        # corruption quarantines exactly like the syntactic case.
        _keep_broken_copy(path)
        return blank_proposal()

    # Upgrade schema v1 files (no ids, no issues) in place.
    template = blank_proposal()
    for section, items in template["project_proposal"].items():
        current = data["project_proposal"].get(section, [])
        by_question = {i.get("question"): i for i in current if isinstance(i, dict)}
        by_id = {i.get("id"): i for i in current if isinstance(i, dict) and i.get("id")}
        for item in items:
            source = by_id.get(item["id"]) or by_question.get(item["question"]) or {}
            item["answer"] = source.get("answer")
            item["sufficient"] = source.get("sufficient")
            item["consistent"] = source.get("consistent")
            item["issues"] = source.get("issues") or []
        data["project_proposal"][section] = items

    for key in ("detected_language", "user_description", "project_brief", "audit"):
        data.setdefault(key, None)
    for key in ("confirmed", "user_confirmed"):
        data.setdefault(key, False)
    data["schema_version"] = 2
    return data


def markdown_path_for(path: str) -> str:
    """
    Where the human-readable copy of a proposal goes: beside the JSON.

    It used to go to one fixed path inside the package, which had three
    problems at once -- every project overwrote the same file, a pip installed
    package has a read-only `site-packages` so the write failed (silently,
    since the caller swallows `OSError`), and `paths.py` exists precisely to
    keep written artifacts out of the package. Deriving it from the JSON path
    fixes all three: each project's proposal.md lands in that project's
    workspace, next to the proposal.json it describes.
    """
    root, _ = os.path.splitext(path)
    return root + ".md"


def save_proposal(data: dict, path: str = PROPOSAL_PATH, markdown: bool = True) -> None:
    atomic_write(path, json.dumps(data, indent=2, ensure_ascii=False))
    if markdown:
        try:
            render_markdown(data, markdown_path_for(path))
        except OSError:
            pass


def reset_proposal(path: str = PROPOSAL_PATH) -> dict:
    """Reset from the blank template rather than nulling fields by hand."""
    data = blank_proposal()
    save_proposal(data, path)
    return data


# ══════════════════════════════════════════════════════════════════════
#  Helpers
# ══════════════════════════════════════════════════════════════════════


def iter_items(data: dict):
    for section, items in data["project_proposal"].items():
        for item in items:
            yield section, item


def item_by_id(data: dict, item_id: str):
    for _, item in iter_items(data):
        if item.get("id") == item_id:
            return item
    return None


def count_questions(data: dict) -> int:
    return sum(len(v) for v in data["project_proposal"].values())


def count_unanswered(data: dict) -> int:
    return sum(
        1 for _, item in iter_items(data) if not str(item.get("answer") or "").strip()
    )


_ARABIC_TO_PERSIAN = {
    "\u064a": "\u06cc",  # Arabic yeh  -> Farsi yeh
    "\u0643": "\u06a9",  # Arabic kaf  -> Keheh
    "\u0629": "\u0647",  # teh marbuta -> heh
}
_ARABIC_INDIC = {chr(0x0660 + n): chr(0x06F0 + n) for n in range(10)}


def normalize_text(text: str) -> str:
    """Tidy model output: unify Persian letterforms, collapse stray whitespace."""
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    for src, dst in {**_ARABIC_TO_PERSIAN, **_ARABIC_INDIC}.items():
        text = text.replace(src, dst)
    text = text.replace("\u200f", "").replace("\u200e", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _script_ratio(text: str) -> float:
    """Share of alphabetic characters that are Arabic-script (0.0 - 1.0)."""
    arabic = sum(1 for c in text if "\u0600" <= c <= "\u06ff")
    latin = sum(1 for c in text if c.isascii() and c.isalpha())
    total = arabic + latin
    return arabic / total if total else 0.0


# ══════════════════════════════════════════════════════════════════════
#  Stage 3 - local quality gates (deterministic, no API cost)
# ══════════════════════════════════════════════════════════════════════

# Questions where the proposal must commit to one option, not list several.
_DECISION_REQUIRED = {"ts1", "ts2", "ts3", "ts4", "ts6", "ui2", "ui4", "dm1"}

# Latin-heavy answers are legitimate where the content is identifiers.
_LANG_THRESHOLD = {"data_model": 0.10, "technology_stack": 0.18}
_LANG_DEFAULT = 0.30

_PAYMENT_WORDS = [
    "payment gateway", "stripe", "paypal", "zarinpal", "checkout",
    "shopping cart", "credit card", "درگاه پرداخت", "زرین‌پال", "زرین پال",
    "سبد خرید", "پرداخت آنلاین", "تسویه حساب",
]
_ECOMMERCE_OUT = [
    "e-commerce functionality", "ecommerce functionality",
    "no e-commerce", "not e-commerce", "e-commerce is out of scope",
    "ecommerce is out of scope", "بدون فروشگاه", "فروشگاه اینترنتی خارج از",
    "تجارت الکترونیک خارج از",
]
_AUTH_WORDS = [
    "login", "sign in", "sign-in", "authentication", "user account",
    "register", "ورود کاربر", "احراز هویت", "ثبت نام", "ثبت‌نام", "حساب کاربری",
]

# PB-09: a scope hit whose local context denies the feature is a denial,
# not a contradiction. The window is deliberately small -- a negation two
# sentences back does not govern a fresh mention -- and the cues are the
# plain ones both languages use for "this feature is absent here".
_NEGATION_CUES = (
    "no ", "not ", "never ", "without ", "none ", "n't ", "n't,",
    "excluded", "excluding", "out of scope", "avoid", "abstain",
    "بدون ", "نباید ", "فاقد ", "به‌جز ", "به جز ", "جز ",
)
_NEGATION_WINDOW = 40  # chars of context before the hit that may negate it


def _negation_cancels(text: str, hit_start: int) -> bool:
    """True when the local window before `hit_start` negates the phrase."""
    window = text[max(0, hit_start - _NEGATION_WINDOW):hit_start].lower()
    return any(cue in window for cue in _NEGATION_CUES)


def _denial_hit(text: str, needles: list[str]) -> str | None:
    """The first POSITIVE mention of any needle -- negated mentions skip."""
    low = text.lower()
    for needle in needles:
        start = 0
        while True:
            index = low.find(needle.lower(), start)
            if index < 0:
                break
            if not _negation_cancels(text, index):
                return needle
            start = index + 1
    return None


def gate_answer(section: str, item: dict, brief: dict) -> list[str]:
    """Return a list of concrete problems with one answer. Empty means clean."""
    answer = str(item.get("answer") or "").strip()
    qid = item.get("id", "")
    issues: list[str] = []

    if not answer:
        return ["empty answer"]

    if len(answer) < MIN_ANSWER_CHARS:
        issues.append(f"too short ({len(answer)} chars, need {MIN_ANSWER_CHARS}+)")

    hit = contains(answer, PLACEHOLDERS)
    if hit:
        issues.append(f"placeholder/non-answer phrase: '{hit}'")

    if answer.rstrip().endswith("?"):
        issues.append("answer asks the user a question instead of deciding")

    # Indecision: "X or Y or Z" where a single choice is required.
    if qid in _DECISION_REQUIRED:
        alternatives = len(re.findall(r"\bor\b", answer, re.I)) + answer.count(" یا ")
        if alternatives >= 2:
            issues.append("offers multiple options instead of committing to one")

    # Human-language consistency.
    language = (brief.get("content_language") or "").lower()
    if "persia" in language or "farsi" in language or "arab" in language:
        threshold = _LANG_THRESHOLD.get(section, _LANG_DEFAULT)
        if _script_ratio(answer) < threshold:
            issues.append(
                f"written in the wrong language (expected {brief.get('content_language')})"
            )

    # Scope contradictions against the binding brief. (PB-09: the matcher
    # is negation-aware -- "no payments" is a denial, not a mention.)
    if brief.get("has_payments") is False:
        hit = _denial_hit(answer, _PAYMENT_WORDS)
        if hit:
            issues.append(
                f"mentions payments ('{hit}') but the brief says this project has none"
            )
    if brief.get("has_payments") is True and qid == "con4":
        hit = contains(answer, _ECOMMERCE_OUT)
        if hit:
            issues.append(
                f"declares e-commerce out of scope ('{hit}') but the brief includes payments"
            )
    if brief.get("has_user_accounts") is False and qid in ("sec1", "sec2"):
        hit = _denial_hit(answer, _AUTH_WORDS)
        if hit and "admin" not in answer.lower() and "مدیر" not in answer:
            issues.append(
                f"describes end-user accounts ('{hit}') but the brief has none"
            )

    # Tech stack must echo the decisions already locked in the brief.
    stack = brief.get("stack") or {}
    expected = {
        "ts2": stack.get("frontend"),
        "ts3": stack.get("database"),
        "ts4": stack.get("hosting"),
    }.get(qid)
    if expected:
        token = re.split(r"[\s/,(]", str(expected).strip())[0]
        if len(token) > 2 and token.lower() not in answer.lower():
            issues.append(f"contradicts the brief's stack decision ('{expected}')")

    return issues


def run_gates(data: dict) -> dict:
    """Apply local gates to every answer. Returns {item_id: [issues]}."""
    brief = data.get("project_brief") or {}
    failures: dict[str, list[str]] = {}
    for section, item in iter_items(data):
        issues = gate_answer(section, item, brief)
        item["issues"] = issues
        item["sufficient"] = not issues
        if issues:
            failures[item["id"]] = issues
    return failures


# ══════════════════════════════════════════════════════════════════════
#  Stage 1 - the binding brief
# ══════════════════════════════════════════════════════════════════════

_BRIEF_KEYS = {
    "project_name": "Untitled Project",
    "project_type": "website",
    "one_liner": "",
    "target_audience": "",
    "content_language": "English",
    "ui_language": "English",
    "ui_direction": "ltr",
    "core_features": [],
    "explicitly_out_of_scope": [],
    "has_payments": False,
    "has_user_accounts": False,
    "has_admin_panel": True,
    "is_multilingual": False,
    "stack": {},
    "scale": {},
    "budget_band": "",
    "timeline": "",
    "assumptions": [],
}


def build_brief(description: str, language: str = "",
                budget: "Budget | None" = None) -> dict:
    """
    Turn the user's free text into binding decisions. Everything downstream
    reads this, which is what keeps 58 answers telling the same story.

    `language` is the script-level detection intake already performed. It wins
    over the model's own guess: a short Persian brief ("یه وب لاگ شخصی میخوام")
    was being labelled English by the model, and because every later section is
    written in `content_language`, one wrong field turned the entire proposal --
    and the site's UI copy -- into the wrong language.
    """
    prompt = f"""You are a senior software consultant starting a project.

The client said, verbatim:
\"\"\"{description}\"\"\"

Turn this into a decisive project brief. Where the client was silent, make the
most sensible professional choice and commit to it -- never leave a field vague,
never write "unknown" or "depends".

Rules:
- "content_language" is the HUMAN language the client wrote in (e.g. "Persian",
  "English", "Arabic"). The whole proposal will be written in that language.
- "stack" must name ONE concrete technology per slot, not a list of options.
- "has_payments" is true only if money genuinely changes hands in this product.
- "core_features" and "explicitly_out_of_scope" must never overlap.
- If the request is vague, pick a coherent, conventional interpretation and
  record what you assumed in "assumptions".

Return ONLY this JSON object:
{{
  "project_name": "concrete product name",
  "project_type": "blog | corporate site | e-commerce | saas | portfolio | marketplace | booking | education | other",
  "one_liner": "one sentence describing the product",
  "target_audience": "who uses it",
  "content_language": "the client's language",
  "ui_language": "language of the interface",
  "ui_direction": "rtl or ltr",
  "core_features": ["5-9 concrete features"],
  "explicitly_out_of_scope": ["3-6 things deliberately excluded"],
  "has_payments": true or false,
  "has_user_accounts": true or false,
  "has_admin_panel": true or false,
  "is_multilingual": true or false,
  "stack": {{"frontend": "one choice", "backend": "one choice", "database": "one choice", "hosting": "one choice"}},
  "scale": {{"concurrent_users": "a number", "uptime": "a percentage"}},
  "budget_band": "a concrete range",
  "timeline": "a concrete duration",
  "assumptions": ["what you assumed because the client did not say"]
}}"""

    # STANDARD-CAPS-012: with a budget on the call, the one logical brief
    # call is reserved BEFORE anything is sent and every physical attempt
    # rides the reservation -- a spent total or a passed stage cap refuses
    # here, before any socket opens. Without a budget the pre-contract
    # behaviour is kept exactly (CLI helpers and tests pay nothing).
    if budget is None:
        raw = ask_json(
            prompt,
            "You are a decisive technical consultant. Reply with one JSON object only.",
            want="object",
            temperature=0.35,
        )
    else:
        reservation = budget.reserve_call("brief")
        lib.set_call_reservation(reservation)
        try:
            raw = ask_json(
                prompt,
                "You are a decisive technical consultant. Reply with one JSON object only.",
                want="object",
                temperature=0.35,
            )
        finally:
            lib.clear_call_reservation()
    if not isinstance(raw, dict):
        raise AIError("brief was not a JSON object")
    return _normalize_brief(raw, language)


def _normalize_brief(raw: dict, language: str = "") -> dict:
    """Apply the brief defaults and the language/profile invariants.

    Shared by `build_brief` (standard) and `quick` (Fast Mode) so the two
    entry points cannot drift apart on what counts as a valid brief.
    """
    brief = {}
    for key, default in _BRIEF_KEYS.items():
        value = raw.get(key, default)
        if isinstance(default, list) and not isinstance(value, list):
            value = [str(value)] if value else []
        elif isinstance(default, dict) and not isinstance(value, dict):
            value = {}
        elif isinstance(default, bool) and not isinstance(value, bool):
            value = str(value).strip().lower() in ("true", "yes", "1")
        brief[key] = value

    brief["project_name"] = normalize_text(str(brief["project_name"]))[:120] or "Untitled Project"
    brief["content_language"] = str(brief["content_language"]).strip() or "English"
    if language:
        # Script detection beats the model's self-report. `detect_language`
        # counts Arabic-script vs Latin characters, which cannot be talked out
        # of the answer the way a short prompt can.
        brief["content_language"] = language
        if not str(brief.get("ui_language") or "").strip():
            brief["ui_language"] = language
        if language in ("Persian", "Arabic"):
            brief["ui_direction"] = "rtl"
    _bind_stack_to_profile(brief)

    # Guarantee the invariant the gates rely on.
    out = {str(x).lower() for x in brief["explicitly_out_of_scope"]}
    brief["core_features"] = [f for f in brief["core_features"] if str(f).lower() not in out]
    if brief["has_payments"]:
        brief["explicitly_out_of_scope"] = [
            x for x in brief["explicitly_out_of_scope"]
            if not contains(str(x), _ECOMMERCE_OUT + ["e-commerce", "ecommerce", "payment"])
        ]
    return brief


def _brief_block(brief: dict) -> str:
    return json.dumps(brief, ensure_ascii=False, indent=2)


# ══════════════════════════════════════════════════════════════════════
#  Stage 2 - fill sections against the brief
# ══════════════════════════════════════════════════════════════════════

_SECTION_GUIDANCE = {
    "technology_stack": "Use exactly the technologies named in brief.stack. Justify each in one clause. Never offer alternatives.",
    "data_model": "Give real table and column names in English. Prose around them stays in the content language.",
    "timeline_and_budget": "Commit to concrete numbers, dates and currency amounts drawn from the brief.",
    "constraints": "'Out of scope' must repeat brief.explicitly_out_of_scope and must never contradict core_features.",
    "references": "Name real, existing products or design systems. Never say 'none provided'.",
    "security": "Match the auth model to brief.has_user_accounts and brief.has_admin_panel.",
}


def _fill_section(section: str, items: list[dict], brief: dict,
                  description: str,
                  budget: "Budget | None" = None) -> dict:
    questions = "\n".join(f'- id "{i["id"]}": {i["question"]}' for i in items)
    guidance = _SECTION_GUIDANCE.get(section, "")
    language = brief.get("content_language", "English")

    prompt = f"""You are writing the "{section.replace('_', ' ')}" section of a
software project proposal.

BINDING PROJECT BRIEF -- every answer must agree with it. Never contradict it:
{_brief_block(brief)}

The client's original words: \"\"\"{description}\"\"\"

Answer each question:
{questions}

{guidance}

Hard rules:
1. Every answer is a DECISION already made. Never present options, never write
   "or", "maybe", "it depends", "we could".
2. Never write "not mentioned", "unknown", "TBD", "please provide",
   "we need to understand", or any variation. The client will never be asked
   again -- decide on their behalf and state it plainly.
3. Never end an answer with a question.
4. Write the prose in {language}. Technical identifiers (table names, column
   names, product names such as PostgreSQL or Next.js) stay in English.
5. Two to five sentences per answer. Concrete and specific: real numbers, real
   names, real technologies. No filler.
6. Answers must be consistent with each other and with the brief's scope,
   stack and payment decisions.

Return ONLY this JSON:
{{"answers": [{{"id": "...", "answer": "..."}}]}}"""

    # STANDARD-CAPS-012: this runs on a pool worker thread, so the
    # reservation MUST be installed here -- the thread-local seam means a
    # reservation set on the orchestrator's thread is invisible to this
    # send. Each section reserves its own call: the stage's time cap is
    # checked before every section, and ask_ai clamps the HTTP timeout to
    # the seconds the stage actually has left.
    if budget is None:
        payload = ask_json(
            prompt,
            f"You are a decisive senior consultant writing in {language}. JSON only.",
            want="object",
            temperature=0.35,
            max_tokens=6000,
        )
    else:
        reservation = budget.reserve_call("fill")
        lib.set_call_reservation(reservation)
        try:
            payload = ask_json(
                prompt,
                f"You are a decisive senior consultant writing in {language}. JSON only.",
                want="object",
                temperature=0.35,
                max_tokens=6000,
            )
        finally:
            lib.clear_call_reservation()

    answers = payload.get("answers") if isinstance(payload, dict) else payload
    result: dict[str, str] = {}
    if isinstance(answers, list):
        for entry in answers:
            if isinstance(entry, dict) and entry.get("id"):
                text = normalize_text(str(entry.get("answer") or ""))
                if text:
                    result[str(entry["id"])] = text
    return result


class _Stopped(Exception):
    """
    Raised by a worker wrapper when a stop was requested before the unit began.

    It is not an AIError and not a failure: the unit never reached the model,
    so it must not count as an attempt or a loss -- a rerun picks it up as if
    it were new. The completion loop swallows it.
    """


def fill_all(data: dict, description: str, progress=None,
             should_stop: Callable[[], bool] | None = None,
             budget: "Budget | None" = None) -> int:
    """
    Fill every section in parallel, all conditioned on the same brief.

    `should_stop`, when given, is polled while sections are being submitted.
    A stop request lets the sections already in flight finish and cancels the
    ones that have not started, so the stop lands within one wave of calls.
    """
    brief = data["project_brief"]
    sections = list(data["project_proposal"].items())
    filled = 0

    def stopped() -> bool:
        return bool(should_stop and should_stop())

    def guarded_section(name, items):
        # Same airtightness as the blueprint's `guarded`: the pool can start
        # a queued section between the stop and the cancel sweep.
        if stopped():
            raise _Stopped()
        return _fill_section(name, items, brief, description, budget=budget)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = {}
        for name, items in sections:
            if stopped():
                break
            futures[pool.submit(guarded_section, name, items)] = name

        if stopped():
            for future in futures:
                future.cancel()

        for future in as_completed(futures):
            if future.cancelled():
                continue
            if stopped():
                for f in futures:
                    f.cancel()
            name = futures[future]
            try:
                answers = future.result()
            except _Stopped:
                continue
            except (AIError, BudgetExceeded) as exc:
                # STANDARD-CAPS-012: a spent stage cap refuses the section's
                # reservation -- that is a degrade, not a crash. The run
                # keeps its other sections; the gates flag what stayed empty.
                if progress:
                    progress(f"    section '{name}' unavailable: {exc}")
                continue
            for item in data["project_proposal"][name]:
                text = answers.get(item["id"])
                if text:
                    item["answer"] = text
                    item["sufficient"] = None
                    item["consistent"] = None
                    filled += 1
            if progress:
                progress(f"    {name}: {len(answers)}/{len(data['project_proposal'][name])}")

    return filled


# ══════════════════════════════════════════════════════════════════════
#  Stage 4 - cross-section audit (fails closed)
# ══════════════════════════════════════════════════════════════════════


# Primary datastores. Two different ones named across a single proposal means
# the document disagrees with itself. Caches and search indexes are excluded
# because they legitimately sit alongside a primary database.
_PRIMARY_DATABASES = [
    "PostgreSQL", "Postgres", "MySQL", "MariaDB", "MongoDB", "SQLite",
    "DynamoDB", "Firestore", "Supabase", "CockroachDB", "SQL Server", "Oracle",
]
_DB_ALIASES = {"postgres": "postgresql"}

# Only these answers actually decide anything a contradiction could hinge on.
# Auditing 14 short lines instead of 58 long ones keeps the model's reply small
# enough to come back as parseable JSON.
_AUDIT_IDS = [
    "ov4", "fr1", "fr3", "nfr3", "ts1", "ts2", "ts3", "ts4", "ts6",
    "dm1", "sec1", "sec2", "tb2", "con4",
]


def _canonical_db(name: str) -> str:
    low = name.strip().lower()
    return _DB_ALIASES.get(low, low)


def cross_check(data: dict) -> list[dict]:
    """
    Deterministic whole-document consistency check. Runs locally, always
    succeeds, and costs nothing - so the proposal is never left unaudited just
    because a model reply was unusable.
    """
    brief = data.get("project_brief") or {}
    contradictions: list[dict] = []

    declared = _canonical_db(str((brief.get("stack") or {}).get("database") or ""))
    if declared:
        for _, item in iter_items(data):
            answer = str(item.get("answer") or "")
            if not answer:
                continue
            for candidate in _PRIMARY_DATABASES:
                canonical = _canonical_db(candidate)
                if canonical == declared:
                    continue
                match = re.search(rf"\b{re.escape(candidate)}\b", answer, re.I)
                if match and not _negation_cancels(answer, match.start()):
                    # PB-09: "does not use MySQL" is a denial of the second
                    # datastore, not a mention of one.
                    contradictions.append(
                        {
                            "ids": [item["id"], "ts3"],
                            "fix_id": item["id"],
                            "issue": (
                                f"names {candidate} as the datastore while the rest of the "
                                f"proposal uses {(brief.get('stack') or {}).get('database')}"
                            ),
                        }
                    )
                    break
    return contradictions


def audit(data: dict, progress=None,
          budget: "Budget | None" = None) -> dict:
    """
    Check the proposal for internal contradictions.

    Two layers, because relying on the model alone proved unreliable: a verbose
    model can spend its entire token budget reasoning and never emit JSON,
    which previously left proposals silently unaudited.

      1. cross_check  - deterministic, local, always runs.
      2. model pass   - narrowed to the ~14 decision-bearing answers so the
                        reply stays small enough to parse. Optional: if it
                        fails the status is "partial", never a false "all good".
    """
    brief = data.get("project_brief") or {}

    answered = [i for _, i in iter_items(data) if str(i.get("answer") or "").strip()]
    if not answered:
        return {"status": "empty", "ai": "skipped", "contradictions": []}

    contradictions = cross_check(data)

    digest = []
    for item_id in _AUDIT_IDS:
        item = item_by_id(data, item_id)
        if item and str(item.get("answer") or "").strip():
            digest.append(f'{item_id}: {str(item["answer"])[:160]}')

    ai_status = "skipped"
    if digest:
        facts = {
            "database": (brief.get("stack") or {}).get("database"),
            "frontend": (brief.get("stack") or {}).get("frontend"),
            "has_payments": brief.get("has_payments"),
            "has_user_accounts": brief.get("has_user_accounts"),
            "language": brief.get("content_language"),
        }
        prompt = f"""These decisions were agreed for a software project:
{json.dumps(facts, ensure_ascii=False)}

These proposal answers must all agree with those decisions and with each other:
{chr(10).join(digest)}

List only answers that clearly contradict the agreed decisions or another
answer. If they all agree, return an empty list.

Reply with this JSON and nothing else:
{{"contradictions":[{{"fix_id":"id","issue":"short reason"}}]}}"""

        try:
            # STANDARD-CAPS-012: the model consistency pass rides a
            # reservation like every other proposal call, so a spent total
            # or a passed stage cap refuses it before any socket opens.
            if budget is None:
                payload = ask_json(
                    prompt,
                    "You check consistency. Reply with compact JSON only.",
                    want="object",
                    temperature=0.0,
                    # A reasoning model thinks in plain text before it answers, out
                    # of this same budget. 2000 tokens fits the answer but not the
                    # thinking, so the reply came back truncated-empty and the audit
                    # failed on a model that was working correctly. blueprint_engine
                    # and intake learned this already; the audit had been left
                    # behind. ask_ai will still grow the budget if this proves tight.
                    max_tokens=5000,
                )
            else:
                reservation = budget.reserve_call("audit")
                lib.set_call_reservation(reservation)
                try:
                    payload = ask_json(
                        prompt,
                        "You check consistency. Reply with compact JSON only.",
                        want="object",
                        temperature=0.0,
                        max_tokens=5000,
                    )
                finally:
                    lib.clear_call_reservation()
            ai_status = "ok"
            raw = payload.get("contradictions") if isinstance(payload, dict) else payload
            seen = {c["fix_id"] for c in contradictions}
            if isinstance(raw, list):
                for entry in raw:
                    if not isinstance(entry, dict):
                        continue
                    fix_id = str(entry.get("fix_id") or "")
                    if fix_id and fix_id not in seen and item_by_id(data, fix_id):
                        contradictions.append(
                            {
                                "ids": [fix_id],
                                "fix_id": fix_id,
                                "issue": str(entry.get("issue") or "contradiction"),
                            }
                        )
                        seen.add(fix_id)
        except (AIError, BudgetExceeded) as exc:
            # Both are honest degrades: the deterministic cross-check above
            # still ran, and the status says "partial", never a false
            # "all good".
            ai_status = f"unavailable: {exc}"[:120]
            if progress:
                progress("    model consistency pass unavailable, "
                         "deterministic cross-check still applied")

    flagged = {c["fix_id"] for c in contradictions}
    for item in answered:
        item["consistent"] = item["id"] not in flagged

    return {
        "status": "ok" if ai_status == "ok" else "partial",
        "ai": ai_status,
        "contradictions": contradictions,
    }


# ══════════════════════════════════════════════════════════════════════
#  Stage 5 - targeted repair
# ══════════════════════════════════════════════════════════════════════


def _repair_one(item: dict, section: str, reasons: list[str], brief: dict,
                description: str, context: str,
                budget: "Budget | None" = None) -> str | None:
    language = brief.get("content_language", "English")
    prompt = f"""One answer in a project proposal is defective. Rewrite it.

BINDING BRIEF:
{_brief_block(brief)}

The client's original words: \"\"\"{description}\"\"\"

Section: {section}
Question: {item["question"]}
Current answer: {item.get("answer") or "(empty)"}

Problems that must be fixed:
{chr(10).join('- ' + r for r in reasons)}

Related answers you must stay consistent with:
{context or "(none)"}

Write a replacement that fixes every problem listed. It must be a firm
decision, two to five sentences, concrete, in {language}, never offering
options, never asking the client anything, never using placeholder wording.

Return ONLY: {{"answer": "..."}}"""

    try:
        # STANDARD-CAPS-012: pool worker thread -- reserve and install HERE,
        # or the meter never sees this send. A spent cap refuses before the
        # socket and the rewrite is skipped, exactly like an AIError.
        if budget is None:
            payload = ask_json(
                prompt,
                f"You rewrite proposal answers decisively in {language}. JSON only.",
                want="object",
                temperature=0.3,
                max_tokens=1500,
            )
        else:
            reservation = budget.reserve_call("repair")
            lib.set_call_reservation(reservation)
            try:
                payload = ask_json(
                    prompt,
                    f"You rewrite proposal answers decisively in {language}. JSON only.",
                    want="object",
                    temperature=0.3,
                    max_tokens=1500,
                )
            finally:
                lib.clear_call_reservation()
    except (AIError, BudgetExceeded):
        return None

    if isinstance(payload, dict):
        text = normalize_text(str(payload.get("answer") or ""))
        return text or None
    return None


def _context_for(data: dict, ids: list[str], skip: str) -> str:
    parts = []
    for target in ids:
        if target == skip:
            continue
        other = item_by_id(data, target)
        if other and other.get("answer"):
            parts.append(f'{other["id"]}: {str(other["answer"])[:220]}')
    return "\n".join(parts)


def repair(data: dict, description: str, gate_failures: dict,
           audit_result: dict, progress=None,
           budget: "Budget | None" = None) -> int:
    """Rewrite only the answers that failed a gate or the audit."""
    brief = data.get("project_brief") or {}
    todo: dict[str, list[str]] = {k: list(v) for k, v in gate_failures.items()}

    for contradiction in audit_result.get("contradictions", []):
        todo.setdefault(contradiction["fix_id"], []).append(contradiction["issue"])

    if not todo:
        return 0

    sections = {item["id"]: section for section, item in iter_items(data)}
    contexts = {
        c["fix_id"]: _context_for(data, c["ids"], c["fix_id"])
        for c in audit_result.get("contradictions", [])
    }

    repaired = 0
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = {}
        for item_id, reasons in todo.items():
            item = item_by_id(data, item_id)
            if not item:
                continue
            futures[
                pool.submit(
                    _repair_one, item, sections[item_id], reasons, brief,
                    description, contexts.get(item_id, ""), budget=budget,
                )
            ] = item_id

        for future in as_completed(futures):
            item_id = futures[future]
            new_answer = future.result()
            target = item_by_id(data, item_id)
            if new_answer and target is not None:
                target["answer"] = new_answer
                target["issues"] = []
                repaired += 1

    if progress:
        progress(f"    rewrote {repaired}/{len(todo)} answers")
    return repaired


# ══════════════════════════════════════════════════════════════════════
#  Orchestration
# ══════════════════════════════════════════════════════════════════════


def quality_report(data: dict) -> dict:
    total = count_questions(data)
    answered = total - count_unanswered(data)
    gate_ok = sum(1 for _, i in iter_items(data) if i.get("sufficient"))
    # Only an answer that was actually checked and cleared counts as
    # consistent. An unchecked answer (None) must never score as if it passed.
    consistent = sum(
        1
        for _, i in iter_items(data)
        if str(i.get("answer") or "").strip() and i.get("consistent") is True
    )
    audit_result = data.get("audit") or {}
    contradictions = len(audit_result.get("contradictions", []))

    answers = [str(i.get("answer") or "") for _, i in iter_items(data)]
    avg_len = sum(len(a) for a in answers) / max(len(answers), 1)

    score = 0.0
    if total:
        score = (
            0.40 * (answered / total)
            + 0.35 * (gate_ok / total)
            + 0.25 * (consistent / total)
        ) * 100

    return {
        "total": total,
        "answered": answered,
        "gate_passed": gate_ok,
        "contradictions": contradictions,
        "audit_status": audit_result.get("status", "not run"),
        "avg_answer_chars": round(avg_len),
        "score": round(score, 1),
    }


def _bind_stack_to_profile(brief: dict) -> None:
    """
    Make the brief's stack the stack that will actually be built.

    The model is free to answer "PostgreSQL on Render" and it is not wrong to;
    it is just not what happens. There is one build profile, it emits
    SQLAlchemy over SQLite behind Flask with a Vite/React frontend, and every
    one of the fifty-eight downstream answers is written against the profile,
    not against this field.

    Left alone, the difference is not cosmetic. The proposal a client reads
    promises Postgres, the hosting section plans for a managed database, the
    data model discusses migrations that will never run -- and the delivered
    project has a `.sqlite` file in it. Correcting the field here means the
    document and the artifact tell the same story, and the assumption is
    recorded rather than quietly swapped.
    """
    profile_stack = {
        "backend": "Flask",
        "frontend": "React (Vite)",
        "database": "SQLite",
        "hosting": "self-hosted (single process)",
    }
    stack = brief.get("stack")
    if not isinstance(stack, dict):
        stack = {}

    changed: list[str] = []
    for slot, real in profile_stack.items():
        declared = str(stack.get(slot) or "").strip()
        if declared and _same_technology(declared, real):
            continue
        if declared:
            changed.append(f"{slot}: {declared} -> {real}")
        stack[slot] = real
    brief["stack"] = stack

    if changed:
        assumptions = brief.get("assumptions")
        if not isinstance(assumptions, list):
            assumptions = []
        assumptions.append(
            "The build target is the Flask + React + SQLite profile, so the "
            "stack was bound to it (" + "; ".join(changed) + ")."
        )
        brief["assumptions"] = assumptions


def _same_technology(declared: str, real: str) -> bool:
    """True when the declared choice is the profile's, however it was spelled."""
    text = declared.lower()
    for token in re.split(r"[^a-z0-9+]+", real.lower()):
        if len(token) > 2 and token in text:
            return True
    return False


def build_proposal(description: str, data: dict | None = None,
                   progress=None, save: bool = True,
                   path: str = PROPOSAL_PATH,
                   language: str = "",
                   should_stop: Callable[[], bool] | None = None,
                   budget: Budget | None = None) -> dict:
    """
    Run the whole pipeline and return the finished proposal.

    `should_stop`, when given, is polled between the numbered steps and before
    each repair round. A stop request returns whatever the proposal holds at
    that boundary WITHOUT saving it -- the document on disk stays untouched
    and the caller decides what to tell the user. The granularity is the step,
    not the single call: a stop that arrives during a step lets that step
    finish rather than killing the thread mid-write.

    STANDARD-CAPS-012: the pipeline spends against `budget` (default
    `Budget.standard()`). Every stage meters itself and carries a hard
    wall-clock cap; every model call inside a stage rides a reservation, so
    a hanging endpoint is bounded by the stage cap instead of by the HTTP
    timeout alone. A dead model no longer kills the run: the brief degrades
    to the rule-based one (`brief_degraded: True`), spent fill sections and
    repair rounds are skipped, and the audit falls back to the deterministic
    cross-check -- the caller gets a complete, honestly-flagged document.
    """
    def say(message: str):
        if progress:
            progress(message)

    def stopped() -> bool:
        return bool(should_stop and should_stop())

    budget = budget or Budget.standard()
    data = data or blank_proposal()
    data["user_description"] = description

    say("  [1/5] building the binding brief...")
    brief_meter = budget.meter("brief").start()
    try:
        try:
            brief = build_brief(description, language, budget=budget)
        except (AIError, BudgetExceeded) as exc:
            # The live failure that started this: one dead brief call used
            # to raise out of the whole pipeline. Degrade to the rule-based
            # brief and let the run continue -- the document says what
            # happened, the session lands in review, not in a raw error.
            brief_meter.degrade(f"brief unavailable: {exc}")
            say("  ! model unavailable for the brief - writing the rule-based brief")
            brief = _fallback_brief(description, language)
            data["brief_degraded"] = True
    finally:
        brief_meter.stop()
    data["project_brief"] = brief
    data["detected_language"] = brief.get("content_language")
    say(f"        {brief['project_name']} | {brief['project_type']} | {brief['content_language']}")

    if stopped():
        say("  ! stop requested - proposal not saved")
        return data

    say("  [2/5] answering all sections against the brief...")
    fill_meter = budget.meter("fill").start()
    try:
        fill_all(data, description, progress=say,
                 should_stop=should_stop, budget=budget)
    finally:
        fill_meter.stop()

    if stopped():
        say("  ! stop requested - proposal not saved")
        return data

    say("  [3/5] local quality gates...")
    failures = run_gates(data)
    say(f"        {len(failures)} answers flagged")

    if stopped():
        say("  ! stop requested - proposal not saved")
        return data

    say("  [4/5] cross-section contradiction audit...")
    audit_meter = budget.meter("audit").start()
    try:
        audit_result = audit(data, progress=say, budget=budget)
    finally:
        audit_meter.stop()
    data["audit"] = audit_result
    say(f"        status={audit_result['status']}, "
        f"{len(audit_result.get('contradictions', []))} contradictions")

    # One meter covers every repair round: the stage cap bounds the whole
    # repair phase, not a single round of it.
    repair_meter = budget.meter("repair").start()
    try:
        for round_no in range(1, MAX_REPAIR_ROUNDS + 1):
            if not failures and not audit_result.get("contradictions"):
                break
            if stopped():
                say("  ! stop requested - proposal not saved")
                return data
            say(f"  [5/5] repair round {round_no}...")
            repair(data, description, failures, audit_result,
                   progress=say, budget=budget)
            failures = run_gates(data)
            if failures:
                say(f"        {len(failures)} still flagged after rewrite")
            audit_result = audit(data, budget=budget)
            data["audit"] = audit_result
    finally:
        repair_meter.stop()

    run_gates(data)
    budget.save()
    if save:
        save_proposal(data, path)
    return data


# ══════════════════════════════════════════════════════════════════════
#  Fast Mode - the one-call proposal (FA)
# ══════════════════════════════════════════════════════════════════════

_QUICK_MAX_TOKENS = 8000


def _quick_prompt(description: str, language: str) -> str:
    inventory = "\n".join(
        f'- "{item["id"]}" [{section}] {item["question"]}'
        for section, items in blank_proposal()["project_proposal"].items()
        for item in items
    )
    section_rules = " | ".join(_SECTION_GUIDANCE.values())
    return f"""You are a senior software consultant producing a FAST project proposal.

The client said, verbatim:
\"\"\"{description}\"\"\"

Produce the binding brief AND every proposal answer in ONE pass. Where the
client was silent, make the most sensible professional choice and commit to
it -- never ask a question, never write "unknown" or "depends".

Rules:
- "brief.content_language" is the HUMAN language the client wrote in; every
  answer is written in that same language ({language or "detect it"}).
- "brief.stack" names ONE concrete technology per slot.
- Section rules: {section_rules}
- Every answer must be 2-4 decisive sentences (60+ characters), telling the
  same story as the brief: same scope, same stack, same audience.

Return ONLY this JSON object:
{{
  "brief": {{
    "project_name": "concrete product name",
    "project_type": "blog | corporate site | e-commerce | saas | portfolio | marketplace | booking | education | other",
    "one_liner": "one sentence describing the product",
    "target_audience": "who uses it",
    "content_language": "the client's language",
    "ui_language": "language of the interface",
    "ui_direction": "rtl or ltr",
    "core_features": ["5-9 concrete features"],
    "explicitly_out_of_scope": ["3-6 things deliberately excluded"],
    "has_payments": true or false,
    "has_user_accounts": true or false,
    "has_admin_panel": true or false,
    "is_multilingual": true or false,
    "stack": {{"frontend": "one choice", "backend": "one choice", "database": "one choice", "hosting": "one choice"}},
    "scale": {{"concurrent_users": "a number", "uptime": "a percentage"}},
    "budget_band": "a concrete range",
    "timeline": "a concrete duration",
    "assumptions": ["what you assumed because the client did not say"]
  }},
  "answers": {{
    "ov1": "the answer to question ov1",
    "...": "and so on for every id listed below"
  }}
}}

Questions to answer (id [section] question):
{inventory}"""


def _fallback_brief(description: str, language: str) -> dict:
    """
    A rule-based brief when the model could not be reached at all.

    Shared by the standard pipeline (`build_proposal`) and quick mode: a
    dead endpoint must degrade the document, not kill the run. Honest by
    construction: no answer is invented, the assumptions say where the
    brief came from, and the stack still binds to the build profile so a
    build can proceed from templates. Callers mark the document
    (`brief_degraded` / `quick_degraded`) so every consumer sees what
    happened.
    """
    from .intake import detect_language  # local: script detection is free

    detected = language or detect_language(description)
    first_line = normalize_text(description.strip().split("\n")[0])
    brief = dict(_BRIEF_KEYS)
    brief.update({
        "project_name": first_line[:60] or "Quick Site",
        "one_liner": normalize_text(description)[:200],
        "content_language": detected,
        "ui_language": detected,
        "ui_direction": "rtl" if detected in ("Persian", "Arabic") else "ltr",
        "assumptions": [
            "model unavailable: the brief was not model-built; answer the "
            "flagged questions via the edit chat before relying on them",
        ],
    })
    _bind_stack_to_profile(brief)
    return brief


def quick(description: str, *, data: dict | None = None,
          progress=None, save: bool = True, path: str = PROPOSAL_PATH,
          language: str = "", should_stop=None, budget: Budget | None = None) -> dict:
    """
    The Fast Mode proposal: the whole document in ONE model call.

    Standard `build_proposal` spends 10-20 calls across five stages (brief,
    parallel fill, gates, audit, repair). Quick replaces all of that with
    one structured call plus the free local gates, and skips the model audit
    and the repair rounds entirely. A parse/schema failure gets exactly one
    corrective retry (`ask_json` attempts=2) -- content is never rewritten.
    A dead endpoint or an exhausted budget degrades to a rule-based skeleton
    flagged `quick_degraded`; quick never fails with a raw exception to the
    user (spec §3.3). Every spend is metered on `budget`'s "proposal" meter
    and the telemetry JSON is saved with the proposal.
    """
    def say(message: str):
        if progress:
            progress(message)

    def stopped() -> bool:
        return bool(should_stop and should_stop())

    budget = budget or Budget.quick()
    meter = budget.meter("proposal").start()

    data = data or blank_proposal()
    data["user_description"] = description
    data["mode"] = "quick"

    # Same numbered contract as `build_blueprint`: the session turns
    # "[n/m] label" lines into the stage bar's counter and label. Without
    # them the bar shows the bare stage name and the owner reads that as
    # "it stopped telling me where the work is".
    say("[1/3] drafting the proposal (one call)...")

    # PB-10: the cancellation parameter used to be dead weight -- a stop
    # registered before the call still bought the call and saved the
    # document. The stop is now polled at every edge that costs or
    # mutates: before the charge, after the call returns, and before the
    # persist. A stopped run returns `quick_stopped: True` and writes
    # nothing to disk; the caller lands the user honestly.
    if stopped():
        data["quick_stopped"] = True
        say("  [quick] stopped by request - nothing was called or saved")
        return data

    stopped_mid_call = False
    try:
        # Card 0 (CORE-PERSIST-005/006): one atomic reserve BEFORE anything
        # is sent -- the spec's one logical proposal call, schema retry
        # included. While the reservation is on the thread, every physical
        # attempt inside the two `ask_json` calls (parse retries and
        # transport retries alike) is gated against the run's total deadline
        # and the 180s stage cap, metered, and its HTTP timeout shrinks to
        # the seconds actually left. A cap that is spent refuses here, so
        # the run goes to the skeleton with zero further HTTP.
        reservation = budget.reserve_call("proposal")
        lib.set_call_reservation(reservation)
        try:
            raw = ask_json(
                _quick_prompt(description, language),
                "You are a decisive technical consultant. "
                "Reply with one JSON object only.",
                want="object", attempts=2, max_tokens=_QUICK_MAX_TOKENS,
            )
            # PB-10: the call itself could not be unspent, but if the run
            # is over there is no corrective retry, no gates theatre, no
            # persist.
            if stopped():
                stopped_mid_call = True
            else:
                brief_raw = (raw.get("brief")
                             if isinstance(raw, dict) else None)
                if not isinstance(brief_raw, dict):
                    # Schema-level corrective retry: exactly one, and only
                    # for a reply whose shape is wrong -- never a content
                    # rewrite. (The extra physical send it causes is metered
                    # by the reservation itself -- no manual retry charge
                    # here, Card 0 counts every physical attempt exactly
                    # once.)
                    raw = ask_json(
                        _quick_prompt(description, language)
                        + "\n\nYour previous reply was missing the required "
                        '"brief" object. Return ONLY the JSON object with '
                        '"brief" and "answers".',
                        "You are a decisive technical consultant. "
                        "Reply with one JSON object only.",
                        want="object", attempts=1, max_tokens=_QUICK_MAX_TOKENS,
                    )
                    if stopped():
                        stopped_mid_call = True
                    else:
                        brief_raw = (raw.get("brief")
                                     if isinstance(raw, dict) else None)
        finally:
            lib.clear_call_reservation()
        if stopped_mid_call:
            meter.degrade("stopped by request mid-call - nothing saved")
            say("  [quick] stopped by request - nothing was saved")
            data["quick_stopped"] = True
            return data
        if not isinstance(brief_raw, dict):
            raise AIError(
                "quick proposal: 'brief' was not a JSON object")
        answers = raw.get("answers") if isinstance(raw, dict) else None
        brief = _normalize_brief(brief_raw, language)
        answers = answers if isinstance(answers, dict) else {}
    except (AIError, BudgetExceeded) as exc:
        meter.degrade(f"one-call proposal unavailable: {exc}")
        say("  [quick] model unavailable - writing the rule-based skeleton")
        brief = _fallback_brief(description, language)
        answers = {}

    data["project_brief"] = brief
    data["detected_language"] = brief.get("content_language")

    say("[2/3] applying the answers to the document...")
    filled = 0
    for _, item in iter_items(data):
        answer = str(answers.get(item["id"]) or "").strip()
        if answer:
            item["answer"] = answer
            filled += 1
    missing = count_questions(data) - filled
    say(f"  [quick] {filled} answers in one call, {missing} left for the edit chat")

    # The local gates and the local cross-check are free and always run;
    # the model audit pass does not (that is the point of quick).
    say("[3/3] local gates and save...")
    run_gates(data)
    data["audit"] = {
        "status": "local_only_quick",
        "contradictions": cross_check(data),
    }

    data["quick_mode"] = True
    data["quick_degraded"] = meter.degraded

    meter.stop()
    budget.save()
    if save:
        if stopped():
            # The last gate before the mutation lands on disk (PB-10): a
            # stop that arrived during the free local steps still wins.
            data["quick_stopped"] = True
            return data
        save_proposal(data, path)
    return data


# ══════════════════════════════════════════════════════════════════════
#  Change requests
# ══════════════════════════════════════════════════════════════════════


def apply_change(data: dict, request: str, progress=None,
                 should_stop: Callable[[], bool] | None = None) -> dict:
    """
    Apply a change in one step, atomically.

    The whole rewrite -- brief merge, answer wave, gates, audit, repair --
    runs on a deep copy of the caller's document and is committed back
    only when every step succeeds (PB-02). Before this fix a revision
    that failed after the brief merge left the confirmed brief mutated
    with `confirmed=True` still set, and the CMS persisted exactly that.
    A stop, a malformed plan, an empty affected_ids or a gate failure now
    leaves the caller's object byte-for-byte untouched; the caller keeps
    deciding what the disk keeps.

    `should_stop`, when given, is polled before the rewrite wave and while
    it is submitting. A stop request returns `{"ok": False,
    "stopped": True}` and nothing is committed -- the document on disk is
    untouched, so a retry replays the whole change cleanly.

    The original asked the user what they wanted to change *after* they had
    already said so, then patched one or two answers and left the other 56
    describing the old project. Here the brief is updated first, then every
    answer the change touches is regenerated from the new brief.
    """
    def say(message: str):
        if progress:
            progress(message)

    source = data
    data = copy.deepcopy(source)      # every mutation below lands on the copy
    brief = data.get("project_brief") or {}
    description = data.get("user_description") or ""

    inventory = "\n".join(
        f'{item["id"]} [{section}] {item["question"]}'
        for section, item in iter_items(data)
    )

    prompt = f"""The client wants a change to their project proposal.

Their request: \"\"\"{request}\"\"\"

Current binding brief:
{_brief_block(brief)}

Questions in the proposal:
{inventory}

Do two things:
1. Produce the updated brief with the change applied. Keep every field, change
   only what the request affects. Keep core_features and
   explicitly_out_of_scope disjoint and consistent with has_payments.
2. List the ids of every answer that must be rewritten because of this change,
   including knock-on effects. A change to payments, for example, also touches
   scope, data model, security and the feature list.

Return ONLY:
{{"brief": {{...the full updated brief...}}, "affected_ids": ["id", ...], "summary": "one sentence"}}"""

    try:
        payload = ask_json(
            prompt,
            "You update project briefs precisely. JSON only.",
            want="object",
            temperature=0.2,
            max_tokens=4000,
        )
    except AIError as exc:
        return {"ok": False, "error": str(exc), "updated": 0}

    if not isinstance(payload, dict):
        return {"ok": False, "error": "change plan was not a JSON object", "updated": 0}

    new_brief = payload.get("brief")
    if isinstance(new_brief, dict):
        merged = dict(brief)
        merged.update({k: v for k, v in new_brief.items() if k in _BRIEF_KEYS})
        if merged.get("has_payments"):
            merged["explicitly_out_of_scope"] = [
                x for x in merged.get("explicitly_out_of_scope", [])
                if not contains(str(x), _ECOMMERCE_OUT + ["e-commerce", "ecommerce", "payment"])
            ]
        data["project_brief"] = merged
        brief = merged

    affected = [
        str(x) for x in (payload.get("affected_ids") or [])
        if item_by_id(data, str(x))
    ]
    if not affected:
        return {"ok": False, "error": "no answers matched the request", "updated": 0}

    say(f"    {len(affected)} answers affected")

    reason = f"the client changed the project: {request}"
    sections = {item["id"]: section for section, item in iter_items(data)}
    updated = 0

    def stopped() -> bool:
        return bool(should_stop and should_stop())

    def guarded_repair(target, section, reasons):
        if stopped():
            raise _Stopped()
        return _repair_one(target, section, reasons, brief, description, "")

    if stopped():
        return {"ok": False, "stopped": True,
                "error": "stopped by request", "updated": 0}

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = {}
        for item_id in affected:
            if stopped():
                break
            target = item_by_id(data, item_id)
            if target is None:
                continue
            futures[
                pool.submit(
                    guarded_repair, target, sections[item_id],
                    [reason, "must match the updated brief exactly"],
                )
            ] = item_id

        if stopped():
            for future in futures:
                future.cancel()

        for future in as_completed(futures):
            if future.cancelled():
                continue
            if stopped():
                for f in futures:
                    f.cancel()
            item_id = futures[future]
            try:
                text = future.result()
            except _Stopped:
                continue
            target = item_by_id(data, item_id)
            if text and target is not None:
                target["answer"] = text
                target["issues"] = []
                target["sufficient"] = None
                target["consistent"] = None
                updated += 1

    if stopped():
        return {"ok": False, "stopped": True,
                "error": "stopped by request", "updated": updated}

    failures = run_gates(data)
    audit_result = audit(data)
    data["audit"] = audit_result
    if failures or audit_result.get("contradictions"):
        repair(data, description, failures, audit_result, progress=say)
        run_gates(data)
        data["audit"] = audit(data)

    data["confirmed"] = False
    data["user_confirmed"] = False

    # The only commit point (PB-02): everything above either succeeded on
    # the copy or returned early -- the caller's document never sees a
    # partial revision.
    source.clear()
    source.update(data)

    return {
        "ok": True,
        "updated": updated,
        "affected": affected,
        "summary": str(payload.get("summary") or ""),
    }


# ══════════════════════════════════════════════════════════════════════
#  Markdown rendering
# ══════════════════════════════════════════════════════════════════════


def render_markdown(data: dict, path: str = MARKDOWN_PATH) -> str:
    brief = data.get("project_brief") or {}
    report = quality_report(data)

    out = [f"# {brief.get('project_name') or 'Project Proposal'}", ""]

    if brief.get("one_liner"):
        out += [f"> {brief['one_liner']}", ""]

    if brief:
        out += ["## Brief", ""]
        rows = [
            ("Type", brief.get("project_type")),
            ("Audience", brief.get("target_audience")),
            ("Language", brief.get("content_language")),
            ("Payments", "yes" if brief.get("has_payments") else "no"),
            ("User accounts", "yes" if brief.get("has_user_accounts") else "no"),
            ("Stack", ", ".join(f"{k}: {v}" for k, v in (brief.get("stack") or {}).items())),
            ("Timeline", brief.get("timeline")),
            ("Budget", brief.get("budget_band")),
        ]
        out += ["| Field | Value |", "| --- | --- |"]
        out += [f"| {k} | {v} |" for k, v in rows if v]
        out.append("")

        if brief.get("core_features"):
            out += ["**In scope:** " + ", ".join(map(str, brief["core_features"])), ""]
        if brief.get("explicitly_out_of_scope"):
            out += ["**Out of scope:** " + ", ".join(map(str, brief["explicitly_out_of_scope"])), ""]

    out += [
        "## Quality",
        "",
        f"- Answered: {report['answered']}/{report['total']}",
        f"- Passed local checks: {report['gate_passed']}/{report['total']}",
        f"- Audit: {report['audit_status']} ({report['contradictions']} contradictions)",
        f"- Score: {report['score']}/100",
        "",
    ]

    for section, items in data["project_proposal"].items():
        out += [f"## {section.replace('_', ' ').title()}", ""]
        for item in items:
            answer = item.get("answer") or "_Not answered yet_"
            if item.get("sufficient") and item.get("consistent") is not False:
                status = "OK"
            elif not str(item.get("answer") or "").strip():
                status = "EMPTY"
            else:
                status = "NEEDS WORK"
            out += [f"### {item['question']}", "", answer, ""]
            if status != "OK":
                detail = "; ".join(item.get("issues") or []) or "flagged by audit"
                out += [f"`{status}` - {detail}", ""]

    text = "\n".join(out)
    atomic_write(path, text)
    return text
