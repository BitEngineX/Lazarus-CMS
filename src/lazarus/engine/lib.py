"""
Robust AI client for Lazarus Engine.

Key differences from the original:
  * API key comes from the environment (LAZARUS_API_KEY / OPENAI_API_KEY),
    with an optional .env file. The hardcoded key is gone.
  * Failures raise AIError instead of returning a string that starts with
    "Error:". The old behaviour meant an error message could silently be
    written into the proposal as if it were a real answer.
  * Automatic retry with exponential backoff on 429 / 5xx / timeouts.
  * ask_json() returns parsed JSON, with a tolerant extractor that survives
    code fences, prose padding and trailing commas.
  * Thread-safe (a requests.Session per thread) so sections can be filled
    in parallel.
"""

from __future__ import annotations

import json
import os
import random
import re
import sys
import tempfile
import threading
import time
import unicodedata

import requests

# ─────────────────────────── configuration ────────────────────────────

DEFAULT_URL = "https://opencode.ai/zen/v1/chat/completions"
DEFAULT_MODEL = "deepseek-v4-flash-free"

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def _dotenv_candidates() -> list[str]:
    """
    Where a .env could be, nearest first.

    Standalone, lib.py sat next to the .env and one path was enough. Packaged,
    it sits four directories down in src/lazarus/engine/, and the .env stays at
    the repo root where it is covered by .gitignore - so looking only beside
    this file finds nothing, and the engine reports a working endpoint with no
    key behind it. Walking up from both this file and the working directory
    covers being run as a package, as a script, and from a checkout.
    """
    seen: list[str] = []
    for start in (_SCRIPT_DIR, os.getcwd()):
        current = start
        while True:
            if current not in seen:
                seen.append(current)
            parent = os.path.dirname(current)
            if parent == current:
                break
            current = parent
    return [os.path.join(d, ".env") for d in seen]


def _load_dotenv() -> None:
    """Minimal .env loader so no extra dependency is required.

    Nearest file wins, and a real environment variable beats every file: this
    only ever calls setdefault, so an operator who exported a key keeps it.
    """
    for path in _dotenv_candidates():
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, _, value = line.partition("=")
                    os.environ.setdefault(key.strip(),
                                          value.strip().strip("'\""))
        except OSError:
            continue


_load_dotenv()


def _env_key() -> str:
    for name in ("LAZARUS_API_KEY", "OPENAI_API_KEY", "API_KEY"):
        value = os.environ.get(name)
        if value:
            return value
    return ""


# Credentials are read at call time, never captured at import time.
#
# Standalone, the engine is started once with a fixed .env, so a module
# constant was fine. Inside the CMS it is not: the admin panel edits the key
# and the model while the process keeps running, and a constant frozen during
# `import` would keep using whatever was set when Flask booted. Every request
# would silently talk to the wrong endpoint until a restart.
#
# So the environment only supplies the *defaults*, and `use_config()` lets the
# CMS override them. The lock keeps a mid-flight edit from being read half
# applied by a worker thread.
_settings_lock = threading.Lock()
_settings = {
    "url": os.environ.get("LAZARUS_API_URL", DEFAULT_URL),
    "key": _env_key(),
    "model": os.environ.get("LAZARUS_MODEL", DEFAULT_MODEL),
}

# The failover chain (SELF-HEAL, 2026-10). The settings page saves every
# model entry the user adds; before this, `use_config` read only `api` and
# the rest were decoration -- a dead primary meant a dead build even when
# three working endpoints sat in the same file. Filled by `use_config`
# from `config["models"]`, ordered, deduped, primary excluded.
_fallbacks: list[dict] = []


def _normalise_url(url: str) -> str:
    """
    Accept both a base URL and a full chat-completions URL.

    The engine's own default is the full path; the CMS settings page stores a
    base like `https://api.openai.com/v1`. Rather than make the user know the
    difference, the missing suffix is added here.
    """
    url = (url or "").strip().rstrip("/")
    if not url:
        return ""
    if url.endswith("/chat/completions"):
        return url
    return url + "/chat/completions"


def configure(*, url: str | None = None, key: str | None = None,
              model: str | None = None) -> None:
    """
    Point the engine at an endpoint. Arguments left as None keep their
    current value, so a caller can change only the model.
    """
    with _settings_lock:
        if url is not None:
            _settings["url"] = _normalise_url(url) or DEFAULT_URL
        if key is not None:
            _settings["key"] = key.strip()
        if model is not None and model.strip():
            _settings["model"] = model.strip()


def use_config(config) -> None:
    """
    Take the endpoint from a CMS `Config`.

    This is the single seam between the engine and the CMS settings page. It
    reads `config.data["api"]` and `config.data["models"]` -- the api entry
    becomes the primary endpoint, every usable models entry becomes a
    failover candidate -- and nothing else, so the engine never learns about
    passwords, session secrets or any other part of that file.
    """
    data = getattr(config, "data", None) or {}
    api = data.get("api") or {}
    configure(url=api.get("url") or "",
              key=api.get("key") or "",
              model=api.get("model") or "")
    set_fallbacks(data.get("models") or [])


def _candidate(entry) -> dict | None:
    """Normalise one models-list entry into a failover candidate."""
    if not isinstance(entry, dict):
        return None
    url = _normalise_url(entry.get("url") or "")
    key = (entry.get("key") or "").strip()
    if not url or not key:
        return None
    model = (entry.get("model") or entry.get("name") or "").strip()
    return {"url": url, "key": key, "model": model}


def set_fallbacks(entries) -> None:
    """
    Replace the failover chain from raw saved entries.

    Entries without a url or a key cannot answer a call and are dropped;
    duplicates -- the settings page happily saves the same endpoint twice --
    and the primary itself are dropped, so a handover never retries an
    endpoint the walk has already left behind.
    """
    global _fallbacks
    chain: list[dict] = []
    with _settings_lock:
        primary = (_settings["url"], _settings["key"], _settings["model"])
        for entry in entries or []:
            cand = _candidate(entry)
            if cand is None:
                continue
            ident = (cand["url"], cand["key"], cand["model"])
            if ident == primary:
                continue
            if any(ident == (f["url"], f["key"], f["model"])
                   for f in chain):
                continue
            chain.append(cand)
        _fallbacks = chain


def clear_fallbacks() -> None:
    """Empty the chain -- callers that change identity use this."""
    global _fallbacks
    _fallbacks = []


def fallbacks() -> tuple[dict, ...]:
    """The current failover chain, read-only copy, primary excluded."""
    with _settings_lock:
        return tuple(dict(f) for f in _fallbacks)


def credentials() -> tuple[str, str, str]:
    """The (url, key, model) in force right now."""
    with _settings_lock:
        return _settings["url"], _settings["key"], _settings["model"]


def has_key() -> bool:
    """
    Whether a call could be attempted at all.

    Callers use this to pick a degraded offline path instead of walking into
    a guaranteed AIError.
    """
    with _settings_lock:
        return bool(_settings["key"])


def describe_endpoint() -> str:
    """
    The endpoint in a form safe to log: URL and model, never the key.
    """
    url, _, model = credentials()
    return f"{url} ({model})"

MAX_RETRIES = int(os.environ.get("LAZARUS_MAX_RETRIES", "4"))
TIMEOUT = int(os.environ.get("LAZARUS_TIMEOUT", "180"))

# A reasoning model that runs out of budget mid-thought returns empty content
# (finish_reason == "length"). When that happens ask_ai grows the budget and
# retries instead of burning every attempt on the same truncated reply; this
# caps how far it will grow.
MAX_OUTPUT_TOKENS = int(os.environ.get("LAZARUS_MAX_OUTPUT_TOKENS", "16000"))

# Populated by the callers so a run can report how much it cost.
STATS = {"calls": 0, "retries": 0, "failures": 0, "fallbacks": 0}
_stats_lock = threading.Lock()

_thread_local = threading.local()

# ── the budget-aware send gate (STATE Card 0) ─────────────────────────
# One unified reserve/charge/cancel contract feeds both quick and standard
# paths: a stage reserves a call atomically BEFORE anything is sent
# (`Budget.reserve_call`), every physical HTTP attempt -- transport retries
# included -- is charged to the meter while the reservation is on this
# thread, and a reservation that never reached the network is refunded via
# `CallReservation.cancel()`. The thread-local is the seam between the two
# layers: the stage sets it, ask_ai consults it before every Session.post,
# so a cap that is spent stops a send instead of annotating one. No context
# set means exactly the pre-contract behaviour -- CLI and tests pay nothing.
_call_reservation_local = threading.local()


def set_call_reservation(reservation) -> None:
    """Route ask_ai's physical attempts through `reservation` on THIS thread."""
    _call_reservation_local.reservation = reservation


def clear_call_reservation() -> None:
    """Drop this thread's reservation. The stage's finally calls this."""
    _call_reservation_local.reservation = None


# ── retry liveness ────────────────────────────────────────────────────
# A transport retry used to be silent: under a rate limit one ask_ai call
# sits minutes between attempts with nothing on the job line, so a stage
# that is patiently waiting reads as frozen -- the owner's report against
# 5.13.2 was exactly that: "build · 0/26 · INIT_BACKEND ..." and no
# movement, then a raw English 429 dump in the chat. ask_ai calls this
# thread's listener before every retry sleep with what died, which try
# comes next, how many there are and how long the wait is. The jobs layer
# turns the facts into a Persian note on the running step; callers that
# set no listener (CLI, tests) pay nothing.
_retry_listener_local = threading.local()


def set_retry_listener(fn) -> None:
    """Register fn(kind, try_no, total, wait) for ask_ai retries on THIS thread."""
    _retry_listener_local.listener = fn


def clear_retry_listener() -> None:
    """Drop this thread's listener. The worker's `finally` calls this."""
    _retry_listener_local.listener = None


def _notify_retry(kind: str, try_no: int, total: int, wait: float) -> None:
    fn = getattr(_retry_listener_local, "listener", None)
    if fn is None:
        return
    try:
        fn(kind, int(try_no), int(total), float(wait))
    except Exception:
        pass  # a broken listener must never break the call it reports


class AIError(RuntimeError):
    """Raised when the model could not be reached or produced nothing usable."""


def _session() -> requests.Session:
    session = getattr(_thread_local, "session", None)
    if session is None:
        session = requests.Session()
        _thread_local.session = session
    return session


def _bump(field: str) -> None:
    with _stats_lock:
        STATS[field] = STATS.get(field, 0) + 1


def stats_snapshot() -> dict:
    """A consistent copy of the call counters, for the settings page."""
    with _stats_lock:
        return dict(STATS)


# ───────────────────────────── core call ──────────────────────────────


def ask_ai(
    prompt: str,
    system: str = "You are a senior software consultant.",
    *,
    temperature: float = 0.3,
    max_tokens: int = 4096,
    retries: int | None = None,
) -> str:
    """
    Send one prompt and return the text response.

    Raises AIError on failure -- it never returns an error string, because a
    caller cannot tell such a string apart from a genuine answer.

    SELF-HEAL failover: the call goes to the current primary endpoint first.
    If that endpoint is out -- its own retries exhausted -- the saved
    fallback chain is walked (fewer retries each, so the handover is fast),
    and a fallback that answers is promoted to primary for the rest of the
    run: the next call starts where the last one succeeded. When every
    candidate is dead the error names them all, so the user sees the full
    picture instead of the last 503.
    """
    url, key, model = credentials()
    if not key:
        raise AIError(
            "No API key. Set it in the admin settings page, or set "
            "LAZARUS_API_KEY in the environment."
        )

    retries = MAX_RETRIES if retries is None else retries

    primary = {"url": url, "key": key, "model": model}
    chain = [primary]
    seen = {(primary["url"], primary["key"], primary["model"])}
    for cand in fallbacks():
        ident = (cand["url"], cand["key"], cand["model"])
        if ident not in seen:
            seen.add(ident)
            chain.append(cand)

    errors: list[str] = []
    last_exc: AIError | None = None
    for index, cand in enumerate(chain):
        # The primary keeps the caller's full retry budget; a fallback gets
        # a short one -- it exists to answer while another endpoint cannot,
        # not to be retried into the same wall.
        cand_retries = retries if index == 0 else min(2, retries)
        try:
            content = _send_one(
                cand["url"], cand["key"], cand["model"],
                prompt, system, temperature, max_tokens,
                retries=cand_retries)
        except AIError as exc:
            last_exc = exc
            errors.append(f"{cand['url']} ({cand['model'] or 'default'}): "
                          f"{exc}")
            if index + 1 < len(chain):
                _bump("fallbacks")
                _notify_retry("fallback", index + 2, len(chain), 0)
            continue
        if index > 0:
            # Sticky promotion: this endpoint answered, so the rest of the
            # run starts here instead of re-paying the dead primary's
            # retries on every call.
            with _settings_lock:
                _settings["url"] = cand["url"]
                _settings["key"] = cand["key"]
                _settings["model"] = cand["model"]
        return content

    if len(chain) == 1:
        # The historical single-endpoint contract, unchanged: the original
        # exception object goes up verbatim, so every existing caller and
        # test reads the exact message it always read.
        raise last_exc if last_exc is not None else AIError("unknown error")
    raise AIError("all "
                  + str(len(chain))
                  + " configured endpoints failed | "
                  + " || ".join(errors))


def _send_one(url: str, key: str, model: str, prompt: str, system: str,
              temperature: float, max_tokens: int,
              *, retries: int) -> str:
    """
    One endpoint's full retry contract. Raises AIError when THIS endpoint
    is out of attempts; the failover walk above decides what that means.
    """
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    # A reasoning model spends tokens thinking before it emits the answer, out
    # of this same budget. If the ceiling only fits the answer, the reply is
    # truncated mid-thought and comes back empty -- so when that happens we
    # raise the ceiling for the next attempt instead of resending the identical
    # call that just failed. Captured in a local so a grow does not leak into
    # the caller's value.
    token_budget = max_tokens

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": temperature,
        "max_tokens": token_budget,
    }

    last_error = "unknown error"
    # What the previous attempt died of. The wait after a 429 IS the
    # backoff -- the limit told us (or our formula told us) how long -- so
    # sleeping the generic curve on top of it doubled every rate-limited
    # gap for no reason.
    last_kind = "retry"

    for attempt in range(retries + 1):
        if attempt:
            _bump("retries")
            if last_kind != "rate_limit":
                # Exponential backoff with jitter so parallel workers do
                # not all wake up at the same moment.
                wait = min(2 ** attempt, 20) + random.uniform(0, 0.75)
                _notify_retry(last_kind, attempt + 1, retries + 1, wait)
                time.sleep(wait)

        payload["max_tokens"] = token_budget

        # Card 0: the physical attempt is metered and gated here, at the
        # lowest layer, before the socket opens -- not at the logical
        # charge() the caller made. A spent cap or a passed deadline raises
        # BudgetExceeded BEFORE the send, so a run that is out of budget
        # makes zero further HTTP requests, and the request timeout shrinks
        # to the time the budget actually has left.
        reservation = getattr(_call_reservation_local, "reservation", None)
        timeout = TIMEOUT
        if reservation is not None:
            reservation.note_send(attempt)
            left = reservation.seconds_left()
            if left is not None:
                timeout = max(1, min(TIMEOUT, int(left)))

        try:
            _bump("calls")
            response = _session().post(
                url, headers=headers, json=payload, timeout=timeout
            )
        except requests.exceptions.Timeout:
            last_error = "request timed out"
            last_kind = "timeout"
            continue
        except requests.exceptions.RequestException as exc:
            last_error = f"network error: {exc}"
            last_kind = "network"
            continue

        if response.status_code in (429, 500, 502, 503, 504):
            last_error = f"HTTP {response.status_code}: {response.text[:200]}"
            if response.status_code == 429:
                # A rate limit is a clock, not a fault: retrying in two
                # seconds is pointless, and the provider usually says how
                # long to wait. Honour that, and give a plain 429 a longer
                # backoff than a 5xx so a short limit window is ridden out
                # instead of burning every attempt inside it.
                last_kind = "rate_limit"
                retry_after = response.headers.get("Retry-After")
                if retry_after and retry_after.isdigit():
                    wait = min(int(retry_after), 60)
                else:
                    wait = min(2 ** attempt * 5 + 2, 60)
                if attempt < retries:
                    # The last attempt has nothing after it to wait for;
                    # sleeping there was a dead minute before the raise.
                    _notify_retry("rate_limit", attempt + 2, retries + 1,
                                  wait)
                    time.sleep(wait)
                continue
            last_kind = "server"
            continue
        if response.status_code != 200:
            # 4xx other than rate limiting will not fix themselves.
            _bump("failures")
            raise AIError(f"HTTP {response.status_code}: {response.text[:300]}")

        try:
            body = response.json()
        except ValueError:
            last_error = f"non-JSON body: {response.text[:200]}"
            continue

        choices = body.get("choices")
        if not choices:
            last_error = f"no choices in response: {str(body)[:200]}"
            continue

        message = choices[0].get("message") or {}
        content = message.get("content")
        # The original code fell back to reasoning_content but compared the
        # result against None, so an empty string counted as success. The
        # field name also varies by gateway -- some send "reasoning_content",
        # some send "reasoning" -- so both are tried before giving up.
        if not (content or "").strip():
            content = (message.get("reasoning_content")
                       or message.get("reasoning") or "")
        content = (content or "").strip()

        if not content:
            # Empty usually means the model hit the ceiling while still
            # reasoning: finish_reason "length" and no visible text. Growing
            # the budget is the fix that actually changes the outcome; a plain
            # retry would truncate at the same place. Only grow while there is
            # still headroom, so a genuinely mute endpoint still fails closed.
            finish = (choices[0].get("finish_reason")
                      or choices[0].get("stop_reason") or "")
            if token_budget < MAX_OUTPUT_TOKENS and (
                finish == "length" or not finish
            ):
                token_budget = min(token_budget * 2, MAX_OUTPUT_TOKENS)
                last_error = f"empty content (grew budget to {token_budget})"
            else:
                last_error = "empty content"
            last_kind = "empty"
            continue

        return content

    _bump("failures")
    raise AIError(f"failed after {retries + 1} attempts: {last_error}")


# ──────────────────────────── JSON helpers ────────────────────────────


def _strip_fences(text: str) -> str:
    """Remove ```json ... ``` wrappers."""
    fence = re.search(r"```(?:json|JSON)?\s*(.*?)```", text, re.DOTALL)
    return fence.group(1).strip() if fence else text.strip()


def _scan_balanced(text: str, opener: str, closer: str) -> list[str]:
    """
    Return every balanced opener/closer span in `text`, ignoring brackets that
    appear inside JSON strings. Far more reliable than find('[') + rfind(']'),
    which breaks the moment an answer itself contains a bracket.
    """
    spans: list[str] = []
    depth = 0
    start = -1
    in_string = False
    escaped = False

    for index, char in enumerate(text):
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
        elif char == opener:
            if depth == 0:
                start = index
            depth += 1
        elif char == closer and depth:
            depth -= 1
            if depth == 0 and start >= 0:
                spans.append(text[start : index + 1])
                start = -1

    return spans


def _repair(candidate: str) -> str:
    """Fix the small syntax slips models commonly make."""
    # Trailing commas before a closing bracket/brace.
    candidate = re.sub(r",(\s*[}\]])", r"\1", candidate)
    # Literal newlines inside strings are illegal JSON; escape them.
    out: list[str] = []
    in_string = False
    escaped = False
    for char in candidate:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            elif char == "\n":
                out.append("\\n")
                continue
            elif char == "\t":
                out.append("\\t")
                continue
        elif char == '"':
            in_string = True
        out.append(char)
    return "".join(out)


def extract_json(text: str, want: str = "any"):
    """
    Pull the first parseable JSON value out of arbitrary model output.

    want: "array", "object" or "any".
    Returns the parsed value, or None if nothing could be salvaged.
    """
    if not text:
        return None

    body = _strip_fences(text)

    # Fast path: the whole thing is already valid JSON.
    try:
        parsed = json.loads(body)
        if want == "any" or (want == "array" and isinstance(parsed, list)):
            return parsed
        if want == "object" and isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    order = {
        "array": [("[", "]")],
        "object": [("{", "}")],
        "any": [("[", "]"), ("{", "}")],
    }[want]

    for opener, closer in order:
        for span in _scan_balanced(body, opener, closer):
            for candidate in (span, _repair(span)):
                try:
                    return json.loads(candidate)
                except json.JSONDecodeError:
                    continue

    return None


# Kept for backwards compatibility with the original module.
def extract_json_array(text: str):
    result = extract_json(text, want="array")
    return result if isinstance(result, list) else None


def ask_json(
    prompt: str,
    system: str = "Reply with valid JSON only. No prose, no code fences.",
    *,
    want: str = "any",
    temperature: float = 0.2,
    max_tokens: int = 4096,
    attempts: int = 3,
):
    """
    Ask the model for JSON and return it parsed.

    On a parse failure the prompt is re-sent with an explicit correction note.
    Raises AIError if no attempt produced valid JSON -- deliberately fail
    closed, so a caller can never mistake a parse failure for a good result.
    """
    last_raw = ""
    for attempt in range(attempts):
        suffix = ""
        if attempt:
            suffix = (
                "\n\nYour previous reply was not valid JSON. "
                "Reply with the raw JSON value ONLY -- no explanation, no markdown."
            )
        raw = ask_ai(
            prompt + suffix,
            system,
            temperature=temperature if attempt == 0 else 0.0,
            max_tokens=max_tokens,
        )
        last_raw = raw
        parsed = extract_json(raw, want=want)
        if parsed is not None:
            return parsed

    raise AIError(f"could not parse JSON after {attempts} attempts: {last_raw[:300]}")


def reset_stats() -> None:
    with _stats_lock:
        STATS.update({"calls": 0, "retries": 0, "failures": 0})


# ───────────────── shared file and text tools ────────────────────────
# These used to live in proposal_engine, and sibling modules imported
# them across module lines by their private names. They are engine
# infrastructure, so they live here under public names (T7.3).

def atomic_write(path: str, text: str) -> None:
    """
    Write via a temp file + os.replace so an interrupt can never leave a
    half-written JSON file behind. The original truncated the real file first.
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    handle, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


# Phrases that mean "I did not actually answer".
PLACEHOLDERS = [
    "not mentioned", "not specified", "no specific", "not provided",
    "none provided", "unknown", "n/a", "tbd", "to be determined",
    "to be decided", "not answered", "we need to understand",
    "please provide", "please share", "please specify", "let me know",
    "could you specify", "if you tell me", "depends on your",
    "you should decide", "not applicable",
    "مشخص نشده", "ذکر نشده", "نامشخص", "تعیین نشده", "اشاره نشده",
    "لطفا مشخص کنید", "لطفاً مشخص کنید", "بستگی دارد به", "اطلاعات کافی",
    "ارائه نشده", "بگویید تا",
]


def contains(text: str, needles: list[str]) -> str | None:
    low = text.lower()
    for needle in needles:
        if needle.lower() in low:
            return needle
    return None


def utf8_console() -> None:
    """
    Make stdout/stderr survive a Persian project name on a cp1252 console.

    The Windows console defaults to cp1252 and raises UnicodeEncodeError the
    moment non-Latin text is printed. Every runner calls this once at import,
    before anything prints.
    """
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, OSError):
            pass


# ═══════════════════════ Budget and stage telemetry (FA) ═══════════════
#
# Fast Mode's promise is a first version in under ~2000 seconds. That is
# only keepable if every stage spends against a hard, visible limit instead
# of "however long the model feels like". A Budget owns the whole run: each
# stage gets a StageMeter with a call cap and a time cap, and the run as a
# whole gets a watchdog. When a cap is hit the caller is told through
# BudgetExceeded -- raised BEFORE the spend, never after -- so the stage can
# take its rule-based fallback path. Quick mode never dies with a raw
# exception to the user; it degrades (spec §3.3).


class BudgetExceeded(RuntimeError):
    """A stage tried to spend past its call or time cap."""


# Per-stage caps for quick mode: (max_calls, max_seconds). Mirrors the
# budget table in docs/fast-mode-spec.md §2. Standard mode carries no caps.
# (STANDARD-CAPS-012 changed that for the proposal stages -- see below.)
QUICK_STAGE_LIMITS: dict[str, tuple[int, float]] = {
    "intake":        (1,   60),
    "proposal":      (1,  180),
    "blueprint":     (3,  420),
    "compile":       (0,   90),
    "assemble":      (0,   60),
    "build":         (8,  720),
    "runtime_agent": (4,  240),
    "edit":          (2,  120),
}
QUICK_TOTAL_SECONDS = 2000.0

# Standard proposal stage caps (STANDARD-CAPS-012). The live test on the
# owner's own providers caught the five-stage proposal running 15+ minutes
# with no end: telemetry-only budgets meant one hanging endpoint stalled
# `fill` for exactly as long as the provider felt like, and the HTTP
# timeout was the only clock in the room. Each proposal stage now gets a
# hard wall-clock cap and the run a total deadline, enforced through the
# same reserve/send contract quick mode uses. Call caps stay open for the
# multi-call stages (fill, repair) -- time was the resource that bled;
# `brief` keeps its one-logical-call cap (schema retry included).
# Stages outside the proposal (blueprint, build, ...) remain uncapped:
# their meters appear only when a caller asks for them.
STANDARD_STAGE_LIMITS: dict[str, tuple[int | None, float]] = {
    "brief":  (1,    180),
    "fill":   (None, 420),
    "audit":  (None, 180),
    "repair": (None, 420),
}
STANDARD_TOTAL_SECONDS = 1500.0


class StageMeter:
    """
    One stage's spend, counted against its Budget's caps.

    Thread-safe: every mutation goes through the owning Budget's lock, so
    parallel section workers can charge the same meter. `charge()` must be
    called BEFORE each AI call -- it refuses the spend when the cap is
    already used up, which is what keeps a quick run honest.
    """

    def __init__(self, budget: "Budget", stage: str,
                 max_calls: int | None, max_seconds: float | None):
        self.budget = budget
        self.stage = stage
        self.max_calls = max_calls
        self.max_seconds = max_seconds
        self.calls = 0
        self.retries = 0
        # Physical sends actually attempted, transport retries included
        # (Card 0 / CORE-PERSIST-006). `calls` keeps counting what the
        # caller reserved (the spec's logical numbers); `attempts` is what
        # the network really saw. A run can no longer under-report its cost
        # just because a reply needed a second ask or a 429 a resend.
        self.attempts = 0
        self.seconds = 0.0
        self.degraded = False
        self.degrade_reasons: list[str] = []
        self._started_at: float | None = None

    # ── spending ─────────────────────────────────────────────────────
    def charge(self, n: int = 1) -> None:
        """Reserve `n` calls. Raises BudgetExceeded past the cap.

        The run's total deadline is checked on the same lock (Card 0,
        CORE-PERSIST-005): after `total_seconds` is gone, a charge is a
        spend -- it is refused, not annotated.
        """
        with self.budget._lock:
            if self.budget._total_over_locked():
                self.budget._fire_total_locked()
                self._degrade_locked(
                    f"total cap {self.budget.total_seconds:.0f}s reached "
                    f"before {self.stage}")
                raise BudgetExceeded(
                    f"run total cap of {self.budget.total_seconds:.0f}s is "
                    f"spent; '{self.stage}' may not charge")
            if self.max_calls is not None and self.calls + n > self.max_calls:
                self._degrade_locked(
                    f"call cap {self.max_calls} reached in {self.stage}")
                raise BudgetExceeded(
                    f"stage '{self.stage}' exceeded its call cap "
                    f"({self.max_calls})")
            self.calls += n

    def count_retry(self, n: int = 1) -> None:
        """Record a retry that did happen (already inside the cap check)."""
        with self.budget._lock:
            self.retries += n

    def note_send(self, attempt: int = 0) -> None:
        """Gate and charge ONE physical HTTP attempt (Card 0).

        Called by ask_ai immediately before Session.post while a
        reservation is active on the thread. Refuses -- with
        BudgetExceeded, before any socket opens -- when the run's total
        deadline or this stage's time cap is already gone. Counts the
        physical attempt; the RETRY bookkeeping lives on the reservation
        (every extra send of one logical call is a retry, whether it came
        from a 429 backoff or a parse-repass), so the two never double-
        count. The `attempt` parameter is kept for signature stability.
        """
        with self.budget._lock:
            if self.budget._total_over_locked():
                self.budget._fire_total_locked()
                self._degrade_locked(
                    f"total cap {self.budget.total_seconds:.0f}s reached "
                    f"in {self.stage}")
                raise BudgetExceeded(
                    f"run total cap of {self.budget.total_seconds:.0f}s is "
                    f"spent; no further requests in '{self.stage}'")
            if self.max_seconds is not None:
                elapsed = self._elapsed_locked()
                if elapsed > self.max_seconds:
                    self._degrade_locked(
                        f"time cap {self.max_seconds:.0f}s reached in "
                        f"{self.stage}")
                    raise BudgetExceeded(
                        f"stage '{self.stage}' exceeded its time cap "
                        f"({self.max_seconds:.0f}s)")
            self.attempts += 1

    def beat(self) -> None:
        """Poll the time cap between steps. Raises BudgetExceeded when over."""
        with self.budget._lock:
            if self.budget._total_over_locked():
                self.budget._fire_total_locked()
                self._degrade_locked(
                    f"total cap {self.budget.total_seconds:.0f}s reached "
                    f"in {self.stage}")
                raise BudgetExceeded(
                    f"run total cap of {self.budget.total_seconds:.0f}s is "
                    f"spent in '{self.stage}'")
            if self.max_seconds is None:
                return
            elapsed = self._elapsed_locked()
            if elapsed > self.max_seconds:
                self._degrade_locked(
                    f"time cap {self.max_seconds:.0f}s reached in {self.stage}")
                raise BudgetExceeded(
                    f"stage '{self.stage}' exceeded its time cap "
                    f"({self.max_seconds:.0f}s)")

    # ── lifecycle ────────────────────────────────────────────────────
    def start(self) -> "StageMeter":
        with self.budget._lock:
            self._started_at = time.monotonic()
        return self

    def stop(self) -> None:
        """Freeze the accumulated seconds at the current elapsed time."""
        with self.budget._lock:
            if self._started_at is not None:
                self.seconds += self._elapsed_locked()
                self._started_at = None

    def degrade(self, reason: str) -> None:
        """Record a fallback without raising -- the honest-marking path."""
        with self.budget._lock:
            self._degrade_locked(reason)

    def _degrade_locked(self, reason: str) -> None:
        self.degraded = True
        if reason not in self.degrade_reasons:
            self.degrade_reasons.append(reason)

    def _elapsed_locked(self) -> float:
        if self._started_at is None:
            return self.seconds
        return self.seconds + (time.monotonic() - self._started_at)

    @property
    def elapsed_seconds(self) -> float:
        """Time this stage has been running, for cross-module read-back."""
        with self.budget._lock:
            return round(self._elapsed_locked(), 3)

    def seconds_left(self) -> float | None:
        """The tightest deadline that still applies to this stage's sends.

        The run's total cap and the stage's own time cap both bind; None
        means no time ceiling at all. ask_ai clamps its HTTP timeout to
        this, so a request can no longer outlive the budget it rides on.
        """
        with self.budget._lock:
            return self._seconds_left_locked()

    def _seconds_left_locked(self) -> float | None:
        lefts = []
        budget_left = self.budget._total_seconds_left_locked()
        if budget_left is not None:
            lefts.append(budget_left)
        if self.max_seconds is not None:
            lefts.append(max(0.0, self.max_seconds - self._elapsed_locked()))
        return min(lefts) if lefts else None

    def snapshot(self) -> dict:
        with self.budget._lock:
            return {
                "stage": self.stage,
                "calls": self.calls,
                "attempts": self.attempts,
                "retries": self.retries,
                "seconds": round(self._elapsed_locked(), 3),
                "max_calls": self.max_calls,
                "max_seconds": self.max_seconds,
                "degraded": self.degraded,
                "degrade_reasons": list(self.degrade_reasons),
            }


class CallReservation:
    """
    One logical call reserved atomically before anything is sent (Card 0).

    Returned by `Budget.reserve_call`. While it is installed on the thread
    via `set_call_reservation`, every physical attempt ask_ai makes is
    gated against the remaining budget and charged to the stage meter --
    transport retries included (CORE-PERSIST-006). A reservation whose
    call never started is given back with `cancel()`, so a cancelled run
    is not billed for work it did not buy.
    """

    def __init__(self, budget: "Budget", meter: "StageMeter",
                 granted: int = 1):
        self.budget = budget
        self.meter = meter
        self.granted = max(1, int(granted))
        self.cancelled = False
        self._sends = 0

    def note_send(self, attempt: int = 0) -> None:
        """Gate + charge one physical attempt; raises BudgetExceeded when over.

        Every send beyond this reservation's first is a retry -- a 429
        backoff inside ask_ai and a parse-repass inside ask_json both
        mean the stage physically asked twice for one logical call.
        """
        self.meter.note_send(attempt)
        if self._sends:
            with self.budget._lock:
                self.meter.retries += 1
        self._sends += 1

    def seconds_left(self) -> float | None:
        """The tightest deadline still binding (run total, then stage cap)."""
        return self.meter.seconds_left()

    def cancel(self) -> None:
        """Refund the reserved call(s) -- the send never happened."""
        with self.budget._lock:
            if self.cancelled:
                return
            self.cancelled = True
            self.meter.calls = max(0, self.meter.calls - self.granted)


class Budget:
    """
    The spending plan for one build run.

    `Budget.quick()` carries the hard caps from the Fast Mode spec plus a
    watchdog over the whole run; `Budget.standard()` carries none and behaves
    exactly like today's pipeline. Meters are created on demand, so a runner
    can simply say `budget.meter("build")` at the top of its stage.
    """

    def __init__(self, mode: str,
                 stage_limits: dict[str, tuple[int | None, float | None]],
                 total_seconds: float | None = None):
        self.mode = mode
        self.stage_limits = dict(stage_limits)
        self.total_seconds = total_seconds
        self.total_exceeded = False
        # RLock, not Lock: the reporting path nests (Budget.snapshot() holds
        # the lock and each StageMeter.snapshot() re-acquires it on the same
        # thread). A plain Lock deadlocks there.
        self._lock = threading.RLock()
        self._meters: dict[str, StageMeter] = {}
        self._t0 = time.monotonic()
        self._watchdog: threading.Timer | None = None
        self.on_total_exceeded = None  # optional callback(seconds_elapsed)

    # ── constructors ─────────────────────────────────────────────────
    @classmethod
    def quick(cls, total_seconds: float | None = None) -> "Budget":
        """The Fast Mode budget. Pass total_seconds to shrink it in tests."""
        return cls("quick", dict(QUICK_STAGE_LIMITS),
                   QUICK_TOTAL_SECONDS if total_seconds is None
                   else total_seconds)

    @classmethod
    def standard(cls) -> "Budget":
        """Hard caps for the standard proposal's stages + a run deadline.

        Telemetry-only was the old contract; the field showed a standard
        proposal can outlive the owner's patience when an endpoint hangs,
        so the proposal stages now spend against the same executive locks
        quick mode uses. Stages outside the proposal (blueprint, build,
        ...) stay uncapped: their meters are created on demand and find
        no limit here.
        """
        return cls("standard", dict(STANDARD_STAGE_LIMITS),
                   STANDARD_TOTAL_SECONDS)

    # ── meters ───────────────────────────────────────────────────────
    def meter(self, stage: str) -> StageMeter:
        """The stage's meter, created on first ask."""
        with self._lock:
            if stage not in self._meters:
                cap_calls, cap_seconds = self.stage_limits.get(stage,
                                                               (None, None))
                self._meters[stage] = StageMeter(self, stage,
                                                 cap_calls, cap_seconds)
            return self._meters[stage]

    # ── the reserve/charge/cancel contract (Card 0) ──────────────────
    def reserve_call(self, stage: str, n: int = 1) -> CallReservation:
        """
        Atomically reserve `n` logical calls for `stage`, BEFORE sending.

        The check and the increment share the budget lock, so two threads
        cannot both squeeze past the last call; the run's total deadline
        and the stage's caps are both enforced here. Refusal raises
        BudgetExceeded before the caller has spent anything, which is what
        makes the Fast Mode caps executive locks instead of telemetry
        (CORE-PERSIST-005). The reservation is wired into ask_ai with
        `set_call_reservation`, and given back with `cancel()` when the
        call never started.
        """
        meter = self.meter(stage)
        with self._lock:
            if self._total_over_locked():
                self._fire_total_locked()
                meter._degrade_locked(
                    f"total cap {self.total_seconds:.0f}s reached "
                    f"before {stage}")
                raise BudgetExceeded(
                    f"run total cap of {self.total_seconds:.0f}s is spent; "
                    f"'{stage}' may not reserve a call")
            if meter.max_seconds is not None:
                if meter._elapsed_locked() > meter.max_seconds:
                    meter._degrade_locked(
                        f"time cap {meter.max_seconds:.0f}s reached in "
                        f"{stage}")
                    raise BudgetExceeded(
                        f"stage '{stage}' exceeded its time cap "
                        f"({meter.max_seconds:.0f}s)")
            if (meter.max_calls is not None
                    and meter.calls + n > meter.max_calls):
                meter._degrade_locked(
                    f"call cap {meter.max_calls} reached in {stage}")
                raise BudgetExceeded(
                    f"stage '{stage}' exceeded its call cap "
                    f"({meter.max_calls})")
            meter.calls += n
            return CallReservation(self, meter, granted=n)

    def _total_over_locked(self) -> bool:
        if self.total_seconds is None or self.total_exceeded:
            return self.total_exceeded
        return self.elapsed() > self.total_seconds

    def _fire_total_locked(self) -> None:
        """Mark the total cap spent. Same thread already holds the lock."""
        if not self.total_exceeded:
            self.total_exceeded = True
            for m in self._meters.values():
                m._degrade_locked(
                    f"run total cap {self.total_seconds:.0f}s reached")

    def _total_seconds_left_locked(self) -> float | None:
        if self.total_seconds is None:
            return None
        return max(0.0, self.total_seconds - (time.monotonic() - self._t0))

    # ── the run-wide watchdog ────────────────────────────────────────
    def elapsed(self) -> float:
        with self._lock:
            return time.monotonic() - self._t0

    def seconds_left(self) -> float | None:
        if self.total_seconds is None:
            return None
        return max(0.0, self.total_seconds - self.elapsed())

    def total_over(self) -> bool:
        """Poll between steps. Fires the degrade path the first time it flips."""
        if self.total_seconds is None or self.total_exceeded:
            return self.total_exceeded
        if self.elapsed() > self.total_seconds:
            self._fire_total()
        return self.total_exceeded

    def watchdog_start(self, callback=None) -> None:
        """
        Arm a daemon timer for the total cap. When it fires, every open
        meter is marked degraded and `callback(elapsed)` runs -- the UI's
        cue to announce the degrade, never a raw exception to the user.
        """
        if self.total_seconds is None:
            return
        self.on_total_exceeded = callback or self.on_total_exceeded
        if self._watchdog is not None:
            self._watchdog.cancel()
        self._watchdog = threading.Timer(self.total_seconds, self._fire_total)
        self._watchdog.daemon = True
        self._watchdog.start()

    def watchdog_stop(self) -> None:
        if self._watchdog is not None:
            self._watchdog.cancel()
            self._watchdog = None

    def _fire_total(self) -> None:
        with self._lock:
            if self.total_exceeded:
                return
            self._fire_total_locked()  # flags + degrades every open meter
            elapsed = time.monotonic() - self._t0
        callback = self.on_total_exceeded
        if callback is not None:
            try:
                callback(elapsed)
            except Exception:
                pass  # the watchdog must never be the crash

    def degrade_all(self, reason: str) -> None:
        with self._lock:
            for m in self._meters.values():
                m._degrade_locked(reason)

    # ── reporting ────────────────────────────────────────────────────
    def snapshot(self) -> dict:
        with self._lock:
            return {
                "mode": self.mode,
                "elapsed_seconds": round(time.monotonic() - self._t0, 3),
                "total_seconds": self.total_seconds,
                "total_exceeded": self.total_exceeded,
                "stages": {name: m.snapshot()
                           for name, m in self._meters.items()},
            }

    def save(self, path: str | None = None) -> str:
        """
        Write the run's telemetry JSON into the project workspace
        (default `budget_telemetry.json`). Returns the path written.
        """
        if path is None:
            from . import paths  # local import: lib stays dependency-light
            path = paths.artifact("budget_telemetry.json")
        atomic_write(path, json.dumps(self.snapshot(), indent=2,
                                      ensure_ascii=False))
        return path
