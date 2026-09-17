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
    reads `config.data["api"]` and nothing else, so the engine never learns
    about passwords, session secrets or any other part of that file.
    """
    api = (getattr(config, "data", None) or {}).get("api") or {}
    configure(url=api.get("url") or "",
              key=api.get("key") or "",
              model=api.get("model") or "")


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
STATS = {"calls": 0, "retries": 0, "failures": 0}
_stats_lock = threading.Lock()

_thread_local = threading.local()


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
    """
    url, key, model = credentials()
    if not key:
        raise AIError(
            "No API key. Set it in the admin settings page, or set "
            "LAZARUS_API_KEY in the environment."
        )

    retries = MAX_RETRIES if retries is None else retries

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

    for attempt in range(retries + 1):
        if attempt:
            _bump("retries")
            # Exponential backoff with jitter so parallel workers do not
            # all wake up at the same moment.
            time.sleep(min(2 ** attempt, 20) + random.uniform(0, 0.75))

        payload["max_tokens"] = token_budget

        try:
            _bump("calls")
            response = _session().post(
                url, headers=headers, json=payload, timeout=TIMEOUT
            )
        except requests.exceptions.Timeout:
            last_error = "request timed out"
            continue
        except requests.exceptions.RequestException as exc:
            last_error = f"network error: {exc}"
            continue

        if response.status_code in (429, 500, 502, 503, 504):
            last_error = f"HTTP {response.status_code}: {response.text[:200]}"
            if response.status_code == 429:
                # A rate limit is a clock, not a fault: retrying in two
                # seconds is pointless, and the provider usually says how
                # long to wait. Honour that, and give a plain 429 a longer
                # backoff than a 5xx so a short limit window is ridden out
                # instead of burning every attempt inside it.
                retry_after = response.headers.get("Retry-After")
                if retry_after and retry_after.isdigit():
                    wait = min(int(retry_after), 60)
                else:
                    wait = min(2 ** attempt * 5 + 2, 60)
                time.sleep(wait)
                continue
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
        # some "reasoning" -- so both are tried before giving up.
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
