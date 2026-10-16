"""Web Application - Flask UI"""
import hmac
import ipaddress
import json
import os
import secrets
import socket
import threading
import time
from collections import OrderedDict
from pathlib import Path, PurePath
from urllib.parse import urlparse

import requests
from flask import (Flask, jsonify, redirect, render_template, request, session,
                   url_for)

from .. import __version__
from ..core.config import Config
from ..core.memory import Memory
from ..modules import jobs, session as chat_session

# Extensions the static catch-all is allowed to serve out of the output dir.
ALLOWED_EXT = {".css", ".js", ".html", ".png", ".jpg", ".jpeg", ".svg",
               ".ico", ".gif", ".webp", ".woff", ".woff2", ".json", ".txt"}

CONTENT_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
}

TEXT_EXT = {".css", ".js", ".html", ".json", ".txt", ".svg"}

# How many finished-job ids the dedupe set remembers. One entry per job, a
# few jobs per build, and a process that stays up for weeks -- without a bound
# this set would grow forever for no purpose: the only question it answers is
# "have I seen this id before?" and ids are never reused.
RECORDED_MAX = 1000

# Generated output lives on its own origin. `start_output_app` runs a second,
# minimal Flask app for it in this port range -- above the generated
# projects' own 5100-5199, below anything else Lazarus claims.
OUTPUT_PORT_RANGE = (5200, 5299)

# The CSP generated HTML is served with. The site's own scripts and styles
# may run, but it gets no network (no fetch, no websockets, no beacons), no
# form submission, no plugins and no framing: model-written content must be
# able to render without being able to reach the admin plane or anyone else.
# "No framing" relaxes exactly one way (FD): `create_output_app` accepts the
# ADMIN plane's origins as frame-ancestors so the chat page can embed the
# live preview. Nothing else may frame it -- and the directive stays 'none'
# when no ancestor list is passed, which is how every non-FD caller gets it.
OUTPUT_CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; "
              "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
              "connect-src 'none'; form-action 'none'; object-src 'none'; "
              "base-uri 'none'; frame-ancestors 'none'")


def output_csp(frame_ancestors=None):
    """The output CSP, with framing opened only for the origins named.

    The preview iframe in the chat page is an admin-origin document framing
    an output-origin document. CSP frame-ancestors is checked against the
    EMBEDDING page's origin, so listing the admin plane here -- and nothing
    else -- is precisely the grant the feature needs: a hostile third-party
    page framing generated content is still refused, and generated content
    framing the admin plane keeps being refused by the admin's own
    X-Frame-Options: DENY.
    """
    if not frame_ancestors:
        return OUTPUT_CSP
    origins = " ".join(o for o in frame_ancestors if isinstance(o, str) and o)
    if not origins:
        return OUTPUT_CSP
    return OUTPUT_CSP.replace("frame-ancestors 'none'",
                              "frame-ancestors " + origins)


class _RecentSet:
    """A set that forgets its oldest entries beyond a bound.

    Job ids are collected once each so a finished reply is recorded exactly
    once no matter how many polls arrive. Nothing about an id is needed after
    that, so the set is a short memory, not a ledger: the oldest entries fall
    off first (LRU), and memory stays bounded no matter how long the process
    lives.
    """

    def __init__(self, maxlen=RECORDED_MAX):
        self.maxlen = maxlen
        self._items: "OrderedDict[str, None]" = OrderedDict()
        self._lock = threading.Lock()

    def add(self, key) -> bool:
        """True when `key` was new, False when it was already remembered."""
        with self._lock:
            if key in self._items:
                self._items.move_to_end(key)
                return False
            self._items[key] = None
            while len(self._items) > self.maxlen:
                self._items.popitem(last=False)
            return True

    def __len__(self):
        with self._lock:
            return len(self._items)

# Simple brute-force guard for the login form, persisted to disk so a
# Lazarus restart does not reset a throttle.
LOGIN_MAX_ATTEMPTS = 8
LOGIN_WINDOW = 300  # seconds

# WEBCLI-03: the identity-independent backstop. XFF spoofing used to mint
# fresh throttle identities for free; the trusted-proxy allowlist closes
# that, and this ceiling closes the version of the attack where the
# attacker farms REAL peers. 32 failures in the window is four full
# per-identity caps -- no legitimate single-admin login flow approaches it.
GLOBAL_LOGIN_MAX = 32

# /api/chat is the one route that spends money, so it gets its own limiter:
# a token bucket of 10 requests per minute per client. Generous for a human
# at a keyboard, a ceiling for a script.
CHAT_RATE = 10 / 60.0     # tokens per second
CHAT_BURST = 10           # capacity

# WEBCLI-08: the guard's own shape is bounded. 512 identities is far beyond
# any real single-admin audience; the debounce keeps a failure storm from
# meaning a whole-file rewrite per attempt (state stays consistent in
# memory, and any later guard request after the window flushes to disk).
GUARD_MAX_IDENTITIES = 512
GUARD_FLUSH_SECONDS = 5.0


class LoginGuard:
    """Per-IP failed-login tracker.

    Persisted to disk so a restart cannot be used to clear a throttle, and
    proxy-aware: when the operator has set `trust_proxy` in the config, the
    client identity comes from X-Forwarded-For instead of the socket address
    (which would be the proxy's for every user).

    One lock guards the attempt table: Flask answers requests on threads
    (threaded=True), and two simultaneous logins used to read-modify-write
    the same dict -- a lost failure here is a lost attempt the attacker gets
    for free (T5.2).
    """

    def __init__(self, max_attempts=LOGIN_MAX_ATTEMPTS, window=LOGIN_WINDOW,
                 path=None, maxlen=GUARD_MAX_IDENTITIES,
                 flush_seconds=GUARD_FLUSH_SECONDS):
        self.max_attempts = max_attempts
        self.window = window
        # WEBCLI-08: the identity table is a bounded resource -- cap +
        # expiry-aware eviction, and debounced persistence instead of a
        # synchronous whole-file rewrite per failure.
        self.maxlen = maxlen
        self._flush_seconds = flush_seconds
        self._last_flush = 0.0
        self._dirty = False
        self.path = path or (Path.home() / ".lazarus" / "guard.json")
        self._lock = threading.Lock()
        self._attempts = self._load()

    def _load(self):
        try:
            data = json.loads(self.path.read_text("utf-8"))
            if not isinstance(data, dict):
                return {}
            now = time.time()
            return {k: [t for t in v if now - t < self.window]
                    for k, v in data.items() if isinstance(v, list)}
        except (OSError, ValueError):
            return {}

    def _save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(self._attempts), "utf-8")
            tmp.replace(self.path)
        except OSError:
            pass  # a guard that cannot write still guards in memory

    def _prune(self):
        now = time.time()
        for ip in [k for k, v in self._attempts.items()]:
            recent = [t for t in self._attempts[ip] if now - t < self.window]
            if recent:
                self._attempts[ip] = recent
            else:
                del self._attempts[ip]

    def _evict_overflow(self):
        """WEBCLI-08: keep the table at the identity cap.

        Expired identities are already gone (the prune); when live
        identities still exceed the cap, the least-recently-active one is
        evicted -- an attacker farming identities cannot grow the table,
        and a quiet identity costs the attacker nothing anyway.
        """
        while len(self._attempts) > self.maxlen:
            oldest = min(self._attempts,
                         key=lambda k: self._attempts[k][-1])
            del self._attempts[oldest]

    def _flush(self, force=False):
        """Persist when dirty and the debounce window has passed.

        WEBCLI-08: one failure must not mean one whole-file rewrite. The
        in-memory table stays the authority; the flush is the checkpoint
        that keeps the restart property (a throttle cannot be cleared by
        restarting) within one window of accuracy.
        """
        if not self._dirty:
            return
        now = time.time()
        if force or now - self._last_flush >= self._flush_seconds:
            self._save()
            self._last_flush = now
            self._dirty = False

    def is_limited(self, ip):
        with self._lock:
            recent = [t for t in self._attempts.get(ip, [])
                      if time.time() - t < self.window]
            self._attempts[ip] = recent
            self._flush()  # lazy checkpoint: any later request flushes
            return len(recent) >= self.max_attempts

    def record(self, ip):
        with self._lock:
            self._attempts.setdefault(ip, []).append(time.time())
            self._prune()
            self._evict_overflow()
            self._dirty = True
            self._flush()

    def reset(self, ip):
        with self._lock:
            self._attempts.pop(ip, None)
            # Success is rare and meaningful: checkpoint immediately.
            self._save()
            self._last_flush = time.time()
            self._dirty = False


class TokenBucket:
    """Minimal in-memory token bucket, keyed by client identity.

    Buckets are bounded with the same pattern as `_RecentSet`: an identity no
    request has touched lately falls off the oldest end, so a process that
    lives for weeks cannot grow `_buckets` without limit -- 3000 probed IPs
    used to mean 3000 live entries that were never reclaimed (zone-4 C2).
    """

    def __init__(self, rate, capacity, maxlen=RECORDED_MAX):
        self.rate = rate
        self.capacity = capacity
        self.maxlen = maxlen
        self._buckets: "OrderedDict[str, tuple[float, float]]" = OrderedDict()
        self._lock = threading.Lock()

    def allow(self, key):
        now = time.time()
        with self._lock:
            if key in self._buckets:
                tokens, last = self._buckets[key]
                self._buckets.move_to_end(key)  # recency: evict the idle, not the active
            else:
                tokens, last = self.capacity, now
            tokens = min(self.capacity, tokens + (now - last) * self.rate)
            if tokens >= 1:
                self._buckets[key] = (tokens - 1, now)
                allowed = True
            else:
                self._buckets[key] = (tokens, now)
                allowed = False
            while len(self._buckets) > self.maxlen:
                self._buckets.popitem(last=False)
            return allowed


def _safe_output_path(output_dir, filename):
    """Resolve filename inside output_dir, refusing traversal and bad extensions."""
    ext = PurePath(filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        return None
    try:
        base = output_dir.resolve()
        target = (base / filename).resolve()
    except (OSError, RuntimeError):
        return None
    if base != target and base not in target.parents:
        return None
    if not target.is_file():
        return None
    return target


def _progress(snap):
    """
    One line describing a running job, for the chat bubble.

    Names and counts only, and no language of its own: `label` is the stage
    ("proposal", "build") and `now` is whatever step the worker last announced.
    """
    parts = [snap.get("label") or snap.get("kind") or "working"]
    if snap.get("total"):
        parts.append(f"{snap.get('done', 0)}/{snap['total']}")
    if snap.get("now"):
        parts.append(snap["now"])
    return " · ".join(parts)


# How much edit history the FM payload ships. Chips render at the top of the
# chat; forty entries would be a wall, twelve is a usable strip.
FM_EDITS_MAX = 12


def _fm_payload(config, sess, output_url=""):
    """
    The Fast Mode block the chat page reads: mode, budgets, site, history.

    Every number here comes from `config.fast_mode` (the single source,
    config.py) -- the template hardcodes none of them. The session-supplied
    fields (site_url, smoke, edits, degraded) are read best-effort: they
    exist once FC's chat edit loop records them, and read as empty before
    that, so the UI ships now and fills in as the pipeline grows. The same
    reasoning covers the event feed A's telemetry and C's edit events will
    publish through -- the page consumes them when they appear, and until
    then the poll loop's own finish signal does the refreshing.
    """
    fm = config.data.get("fast_mode")
    if not isinstance(fm, dict):
        fm = {}
    data = sess.data if sess is not None else {}
    if not isinstance(data, dict):
        data = {}
    state = (sess.state if sess is not None else "") or ""

    def _str(value):
        return value if isinstance(value, str) else ""

    site_url = _str(data.get("site_url"))
    edits = data.get("edits")
    if not isinstance(edits, list):
        edits = []
    edits = [e for e in edits if isinstance(e, (str, dict))][-FM_EDITS_MAX:]
    return {
        "mode": config.data.get("build_depth") or "quick",
        "default_mode": _str(fm.get("default_depth")) or "quick",
        "budgets": fm.get("stage_budgets") if isinstance(fm.get("stage_budgets"), dict) else {},
        "total_seconds": fm.get("total_seconds") if isinstance(fm.get("total_seconds"), int) else None,
        "max_calls": fm.get("max_calls") if isinstance(fm.get("max_calls"), int) else None,
        "site": {
            "live": state == "live",
            "url": site_url,
            "output_url": _str(output_url),
        },
        # One honest line each, recorded by the pipeline when it has one.
        # Absent (until FA/FC land) simply means "nothing claimed".
        "smoke": _str(data.get("smoke")),
        "degraded": _str(data.get("degraded")),
        "edits": edits,
    }


def _saved_model(config, index):
    """
    The saved model entry an index refers to, or None.

    Model keys live only server-side (public_data and /api/models-list both
    redact them), so a page action on a saved model -- test it, activate it --
    must resolve the entry here and read the key here. An out-of-range index
    from a stale tab is a client problem, not a server fault.
    """
    models = config.data.get("models", [])
    if not isinstance(index, int) or not 0 <= index < len(models):
        return None
    entry = models[index]
    return entry if isinstance(entry, dict) else None


def _friendly_error(exc) -> str:
    """
    A bounded translation of a failure, for chat bubbles and JSON errors.

    Known classes get one short, honest sentence. Anything else gets a
    generic line -- raw failure text never reaches the page, because
    exceptions have carried absolute paths, provider URLs and secrets
    libraries quote before (WEBCLI-04: that now holds for the stored job
    strings too, not just for exception objects). Tracebacks go to the
    server log and, inside a job, to the in-memory job log -- and only
    there; the poll adds the job id as the correlation handle into that
    log instead of any of the text.
    """
    if exc is None or isinstance(exc, str) and not exc:
        # No failure at all: let the caller's `or` fallback speak
        # (a stopped job produced no result -- that is not an error).
        return ""
    if isinstance(exc, BaseException):
        from ..engine.lib import AIError
        if isinstance(exc, AIError):
            text = str(exc)
            if "429" in text or "rate limit" in text.lower() \
                    or "rate_limit" in text.lower():
                return ("محدودیت نرخ سرویس هوش مصنوعی (HTTP 429): سهمیه یا "
                        "تعداد درخواست‌ها پر شده. چند دقیقه صبر کنید و "
                        "دوباره تلاش کنید.")
            return ("سرویس هوش مصنوعی در دسترس نیست یا پاسخ قابل‌استفاده "
                    "نداد؛ تنظیمات API و اتصال را بررسی کنید.")
        # Two known classes outside the AIError family (neither subclasses
        # it). "Unexpected" would be a lie for a failure the pipeline
        # documents; each gets one honest sentence instead.
        from ..modules.executor import ExecutionError
        from ..engine.compiler_engine import CompileError
        if isinstance(exc, ExecutionError):
            return ("اجرای کد تولیدشده شکست خورد؛ جزئیات در لاگ ساخت "
                    "ثبت شد.")
        if isinstance(exc, CompileError):
            return ("برنامهٔ تولیدشده معتبر نبود؛ ساخت متوقف شد و جزئیات "
                    "در لاگ سرور ثبت شد.")
        if isinstance(exc, requests.exceptions.RequestException):
            return "اتصال به ارائه‌دهنده برقرار نشد؛ آدرس و شبکه را بررسی کنید."
        if isinstance(exc, OSError):
            return "خطای دیسک یا شبکه رخ داد؛ دوباره تلاش کنید."
        return "خطای غیرمنتظره‌ای رخ داد؛ جزئیات در لاگ سرور ثبت شد."
    # A finished job carries a plain string -- jobs.py stores raw str(exc)
    # there so the classification below (the rate-limit clock) keeps working
    # and the text matches what the protected server log holds. That string
    # is exactly what must NOT reach the page: exceptions have carried
    # absolute paths, provider URLs and secrets libraries quote before.
    # WEBCLI-04: only the curated rate-limit sentence survives verbatim
    # (it names no machine detail); everything else becomes the catalog
    # line, and the correlation id the poll adds points at the log entry
    # that carries the full frames.
    text = " ".join(str(exc).split())
    lowered = text.lower()
    if "http 429" in lowered or "rate limit" in lowered \
            or "rate_limit" in lowered:
        return ("محدودیت نرخ سرویس هوش مصنوعی (HTTP 429): سهمیه یا تعداد "
                "درخواست‌ها پر شده. چند دقیقه صبر کنید و دوباره «ادامه» "
                "بگویید.")
    return "خطای غیرمنتظره‌ای رخ داد؛ جزئیات در لاگ سرور ثبت شد."


def _job_failure_message(job) -> str:
    """
    The safe catalog sentence for a failed job, with the correlation handle.

    WEBCLI-04: `job.error` is raw `str(exc)` and stays in memory -- it classifies
    the failure (the 429 clock) and it matches what the protected server log
    holds, but it never reaches the browser or the history. What leaves is the
    catalog translation plus the job id: the screen shows the handle, the log
    entry keyed by the same id carries the full traceback.
    """
    safe = _friendly_error(job.error) or "the job produced no result"
    if job.error:
        return f"{safe} (شناسهٔ کار: {job.id})"
    return safe


def _origin(parsed):
    """(scheme, host, effective port): equality means the same server would
    answer -- all the config-origin shortcut in /api/test-model needs."""
    port = parsed.port
    if port is None:
        port = 443 if parsed.scheme == "https" else 80
    return (parsed.scheme, (parsed.hostname or "").lower(), port)


def _host_resolves_public(host):
    """WEBCLI-01's SSRF half: True only when every address `host` resolves
    to is globally routable. Loopback/private/link-local/reserved answers,
    and resolution failure itself, are fail-closed refusals."""
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return False
    if not infos:
        return False
    for info in infos:
        try:
            ip = ipaddress.ip_address(info[4][0])
        except ValueError:
            return False
        if not ip.is_global:
            return False
    return True


def _key_destination_error(config, api_url, *, server_side=False,
                           pasted_key=True):
    """
    Why an API key must not travel to `api_url`, or None when it may.

    /api/test-model and /api/fetch-models are the two routes that put a key
    into an outbound request's Authorization header. WEBCLI-01 splits the
    rule into two independent gates:

    1. Pairing. A key the server vouches for -- the active one or a saved
       model's -- only travels to a destination config itself chose (the
       saved model's stored url, or the active entry's own origin). A
       client-chosen URL gets pasted keys only; that fallback-to-active-key
       onto a page-supplied URL was the proven exfil path.
    2. Destination safety for client-chosen URLs: https everywhere, plain
       http only for loopback hosts -- a local Ollama or LM Studio is a
       legitimate provider -- or hosts the operator named in
       `api_url_allowlist`; a non-allowlisted https host must resolve to
       publicly routable addresses, so the page gains no SSRF primitive
       against internal https services. An empty allowlist now means "no
       shortcuts", not "any https host".
    """
    parsed = urlparse(api_url)
    if parsed.scheme not in ("http", "https"):
        return "فقط URL با http/https پذیرفته می‌شود"
    if "@" in (parsed.netloc or ""):
        # userinfo has no business in a provider URL and quietly rebinds
        # whose host the reader thinks they are looking at.
        return "URL نامعتبر است"
    host = (parsed.hostname or "").lower()
    if not host:
        return "URL نامعتبر است"
    allowlist = [h.lower() for h in (config.data.get("api_url_allowlist") or [])
                 if isinstance(h, str)]
    if server_side:
        # Config vouches for the host; only the transport policy applies.
        if parsed.scheme == "https":
            return None
        if host in ("localhost", "127.0.0.1", "::1") or host in allowlist:
            return None
        return ("کلید API به این URL می‌رود؛ ارسال کلید فقط به https، "
                "میزبان محلی یا دامنهٔ مجاز در api_url_allowlist مجاز است")
    if not pasted_key:
        return ("کلید ذخیره‌شده فقط به نشانی ثبت‌شدهٔ خودش می‌رود؛ برای "
                "آزمودن یک URL تازه، کلید همان سرویس را در فرم وارد کنید")
    if parsed.scheme == "https":
        if host in allowlist:
            return None
        if _host_resolves_public(host):
            return None
        return (f"کلید API به این URL می‌رود؛ «{host}» در فهرست مجاز "
                "(api_url_allowlist) نیست یا به نشانی خصوصی/داخلی resolve "
                "می‌شود")
    if host in ("localhost", "127.0.0.1", "::1") or host in allowlist:
        return None
    return ("کلید API به این URL می‌رود؛ ارسال کلید فقط به https، "
            "میزبان محلی یا دامنهٔ مجاز در api_url_allowlist مجاز است")


def _read_output_file(path):
    """Read a served file without ever following a final symlink.

    WEBCLI-06 depth: `_safe_output_path` resolves first, so what reaches
    the reader is a real file -- but a swap to a symlink landing inside
    the resolve-to-read window would otherwise be followed. On platforms
    with O_NOFOLLOW the final component is refused at open time; the
    caller answers the refusal (and any other IO error) with a 404 rather
    than a chase. Platforms without the flag keep the plain read.
    """
    if hasattr(os, "O_NOFOLLOW"):
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            with os.fdopen(fd, "rb") as f:
                return f.read()
        except BaseException:
            # fdopen consumed fd only on success; a read error must not
            # leak the descriptor.
            os.close(fd)
            raise
    return path.read_bytes()


def _serve(path, csp=OUTPUT_CSP):
    ext = path.suffix.lower()
    ct = CONTENT_TYPES.get(ext, "application/octet-stream")
    headers = {"Content-Type": ct}
    # Generated content is model-written: hard CSP + nosniff on every page.
    if ext == ".html":
        headers["Content-Security-Policy"] = csp
        headers["X-Content-Type-Options"] = "nosniff"
    # Serve SVG as download to prevent inline script execution
    if ext == ".svg":
        headers["Content-Disposition"] = 'attachment; filename="' + path.name + '"'
    try:
        data = _read_output_file(path)
    except OSError:
        # Refused race (a symlink appeared in the window) or a file that
        # vanished mid-serve: for a static origin both read as not found.
        return "Not found", 404
    if ext in TEXT_EXT:
        return data.decode("utf-8"), 200, headers
    return data, 200, headers


def create_output_app(output_dir, frame_ancestors=None):
    """
    The generated site's own origin: static output, nothing else.

    Generated content is model-written while the admin plane holds the API
    keys and the session cookie; serving both from one origin let a generated
    page run same-origin JavaScript against the admin API and pull the CSRF
    token out of an admin page (zone-4 C1-2). This app has no session, no
    API and no secrets -- only files from `output_dir` -- and its CSP cuts
    fetch and form submission outright, so a hostile page can render but
    cannot call home, and the admin cookie it inevitably shares by host
    buys it nothing: there is nothing here to authenticate to.

    `frame_ancestors` names the origins allowed to embed this content in an
    iframe -- the Fast Mode preview panel is the one legitimate embedder
    (the admin plane itself). Everything about the CSP except that single
    directive stays as tight as before.
    """
    output_dir = Path(output_dir)
    app = Flask(__name__)
    csp = output_csp(frame_ancestors)

    @app.after_request
    def hard_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.route("/")
    def index():
        # WEBCLI-06: the root goes through the same containment as every
        # named route. `is_file()` followed symlinks, so a symlinked
        # index.html turned `GET /` into a reader for anything the process
        # can open -- the output origin's one job is to serve confined files.
        path = _safe_output_path(output_dir, "index.html")
        if path is not None:
            return _serve(path, csp)
        return "Nothing has been built yet.", 200

    @app.route("/preview/<path:filename>")
    def preview(filename):
        path = _safe_output_path(output_dir, filename)
        if path is None:
            return "Not found", 404
        return _serve(path, csp)

    @app.route("/<path:filename>")
    def serve_file(filename):
        path = _safe_output_path(output_dir, filename)
        if path is None:
            return "Not found", 404
        return _serve(path, csp)

    return app


def _canonical_origin(value):
    """WEBCLI-07: validate a deployment-provided public origin.

    Accepts http/https scheme + hostname (port optional); anything else --
    junk, wrong scheme, empty -- degrades to "", which means the automatic
    localhost/LAN behavior. A CSP ancestor built from an unvalidated string
    would be worse than no ancestor at all.
    """
    if not value or not isinstance(value, str):
        return ""
    parsed = urlparse(value.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return ""
    origin = f"{parsed.scheme}://{parsed.hostname}"
    if parsed.port:
        origin += f":{parsed.port}"
    return origin


def admin_frame_origins(host, port, public_origin=""):
    """The origins the admin plane answers on, for the output CSP.

    Loopback gets both spellings because a browser treats localhost and
    127.0.0.1 as different origins. A concrete host argument (a LAN IP, a
    container name) is added as-is; 0.0.0.0 means "every interface", which
    is not an origin a browser can name.

    WEBCLI-07: a deployment behind a reverse proxy names itself in the
    `public_admin_origin` config key -- that exact origin (https included)
    is the one ancestor, because the browser sees the proxy, not the bind
    address. Junk values never reach this function: start_output_app
    passes the validated form only.
    """
    if public_origin:
        return [public_origin]
    if not port:
        return None
    hosts = ["localhost", "127.0.0.1"]
    if host and host not in ("0.0.0.0", "", "localhost", "127.0.0.1"):
        hosts.append(host)
    return [f"http://{h}:{int(port)}" for h in hosts]


def start_output_app(config, *, host="127.0.0.1", admin_port=0) -> str:
    """
    Run the output app on its own port, in a daemon thread.

    Returns the site's URL, or "" when no port was free -- in which case the
    generated site is simply unreachable, not silently merged back into the
    admin origin. Called from `__main__` at boot; the URL it returns is what
    the admin app's templates link to. `admin_port` is the port the admin
    plane itself listens on: it becomes the one frame-ancestor the output
    CSP allows, so the chat page's preview iframe can embed the output
    origin. Zero (or unset) keeps the historical un-embeddable policy.
    """
    from ..modules import runtime  # local: pulls the toolchain stack lazily
    # WEBCLI-07: a deployment names its own origins in the config; both
    # keys validate (scheme + host) and degrade to the automatic behavior
    # when absent or junk.
    public_output = _canonical_origin(config.data.get("public_output_origin"))
    public_admin = _canonical_origin(config.data.get("public_admin_origin"))
    try:
        port = runtime.free_port(*OUTPUT_PORT_RANGE)
    except RuntimeError:
        return ""
    output_app = create_output_app(
        config.output_dir,
        frame_ancestors=admin_frame_origins(host, admin_port, public_admin))
    threading.Thread(
        target=lambda: output_app.run(host=host, port=port, debug=False,
                                      use_reloader=False),
        daemon=True, name="lazarus-output").start()
    return public_output or f"http://localhost:{port}/"


def create_app():
    app = Flask(__name__)
    boot_config = Config()
    # Secret key lives in the user's own config, never hardcoded in the package.
    app.secret_key = boot_config.data["secret_key"]
    # Explicit cookie hardening: the session cookie is HTTP-only (no script
    # ever needs it) and SameSite=Lax keeps it off cross-site requests, which
    # is the browser-level half of the CSRF defence.
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    # WEBCLI-02: on https -- direct, or X-Forwarded-Proto through a trusted
    # proxy -- the session cookie must carry Secure and responses must carry
    # HSTS, or a network observer reads/steals the session on the wire. On
    # plain http (loopback dev) nothing changes: a Secure cookie would be
    # dropped by the browser and HSTS on http is meaningless.
    # Flask runs after_request handlers BEFORE save_session, so the session
    # cookie does not exist yet there (the regression test caught exactly
    # that); the Secure stamp therefore lives in the session interface
    # itself, mutating only that one response object -- no shared state.
    def _request_is_https():
        if request.is_secure:
            return True
        # Fresh config per request, same contract as client_ip(): flipping
        # trust_proxy applies without a restart.
        if cfg().data.get("trust_proxy"):
            return (request.headers.get("X-Forwarded-Proto", "")
                    .split(",")[0].strip().lower() == "https")
        return False

    @app.after_request
    def secure_transport(response):
        if _request_is_https():
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains")
        return response

    _base_interface = app.session_interface

    class _TransportAwareSession(_base_interface.__class__):
        def save_session(self, app_, session_, response):
            super().save_session(app_, session_, response)
            if _request_is_https():
                cookies = response.headers.getlist("Set-Cookie")
                if cookies:
                    del response.headers["Set-Cookie"]
                    for cookie in cookies:
                        if "secure" not in cookie.lower():
                            cookie += "; Secure"
                        response.headers.add("Set-Cookie", cookie)

    app.session_interface = _TransportAwareSession()

    guard = LoginGuard()
    app.extensions["lazarus_login_guard"] = guard
    # WEBCLI-03: the identity-independent failed-login ceiling. Same window
    # and persistence as the per-identity guard, four times the capacity:
    # it answers the attacker who farms real peers once the header spoof
    # is closed.
    global_guard = LoginGuard(max_attempts=GLOBAL_LOGIN_MAX,
                              path=Path.home() / ".lazarus" / "guard-global.json")
    app.extensions["lazarus_global_login_guard"] = global_guard
    chat_limiter = TokenBucket(CHAT_RATE, CHAT_BURST)
    app.extensions["lazarus_chat_limiter"] = chat_limiter

    # ===== CSRF =====
    # Every state-changing request from a logged-in session, and the two
    # public login/setup forms, must carry a token that lives in the session.
    # The token is minted lazily on first render, injected into every template
    # as `csrf_token`, posted back as a hidden form field or the
    # X-CSRF-Token header (the JS fetch wrapper in base.html adds it), and
    # compared here with hmac so a cross-site request without the token is
    # rejected before it reaches a route.
    CSRF_FIELD = "csrf_token"
    CSRF_HEADER = "X-CSRF-Token"
    PUBLIC_POST_ROUTES = ("/admin/login", "/admin/setup")
    # WEBCLI-05: the session key holding the credential epoch a session was
    # minted under. A mismatch with the config's current epoch is a dead
    # session -- the revocation path of every password/username change.
    SESSION_EPOCH = "epoch"

    def _csrf_token() -> str:
        token = session.get(CSRF_FIELD)
        if not token:
            token = secrets.token_urlsafe(32)
            session[CSRF_FIELD] = token
        return token

    @app.before_request
    def revoke_stale_sessions():
        """
        WEBCLI-05: a session minted under an older credential epoch is dead.

        Password and username changes bump the epoch; every session that
        did not go through the change -- including a stolen-cookie replay --
        lands here and is cleared before any route or CSRF check sees it.
        Runs before `csrf_protect` so the revocation decides first.
        """
        if session.get("logged_in") and \
                session.get(SESSION_EPOCH) != cfg().credential_epoch():
            session.clear()

    @app.before_request
    def csrf_protect():
        if request.method != "POST":
            return None
        # Login and setup are public POSTs that still mutate state, so they
        # are protected. Every other POST is only worth CSRF-protecting once
        # it carries a session; an unauthenticated one is rejected by the
        # route's own login guard (401) and must not be told anything else.
        if not session.get("logged_in") and request.path not in PUBLIC_POST_ROUTES:
            return None
        expected = session.get(CSRF_FIELD)
        supplied = request.headers.get(CSRF_HEADER)
        if not supplied:
            supplied = request.form.get(CSRF_FIELD)
        if not supplied:
            payload = request.get_json(silent=True)
            if isinstance(payload, dict):
                supplied = payload.get(CSRF_FIELD)
        if (not expected or not supplied
                or not hmac.compare_digest(str(expected), str(supplied))):
            return jsonify({"error": "CSRF token missing or invalid"}), 400
        return None

    def cfg():
        """Fresh config every request so saved settings take effect immediately."""
        return Config()

    def client_ip():
        """The address to throttle: the socket peer, unless a trusted proxy
        vouches for the header.

        WEBCLI-03: `trust_proxy` used to mean "believe the first XFF entry
        from any connection" -- a direct attacker rotated identities per
        request and walked past every guard. Now the header is only read
        when the peer itself is a configured trusted proxy
        (`trusted_proxies`, loopback by default), and within the header the
        RIGHTMOST entry wins: the value the trusted proxy itself appended,
        which a client-supplied spoof cannot displace even when the proxy
        appends instead of overwrites.
        """
        config = cfg()
        peer = request.remote_addr or "unknown"
        if config.data.get("trust_proxy") and _is_trusted_proxy(peer, config):
            xff = request.headers.get("X-Forwarded-For", "")
            if xff:
                return xff.split(",")[-1].strip()
        return peer

    def _is_trusted_proxy(peer, config):
        """WEBCLI-03: is this socket peer allowed to speak for a client?

        Entries are IPs or CIDRs (`trusted_proxies` in the config, loopback
        by default). An unparseable peer or entry fails closed.
        """
        allowed = config.data.get("trusted_proxies") or ["127.0.0.1", "::1"]
        try:
            peer_ip = ipaddress.ip_address(peer)
        except ValueError:
            return False
        for entry in allowed:
            try:
                if peer_ip in ipaddress.ip_network(entry, strict=False):
                    return True
            except ValueError:
                continue
        return False

    def require_login():
        # WEBCLI-05: the epoch check is depth behind `revoke_stale_sessions`
        # (which clears the session first); kept so the denial holds even for
        # a caller that somehow reached a route with a stale session.
        return bool(session.get("logged_in")) and \
            session.get(SESSION_EPOCH) == cfg().credential_epoch()

    def _rotate_credentials(config):
        """
        WEBCLI-05: revoke every OTHER session after a credential change.

        Three layers, strongest first: the session signer is re-keyed, so
        every cookie signed with the old key fails its signature outright;
        the credential epoch is bumped, so a replayed old cookie is cleared
        by `revoke_stale_sessions` even if a signature were somehow valid;
        and this client's own session is re-minted from scratch -- new
        cookie, new CSRF token -- which the route returns so the page can
        adopt the fresh token.
        """
        epoch = config.bump_credential_epoch()
        app.secret_key = config.rotate_secret_key()
        session.clear()
        session["logged_in"] = True
        session["user"] = config.data["username"]
        session[SESSION_EPOCH] = epoch

    # The chat page loads its history on open, so every visible line has to be
    # recorded somewhere. The demo did it inside its pipeline; the session
    # deliberately does not, because a stage's reply is produced on a worker
    # thread and only becomes a chat message when a route hands it to the page.
    recorded = _RecentSet()

    def _remember(role, text):
        if text:
            Memory().save_message(role, text)

    def _remember_once(job_id, text):
        """
        Record a finished job's reply the first time anyone collects it.

        The page polls every couple of seconds and keeps polling until it sees
        a finished state, so without this the same reply would be appended to
        the history on every poll that arrives after the job ends. The id is
        consumed only once there is real text for it: an empty reply (a job
        that died before saying anything) must not burn the id, or the reply
        a later poll or sweep would have collected is lost for good.
        """
        if not text:
            return
        if recorded.add(job_id):
            _remember("assistant", text)

    def _collect_finished():
        """
        Record the replies of jobs nobody was polling when they finished.

        A poll records the reply it collects, which works right up until the
        browser stops polling: a reload, a closed tab, a laptop lid, a dropped
        connection. A blueprint takes fifteen minutes, so that is not an edge
        case -- and the stage still finished, so the transcript ends on a bare
        progress line and the reply it produced is gone for good. `_remember_once`
        keeps this from double-recording whatever a poll already collected.
        """
        for job in jobs.registry.finished():
            reply = (job.result or {}).get("response") if job.result else ""
            if not reply and job.error:
                # WEBCLI-04: the sweep used to write raw `job.error` here,
                # persisting whatever the exception quoted into the
                # transcript. Same catalog sentence the poll shows.
                reply = f"❌ {_job_failure_message(job)}"
            _remember_once(job.id, reply)

    @app.context_processor
    def inject_version():
        """`version` in every template, without any route having to pass it.

        Passing it per-route is how a version box goes stale: the route that
        forgets is invisible until someone reads the rendered page and
        notices the number is a release behind. There is one version, so
        there is one place it comes from.
        """
        return {"version": __version__}

    @app.context_processor
    def inject_csrf():
        """`csrf_token` in every template. Minting it here also creates the
        session entry a form's POST will be checked against."""
        return {"csrf_token": _csrf_token()}

    @app.context_processor
    def inject_output_url():
        """Where generated sites live, for the templates that link to one.

        The admin app never serves output itself (the trust boundary, T1.2),
        so a link to a generated page has to point at the output origin that
        `__main__` started at boot. Empty string when it did not -- the
        templates then show the sites without a working link instead of
        linking into an origin that does not exist.
        """
        return {"output_url": app.config.get("OUTPUT_URL", "")}

    @app.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        # The admin plane is not embeddable: clickjacking a logged-in panel
        # gets nothing else to work with (T5.2).
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.errorhandler(500)
    def internal_error(exc):
        """
        The last line of defence: no raw traceback leaves the process.

        Without this, an unhandled exception answered with werkzeug's own
        error page -- exception text, frames and all -- to whoever held the
        URL. The page gets one honest sentence; the traceback goes to the
        server log where someone who can act on it reads it.
        """
        app.logger.error("unhandled error on %s", request.path, exc_info=True)
        if request.path.startswith("/api/"):
            return jsonify({"error": "خطای داخلی سرور؛ جزئیات در لاگ ثبت شد.",
                            "status": "error"}), 500
        return render_template(
            "error.html",
            message="خطای داخلی سرور؛ لطفاً دوباره تلاش کنید."), 500

    # ===== PUBLIC =====

    def _list_output_sites(config):
        """The generated pages, newest path first, for the listing pages."""
        sites = []
        if config.output_dir.exists():
            for f in sorted(config.output_dir.rglob("*.html")):
                rel = f.relative_to(config.output_dir).as_posix()
                sites.append({"name": f.stem, "file": rel,
                              "size": f.stat().st_size})
        return sites

    @app.route("/")
    def index():
        return render_template("index.html", sites=_list_output_sites(cfg()))

    @app.route("/preview/<path:filename>")
    def preview(filename):
        """A generated file lives on the output origin, not here.

        Kept as a redirect so old links and bookmarks land on the right
        origin; the file itself is never served from the admin plane.
        """
        output_url = app.config.get("OUTPUT_URL", "")
        if not output_url:
            return "The output server is not running.", 503
        return redirect(output_url + "preview/" + filename)

    # ===== FIRST-TIME SETUP =====

    @app.route("/admin/setup", methods=["GET", "POST"])
    def setup():
        config = cfg()
        if not config.data.get("is_first_run", False):
            return redirect(url_for("login"))

        if request.method == "POST":
            gen_user = request.form.get("gen_username", "")
            gen_pass = request.form.get("gen_password", "")
            new_user = request.form.get("new_username", "").strip()
            new_pass = request.form.get("new_password", "").strip()

            if not config.login(gen_user, gen_pass):
                return render_template("setup.html", error="اطلاعات ورود اشتباه است",
                                       success=False)
            if len(new_user) < 2:
                return render_template("setup.html",
                                       error="یوزرنیم حداقل ۲ کاراکتر", success=False)
            if len(new_pass) < 8:
                return render_template("setup.html",
                                       error="پسورد حداقل ۸ کاراکتر", success=False)

            config.complete_setup(new_user, new_pass)
            session["logged_in"] = True
            session["user"] = new_user
            # WEBCLI-05: stamp the epoch the new credentials define, so the
            # session this setup mints is the epoch's first valid one.
            session[SESSION_EPOCH] = config.credential_epoch()
            return redirect(url_for("admin"))

        return render_template("setup.html", error=None, success=False)

    # ===== AUTH =====

    @app.route("/admin/login", methods=["GET", "POST"])
    def login():
        config = cfg()
        if config.data.get("is_first_run", False):
            return redirect(url_for("setup"))

        if request.method == "POST":
            ip = client_ip()
            # WEBCLI-03: the per-identity cap and the global ceiling both
            # answer 429 here -- farming fresh identities stops at the
            # global counter even when every per-identity one is empty.
            if guard.is_limited(ip) or global_guard.is_limited("__global__"):
                return render_template(
                    "login.html",
                    error="تلاش زیاد. ۵ دقیقه دیگر امتحان کنید."), 429
            if config.login(request.form.get("username", ""),
                            request.form.get("password", "")):
                guard.reset(ip)
                session["logged_in"] = True
                session["user"] = config.data["username"]
                # WEBCLI-05: a session is only as old as its credentials.
                session[SESSION_EPOCH] = config.credential_epoch()
                return redirect(url_for("admin"))
            guard.record(ip)
            global_guard.record("__global__")
            return render_template("login.html", error="نام کاربری یا پسورد اشتباه است")
        return render_template("login.html", error=None)

    @app.route("/logout", methods=["POST"])
    def logout():
        """Sign out. POST only, with the CSRF token (T5.2).

        A GET link let any page -- or a generated one, or an email preview --
        log the admin out with an <img src>. As a state-changing POST it is
        already covered by csrf_protect, so only this app's own forms reach
        it.
        """
        session.clear()
        return redirect(url_for("index"))

    # ===== ADMIN =====

    @app.route("/admin")
    def admin():
        if not require_login():
            return redirect(url_for("login"))
        return render_template("admin.html", sites=_list_output_sites(cfg()),
                               config=cfg().public_data())

    @app.route("/admin/chat")
    def admin_chat():
        if not require_login():
            return redirect(url_for("login"))
        return render_template("chat.html", config=cfg().public_data())

    @app.route("/admin/settings")
    def admin_settings():
        if not require_login():
            return redirect(url_for("login"))
        return render_template("settings.html", config=cfg().public_data())

    @app.route("/admin/settings/api")
    def admin_api():
        if not require_login():
            return redirect(url_for("login"))
        return render_template("api_settings.html", config=cfg().public_data())

    # ===== API =====

    @app.route("/api/chat", methods=["POST"])
    def api_chat():
        """
        One conversation turn.

        There is no API-key precheck here any more. The session asks for a key
        only at the point it is about to spend one, so a greeting is answered
        from the canned table on an install with nothing configured yet --
        where the old precheck refused the greeting too.
        """
        if not require_login():
            return jsonify({"error": "login"}), 401
        if not chat_limiter.allow(client_ip()):
            return jsonify({"error": "درخواستهای زیاد؛ کمی صبر کنید.",
                            "status": "error"}), 429
        payload = request.get_json(silent=True) or {}
        msg = (payload.get("message") or "").strip()
        if not msg:
            return jsonify({"error": "پیام خالی است", "status": "error"}), 400
        # Before this turn joins the transcript, close any gap left by a stage
        # that finished unobserved -- otherwise the new message is recorded on
        # top of the hole and the two end up in the wrong order for good.
        _collect_finished()
        try:
            result = chat_session.Session(cfg()).handle(msg)
        except Exception as e:
            app.logger.error("chat turn failed", exc_info=True)
            message = _friendly_error(e)
            return jsonify({"response": f"❌ {message}", "error": message,
                            "status": "error", "files": []}), 500
        _remember("user", msg)
        # A turn that started a job has not said anything yet -- its real reply
        # arrives from the poll route, which records it there instead.
        if not result.get("job"):
            _remember("assistant", result.get("response", ""))
        return jsonify(result)

    @app.route("/api/stop", methods=["POST"])
    def api_stop():
        """
        Ask the running stage to stop at its next safe point.

        The machinery is `Session.stop` and `Job.request_stop`, polled by each
        worker at its safe points: the executor between instructions, the
        install between commands, the proposal and blueprint between steps and
        work units. `stop()` is safe to call when nothing runs: it answers
        with the "nothing is running" message instead.
        """
        if not require_login():
            return jsonify({"error": "login"}), 401
        return jsonify(chat_session.Session(cfg()).stop())

    @app.route("/api/build/<job_id>")
    def api_build(job_id):
        """
        Progress for a running stage, and its reply once it finishes.

        The work functions in `modules.session` return the same payload shape
        `/api/chat` does, so a finished job needs no translation here: the page
        runs the same rendering branch whichever route the reply came from.
        """
        if not require_login():
            return jsonify({"error": "login"}), 401
        job = jobs.registry.get(job_id)
        if job is None:
            # Restarted process, or a job old enough to have aged out of the
            # registry. Either way there is nothing left to wait for, so the
            # poll loop is told to stop rather than left spinning.
            return jsonify({"status": "error", "job": job_id, "files": [],
                            "response": "این کار دیگر در حال اجرا نیست.",
                            "error": "unknown job"}), 404

        snap = job.snapshot()
        # WEBCLI-04: the log tail never ships. Nothing in the page reads it,
        # and for a failed job those last lines are the traceback dump -- the
        # one channel the raw frames had into the browser. The frames live in
        # the protected server log keyed by the job id (jobs._run); the poll
        # carries the id instead.
        snap.pop("log", None)
        # Fast Mode block: the same mode/budget/site facts the history route
        # ships, so a running poll can move the budgeted stage bar and the
        # edit-mode state without a second request.
        config = cfg()
        sess = chat_session.Session(config)
        snap["fm"] = _fm_payload(config, sess,
                                 app.config.get("OUTPUT_URL", ""))
        # "state" is the conversation's state everywhere the page reads it, so
        # the job's own lifecycle travels under its own name instead of
        # overwriting that in the merge below.
        snap["job_state"] = snap.pop("state")
        snap["job"] = snap.pop("id")
        # ...and "state" is then filled with the conversation's, because the
        # page draws the stage bar from it on every poll. Without this a poll
        # carries no state at all: mid-build the steps already finished would
        # read as not done, and a job that died without a result would take the
        # whole bar down with it -- at the one moment it is worth looking at.
        # A finished job's own result overrides this below; it settled the
        # state itself and knows it before this read could see it.
        snap["state"] = sess.state

        if snap["job_state"] == jobs.RUNNING:
            return jsonify({**snap, "status": "working", "files": [],
                            "response": _progress(snap)})

        if job.result:
            # The result carries an empty "job" from the session's own reply
            # builder, which would erase the id the page is polling with.
            finished = {**snap, **job.result, "job": job.id}
        else:
            # WEBCLI-04: the raw `error` field is gone; both the machine
            # field and the bubble carry the catalog sentence plus the
            # correlation id. job.error itself stays in memory only.
            msg = _job_failure_message(job)
            finished = {**snap, "status": "error", "files": [],
                        "error": msg if job.error else "",
                        "response": f"❌ {msg}"}
        _remember_once(job.id, finished.get("response", ""))
        return jsonify(finished)

    @app.route("/api/fetch-models", methods=["POST"])
    def api_fetch_models():
        if not require_login():
            return jsonify({"error": "login"}), 401
        data = request.get_json(silent=True) or {}
        api_url = data.get("api_url", "")
        api_key = data.get("api_key", "")
        if not api_url or not api_key:
            return jsonify({"error": "URL و Key الزامی است", "models": []})
        # The key leaves the machine in this request's Authorization header,
        # to a URL the page chose -- check the destination before it goes.
        error = _key_destination_error(cfg(), api_url, server_side=False,
                                       pasted_key=True)
        if error:
            return jsonify({"error": error, "models": []})
        try:
            r = requests.get(api_url.rstrip("/") + "/models",
                             headers={"Authorization": f"Bearer {api_key}"},
                             timeout=15,
                             allow_redirects=False)
            if r.status_code == 200:
                models = [m.get("id", "") for m in r.json().get("data", [])
                          if m.get("id")]
                return jsonify({"models": sorted(models)})
            return jsonify({"error": f"HTTP {r.status_code}", "models": []})
        except Exception as e:
            app.logger.warning("fetch-models failed: %s", e)
            return jsonify({"error": _friendly_error(e), "models": []})

    @app.route("/api/test-model", methods=["POST"])
    def api_test_model():
        if not require_login():
            return jsonify({"error": "login"}), 401
        config = cfg()
        data = request.get_json(silent=True) or {}
        client_url = data.get("api_url") or ""
        pasted_key = data.get("api_key") or ""
        api_url = client_url or config.data["api"]["url"]
        api_key = pasted_key or config.data["api"]["key"]
        model = data.get("model") or config.data["api"]["model"]
        # A saved model is tested with its OWN key, resolved here by index.
        # The browser never holds one -- /api/models-list ships redacted -- so
        # a page that could only send what it has would test the active key
        # against the saved model's URL and answer a question nobody asked.
        server_side = not client_url
        idx = data.get("model_index")
        if isinstance(idx, int):
            saved = _saved_model(config, idx)
            if saved is None:
                return jsonify({"ok": False,
                                "error": "مدل ذخیره‌شده پیدا نشد"})
            if saved.get("url"):
                api_url = saved["url"]
                server_side = True
            api_key = saved.get("key") or api_key
            model = saved.get("name") or model
        # A URL the page merely echoes back from config is not a
        # client-chosen destination -- same origin as the entry the key
        # already lives with -- so the active key may still be tested there.
        if (not server_side and client_url
                and config.data["api"].get("url")
                and _origin(urlparse(client_url)) == _origin(
                    urlparse(config.data["api"]["url"]))):
            server_side = True
        if not api_url or not api_key:
            return jsonify({"ok": False, "error": "URL و Key الزامی است"})
        # WEBCLI-01: whatever key this test would spend -- the pasted one, or
        # the active/saved one the fields fall back to -- must never travel
        # to a destination config did not choose, and a page-chosen URL is
        # hardened against SSRF before any key leaves.
        error = _key_destination_error(config, api_url, server_side=server_side,
                                       pasted_key=bool(pasted_key))
        if error:
            return jsonify({"ok": False, "error": error})
        url = api_url.rstrip("/")
        if not url.endswith("/chat/completions"):
            url += "/chat/completions"
        try:
            r = requests.post(
                url,
                headers={"Authorization": f"Bearer {api_key}",
                         "Content-Type": "application/json"},
                json={"model": model,
                      "messages": [{"role": "user", "content": "say ok"}],
                      "max_tokens": 10},
                timeout=20,
                allow_redirects=False)
            if r.status_code != 200:
                return jsonify({"ok": False, "error": f"HTTP {r.status_code}"})
            choices = r.json().get("choices", [])
            content = "ok"
            if choices:
                content = choices[0].get("message", {}).get("content") or "ok"
            return jsonify({"ok": True, "response": content[:50], "model": model})
        except Exception as e:
            app.logger.warning("test-model failed: %s", e)
            return jsonify({"ok": False, "error": _friendly_error(e)})

    @app.route("/api/save-password", methods=["POST"])
    def api_save_password():
        if not require_login():
            return jsonify({"error": "login"}), 401
        config = cfg()
        data = request.get_json(silent=True) or {}
        if not config.verify_password(data.get("old_password", "")):
            return jsonify({"error": "پسورد فعلی اشتباه است"})
        new_pass = data.get("new_password", "")
        if len(new_pass) < 8:
            return jsonify({"error": "پسورد حداقل ۸ کاراکتر"})
        config.set_password(new_pass)
        # WEBCLI-05: the credential changed, so every session that knew the
        # old one -- a stolen cookie included -- is revoked, and this client
        # is re-minted. The page gets the fresh CSRF token to adopt.
        _rotate_credentials(config)
        return jsonify({"ok": True, "csrf_token": _csrf_token()})

    @app.route("/api/save-username", methods=["POST"])
    def api_save_username():
        if not require_login():
            return jsonify({"error": "login"}), 401
        config = cfg()
        data = request.get_json(silent=True) or {}
        if not config.verify_password(data.get("password", "")):
            return jsonify({"error": "پسورد اشتباه است"})
        new_user = data.get("new_username", "").strip()
        if len(new_user) < 2:
            return jsonify({"error": "یوزرنیم حداقل ۲ کاراکتر"})
        config.data["username"] = new_user
        config.save()
        # WEBCLI-05: same revocation path as a password change -- a username
        # is half the credential, and the sessions that knew it must die.
        _rotate_credentials(config)
        return jsonify({"ok": True, "csrf_token": _csrf_token()})

    @app.route("/api/save-api", methods=["POST"])
    def api_save_api():
        if not require_login():
            return jsonify({"error": "login"}), 401
        config = cfg()
        data = request.get_json(silent=True) or {}
        # "Use" on a saved model activates the whole entry -- url, key and
        # model id together, resolved server-side by index. Activating url
        # and model while silently keeping the old key (the old behaviour,
        # once the page could no longer send a key) pairs a provider with a
        # credential that was never meant for it.
        idx = data.get("model_index")
        if isinstance(idx, int):
            saved = _saved_model(config, idx)
            if saved is None:
                return jsonify({"error": "مدل ذخیره‌شده پیدا نشد"})
            config.data["api"]["url"] = saved.get("url", "")
            config.data["api"]["key"] = saved.get("key", "")
            config.data["api"]["model"] = saved.get("name", "")
        else:
            if data.get("api_url"):
                config.data["api"]["url"] = data["api_url"]
            if data.get("api_key"):
                config.data["api"]["key"] = data["api_key"]
            if data.get("api_model"):
                config.data["api"]["model"] = data["api_model"]
        config.save()
        return jsonify({"ok": True})

    @app.route("/api/add-model", methods=["POST"])
    def api_add_model():
        if not require_login():
            return jsonify({"error": "login"}), 401
        data = request.get_json(silent=True) or {}
        name, url, key = data.get("name"), data.get("url"), data.get("key")
        if not name or not url or not key:
            return jsonify({"error": "نام، URL و Key الزامی است"})
        cfg().add_model(name, url, key)
        return jsonify({"ok": True})

    @app.route("/api/remove-model", methods=["POST"])
    def api_remove_model():
        if not require_login():
            return jsonify({"error": "login"}), 401
        data = request.get_json(silent=True) or {}
        try:
            index = int(data.get("index", -1))
        except (TypeError, ValueError):
            # A non-numeric index is a broken client, not a server fault.
            return jsonify({"error": "ایندکس نامعتبر است"})
        cfg().remove_model(index)
        return jsonify({"ok": True})

    @app.route("/api/chat-history")
    def api_chat_history():
        if not require_login():
            return jsonify({"error": "login"}), 401
        # Sweep up any reply that finished while nobody was polling, before the
        # history is read -- this route is the first thing a reopened page asks
        # for, which makes it the place where a stage that finished behind the
        # user's back becomes a line they can actually see.
        _collect_finished()
        # The stage indicator is drawn from `state`, so it has to be part of
        # the first thing the page asks for. Without it a reload shows an empty
        # bar until the next message, which reads as "the build was lost" on
        # exactly the stage that takes fifteen minutes.
        running = jobs.registry.active()
        config = cfg()
        sess = chat_session.Session(config)
        return jsonify({
            "history": Memory().get_history(limit=50),
            "state": sess.state,
            "job": running.id if running is not None else "",
            "resume_hint": sess.resume_hint(),
            # Fast Mode: mode, budgets, live-site state and edit history, all
            # from config.fast_mode and the session file -- the page draws the
            # mode card, the budgeted stage bar and the preview panel from it.
            "fm": _fm_payload(config, sess, app.config.get("OUTPUT_URL", "")),
        })

    @app.route("/api/save-depth", methods=["POST"])
    def api_save_depth():
        """Choose how much work the next build does: "standard" (full site)
        or "quick" (backend-only API, ready in minutes)."""
        if not require_login():
            return jsonify({"error": "login"}), 401
        config = cfg()
        data = request.get_json(silent=True) or {}
        depth = str(data.get("depth") or "")
        if depth not in ("standard", "quick"):
            return jsonify({"error": "عمق ساخت نامعتبر است"})
        config.data["build_depth"] = depth
        config.save()
        return jsonify({"ok": True})

    @app.route("/api/stats")
    def api_stats():
        """Live counters from the AI client: how many calls this process spent."""
        if not require_login():
            return jsonify({"error": "login"}), 401
        from ..engine import lib
        return jsonify(lib.stats_snapshot())

    @app.route("/api/models-list")
    def api_models_list():
        if not require_login():
            return jsonify({"error": "login"}), 401
        models = cfg().data.get("models", [])
        safe_models = [
            {k: v for k, v in m.items() if k != "key"}
            for m in models
        ]
        return jsonify({"models": safe_models})

    # ===== USER =====

    @app.route("/user")
    def user_page():
        return render_template("index.html", sites=_list_output_sites(cfg()))

    return app
