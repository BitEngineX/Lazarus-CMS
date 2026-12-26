"""
The conversation, as a state machine.

The demo classified every message and hoped for the best: "بله" was a keyword,
so "بله" typed at a proposal became small talk. Here the *state* resolves the
ambiguity instead. When Lazarus is waiting for a verdict on a proposal, "بله"
means yes, because nothing else is being asked.

    idle ──(intake: signal)──> proposal_review ──(yes)──> blueprint_review
                                     │                          │ yes
                                     │ anything else            ▼
                                     └─> revised, rebuilt   program_review
                                                                │ yes
                                                                ▼
                                                    building ──> live

Classification therefore happens in one state only. In `idle`,
`intake.screen_message` decides, and everything conversational -- a greeting,
"تو کی هستی", thanks -- is answered from `intake.canned()` with **no API call
at all**. In the review states a local yes/no match is enough.

*Only stable states are written to disk.* A build takes many paid calls and
a `proposing` state persisted across a crash would leave the conversation
wedged in a stage no thread is working on. What is running is the job
registry's business, and `handle()` asks it before doing anything else -- which
also means the user cannot mutate the session while a thread is writing to it.
"""

from __future__ import annotations

import re
import threading
import time
from pathlib import Path

from ..engine import (blueprint_engine, compiler_engine, intake, lib,
                      proposal_engine)
from . import executor, jobs, live_edit, projects, toolchain

IDLE = "idle"
PROPOSAL_REVIEW = "proposal_review"
BLUEPRINT_REVIEW = "blueprint_review"
PROGRAM_REVIEW = "program_review"
BUILT = "built"
LIVE = "live"
# Fast Mode's edit session (M3): the site is live and the user is iterating on
# it by chat. Transient by nature -- one message, one small job -- so it is
# persisted only while that job runs, and `handle()` heals it back to LIVE if
# a crash ever left it on disk with no thread behind it.
LIVE_EDITING = "live_editing"
# The user said "no" at the install gate: this project is closed. Routing an
# archived session to `_idle` keeps the honest half of the old behaviour (a
# new project can be described right here) without the lie of reusing LIVE --
# a state that means a site is actually serving.
ARCHIVED = "archived"

# What `/api/chat` puts in "status". The page already branches on "done".
CHAT = "chat"
WORKING = "working"
ERROR = "error"

# One verdict vocabulary for every gate (T7.2): the web session and the CLI
# review loop must answer the same word the same way. The "نعم" the Arabic
# canned prompt teaches is a verdict here now, exactly as it is there.
from ..engine.gates_vocabulary import (  # noqa: E402
    BACK as _BACK,
    lang_key,
    FILLER as _FILLER,
    LADDER as _LADDER,
    NO as _NO,
    norm_set as _norm_set,
    YES as _YES,
)


def _matches(message: str, vocabulary: set[str]) -> bool:
    """
    True when the whole message is that verdict and nothing else.

    A substring test would read "نه، رنگش رو عوض کن" as a plain no and throw
    away the instruction that followed it. So the match is over the entire
    message: either every word is a verdict word (or harmless filler), or this
    is content and belongs to whichever state knows what to do with content.
    """
    norm = intake.normalize(message)
    if not norm:
        return False
    if norm in vocabulary:
        return True
    tokens = norm.split()
    return (any(t in vocabulary for t in tokens)
            and all(t in vocabulary or t in _FILLER for t in tokens))


# Install verbs recognised *anywhere* in a message, not just as the whole of
# it. This is the one place a substring reading is the right call: at the
# BUILT gate there is nothing else the user could mean, and the alternative
# (falling through to a fresh proposal) throws away an hour of build work.
_INSTALL = _norm_set([
    "نصب", "نصبش", "راه اندازی", "راه بنداز", "بالا بیار", "اجرا", "اجراش",
    "دیپلوی", "منتشر", "انتشار",
    "install", "deploy", "publish", "launch", "run", "ship", "setup",
])


def _contains_install(message: str) -> bool:
    """True when an install/deploy verb appears anywhere in the message."""
    norm = intake.normalize(message)
    if not norm:
        return False
    tokens = set(norm.split())
    if tokens & _INSTALL:
        return True
    # Multi-word verbs ("راه اندازی") survive normalisation as phrases.
    return any(verb in norm for verb in _INSTALL if " " in verb)


# ══════════════════════════════════════════════════════════════════════
#  What the session says
# ══════════════════════════════════════════════════════════════════════
#
# Separate from `intake._CANNED`: those are intake's lines about intake, and
# these are about stages intake knows nothing about. Sharing one table would
# mean editing the engine to reword a CMS message.

# The dispatch gate (MRT-05): busy check -> project/pointer selection ->
# job registration is one critical section per process. The web layer
# serves requests on a thread pool; without it, two simultaneous "start"
# messages could both pass the busy check and mutate the shared
# .current pointer / session state before either job was registered.
_DISPATCH_GATE = threading.Lock()

_MESSAGES = {
    "Persian": {
        "no_key": "❌ اول API را در تنظیمات وارد کنید.",
        "busy": "یک کار دیگر در حال اجراست ({label}). صبر کنید تا تمام شود.",
        "starting": "شروع کردم. این چند دقیقه طول می‌کشد.",
        "proposal_started": "دارم پروپوزال را می‌نویسم — این حدود یک دقیقه طول می‌کشد.",
        "one_shot_started": ("دارم سایت را یک‌جا می‌سازم: طرح، بک‌اند، صفحه‌ها و "
                             "اجرای سایت — بدون نیاز به تأیید بین مراحل."),
        "proposal_ready": ("پروپوزال آماده شد:\n\n{summary}\n\n"
                           "تأیید می‌کنید؟ اگر چیزی را می‌خواهید عوض کنم، "
                           "همین‌جا بنویسید."),
        "revising": "دارم پروپوزال را با این تغییر بازنویسی می‌کنم.",
        "blueprint_started": "دارم نقشهٔ فنی را می‌سازم. این طولانی‌ترین مرحله است.",
        "blueprint_ready": ("نقشهٔ فنی آماده شد:\n\n{summary}\n\n"
                            "تأیید می‌کنید تا برنامهٔ ساخت را کامپایل کنم؟"),
        "blueprint_partial": ("نقشهٔ فنی ناتمام ماند — {left} بخش باقی مانده "
                              "(معمولاً یعنی سهمیهٔ API تمام شده). هرچه ساخته "
                              "شده روی دیسک محفوظ است."),
        # Said instead of the line above when the remaining units are ones the
        # engine has written off. "Try again" is not advice there -- a plain
        # resume skips them and changes nothing -- so this says what broke and
        # promises the retry the next answer actually performs.
        "blueprint_stuck": ("نقشهٔ فنی روی {left} بخش گیر کرده که چند بار "
                            "شکسته‌اند:\n{details}\n"
                            "اگر دوباره بگویید، همان‌ها را از نو تلاش می‌کنم."),
        "blueprint_retry": ("این بار {count} بخشِ شکسته را از نو تلاش می‌کنم."),
        "blueprint_quick": ("نقشهٔ فنی با یک کال آماده شد: {pages} صفحه، "
                            "{entities} موجودیت — {calls} کال، {seconds} ثانیه. "
                            "تأیید می‌کنید تا برنامهٔ ساخت را کامپایل کنم؟"),
        # Degrade is the design, not a failure: the model said nothing usable
        # and the template pack filled the gaps. The reasons say which.
        "blueprint_quick_degraded": ("نقشهٔ فنی آماده شد، اما با تکمیل "
                                     "قاعده‌محور از قالب‌های پیش‌فرض: "
                                     "{pages} صفحه — چون {reasons}. "
                                     "می‌توانید تأیید کنید یا در تنظیمات، حالت "
                                     "Standard را برای نقشهٔ کامل‌تر برگزینید."),
        "blueprint_no_revise": ("در این مرحله فقط می‌توانم تأیید بگیرم یا به "
                                "پروپوزال برگردم. برای تغییر، بنویسید «برگرد»."),
        "back_to_proposal": "برگشتیم به پروپوزال. چه چیزی را عوض کنم؟",
        "program_ready": ("برنامهٔ ساخت کامپایل شد:\n\n{summary}\n\n"
                          "این مرحله {calls} فراخوانی API خرج می‌کند. شروع کنم؟"),
        "build_started": ("ساخت شروع شد: {total} دستور. پیشرفت را همین‌جا "
                          "گزارش می‌دهم."),
        "build_resumed": ("ادامهٔ ساخت از دستور {done} — {remaining} دستور "
                          "باقی مانده از {total}. پیشرفت را همین‌جا گزارش "
                          "می‌دهم."),
        "built": ("ساخت تمام شد: {done} از {total} دستور، {files} فایل.\n"
                  "حالا وابستگی‌ها را نصب و پروژه را build کنم؟"),
        "built_flawed": ("ساخت تمام شد ولی {flawed} فایل کامل نیست و {failed} "
                         "دستور شکست خورد.\nبا همین ادامه بدهم و نصب کنم؟"),
        "install_started": "دارم پکیج‌ها را نصب و پروژه را build می‌کنم.",
        "edit_started": ("دارم تغییر را روی سایت زنده اعمال می‌کنم — حداکثر "
                          "۲ دقیقه (۲ کال). پیشرفت همین‌جا گزارش می‌شود."),
        "edit_done": "اعمال شد: {files}. پیش‌نمایش تازه شد.",
        "edit_rolled_back": ("تغییر اعمال نشد و کامل برگردانده شد — سایت روی "
                              "نسخهٔ قبلی سالم است.\nدلیل: {reason}"),
        "edit_nothing": ("پچ قابل اعمالی پیدا نکردم. دقیق‌تر بگویید کدام صفحه "
                          "یا بخش را می‌خواهید عوض کنید."),
        "install_gate": ("پروژه ساخته شده و منتظر نصب است. برای نصب بنویسید "
                         "«نصب کن» و برای رها کردنش بنویسید «نه». برای پروژهٔ "
                         "جدید یک گفتگوی تازه شروع کنید."),
        "live": "سایت آماده است. از /preview/index.html ببینید.",
        "live_at": ("سایت بالا آمد و روی {url} در حال اجراست — بک‌اند و "
                    "فرانت‌اند از یک آدرس سرو می‌شوند، پس درخواست‌های /api هم "
                    "کار می‌کنند."),
        "repaired": "{count} فایل بعد از خطای واقعی اصلاح شد: {files}",
        "cancelled": "باشه، متوقف شد. هر وقت خواستید دوباره شروع کنیم.",
        "nothing": "الان کاری در حال اجرا نیست.",
        "stopped": "متوقف شد. کاری که انجام شده باقی می‌ماند.",
        "failed": "❌ {stage} شکست خورد: {reason}",
        "resume": "می‌توانید دوباره بگویید تا از همان‌جا ادامه بدهم.",
        "resume_after_restart": ("یک ساخت ناتمام روی دیسک مانده است: {remaining} "
                                 "دستور از {total} باقی مانده. بگویید «ادامه» تا "
                                 "از همان‌جا ادامه بدهم."),
        "proposal_retry": ("هیچ‌چیز ذخیره نشده — توضیح پروژه را دوباره بفرستید "
                           "تا از نو بسازم."),
    },
    "English": {
        "no_key": "❌ Set the API endpoint in settings first.",
        "busy": "Something else is running ({label}). Wait for it to finish.",
        "starting": "Started. This takes a few minutes.",
        "proposal_started": "Writing the proposal — about a minute.",
        "one_shot_started": ("Building the site in one go: design, backend, "
                             "pages and a running preview — no gates in between."),
        "proposal_ready": ("The proposal is ready:\n\n{summary}\n\n"
                           "Approve it? If you want anything changed, say so "
                           "here."),
        "revising": "Rewriting the proposal with that change.",
        "blueprint_started": "Building the technical blueprint. This is the "
                             "longest stage.",
        "blueprint_ready": ("The blueprint is ready:\n\n{summary}\n\n"
                            "Approve it so I can compile the build program?"),
        "blueprint_partial": ("The blueprint is incomplete — {left} units "
                              "remain (usually the API quota ran out). "
                              "Everything built so far is kept on disk."),
        "blueprint_stuck": ("The blueprint is stuck on {left} unit(s) that "
                            "have failed repeatedly:\n{details}\n"
                            "Say the word again and I will retry those."),
        "blueprint_retry": "Retrying {count} failed unit(s) this time.",
        "blueprint_quick": ("The blueprint is ready from one call: "
                            "{pages} pages, {entities} entities — "
                            "{calls} call(s), {seconds}s. Approve it so I "
                            "can compile the build program?"),
        "blueprint_quick_degraded": ("The blueprint is ready, but filled "
                                     "rule-based from the default templates: "
                                     "{pages} pages — because {reasons}. "
                                     "Approve it, or pick Standard in the "
                                     "settings for a fuller design."),
        "blueprint_no_revise": ("At this stage I can only take approval or go "
                                "back to the proposal. Say \"back\" to revise."),
        "back_to_proposal": "Back at the proposal. What should I change?",
        "program_ready": ("The build program is compiled:\n\n{summary}\n\n"
                          "Running it costs {calls} API calls. Start?"),
        "build_started": ("Build started: {total} instructions. I will report "
                          "progress here."),
        "build_resumed": ("Resuming the build from instruction {done} -- "
                          "{remaining} of {total} left. I will report progress "
                          "here."),
        "built": ("Build finished: {done} of {total} instructions, {files} "
                  "files.\nInstall dependencies and build the project now?"),
        "built_flawed": ("Build finished, but {flawed} files are incomplete "
                         "and {failed} instructions failed.\nGo on and install "
                         "anyway?"),
        "install_started": "Installing packages and building the project.",
        "edit_started": ("Applying that change to the live site -- at most 2 "
                          "minutes (2 calls). Progress is reported here."),
        "edit_done": "Applied: {files}. The preview is refreshed.",
        "edit_rolled_back": ("The change did not hold and was fully rolled "
                              "back -- the site is healthy on the previous "
                              "version.\nReason: {reason}"),
        "edit_nothing": ("I could not produce an applicable patch. Say more "
                          "precisely which page or section to change."),
        "install_gate": ("The project is built and waiting to be installed. "
                         "Say \"install\" to install it, or \"no\" to leave it -- "
                         "you can describe a new project right here afterwards."),
        "live": "The site is ready. Open /preview/index.html.",
        "live_at": ("The site is up and running at {url} -- the backend and "
                    "the built frontend are served from one origin, so its "
                    "/api requests work."),
        "repaired": "{count} file(s) repaired against a real error: {files}",
        "cancelled": "Stopped. Say the word whenever you want to start again.",
        "nothing": "Nothing is running right now.",
        "stopped": "Stopped. Everything already done is kept.",
        "failed": "❌ {stage} failed: {reason}",
        "resume": "Ask again and I will pick up where it stopped.",
        "resume_after_restart": ("An unfinished build is on disk: {remaining} of "
                                 "{total} instructions left. Say \"continue\" and "
                                 "I will resume it."),
        "proposal_retry": ("Nothing was saved -- send the project description "
                           "again and I will start over."),
    },
}
# Arabic speakers get the English table rather than a machine translation:
# intake answers them in Arabic, and these lines would be worse than plain.
_MESSAGES["Arabic"] = _MESSAGES["English"]


def _family(language: str) -> str:
    """
    Which canned table to answer from. One mapping, shared by every stack
    that talks to a user -- the same reason the vocabulary is shared.
    """
    return lang_key(language)


# ══════════════════════════════════════════════════════════════════════
#  The session
# ══════════════════════════════════════════════════════════════════════

class Session:
    """
    One conversation. Loaded from disk per request, saved after each turn.

    `registry` is injectable so a test can run the whole flow on its own job
    registry instead of the process-wide one, and `project` so a test can point
    at a `tmp_path` without touching `~/.lazarus`.
    """

    def __init__(self, config, project=None, *, registry=None):
        self.config = config
        self.registry = registry if registry is not None else jobs.registry
        self.project = project if project is not None else projects.current(config)
        self.data = self._read()

    # ===== disk =====

    def _read(self) -> dict:
        blank = {"state": IDLE, "language": "Persian", "description": "",
                 "notes": [], "unclear": 0, "updated": 0.0}
        if self.project is None:
            return blank
        stored = projects.read_json(self.project.session_path, default=None)
        if not isinstance(stored, dict):
            return blank
        blank.update(stored)
        return blank

    def save(self) -> None:
        if self.project is None:
            return
        self.data["updated"] = time.time()
        projects.write_json(self.project.session_path, self.data)

    def _settle(self, state: str, **fields) -> None:
        """
        Record a finished stage from the job thread.

        Re-read first: the instance that started the job has been sitting in
        memory for however long the build took, and writing its stale copy back
        would undo anything the stage itself recorded.
        """
        self.data = self._read()
        self.data["state"] = state
        self.data.update(fields)
        self.save()

    # ===== small helpers =====

    @property
    def state(self) -> str:
        return self.data.get("state") or IDLE

    @property
    def language(self) -> str:
        return self.data.get("language") or "Persian"

    def _say(self, reply: str, status: str = CHAT, **extra) -> dict:
        """
        Build the reply. Deliberately does not touch the disk.

        A stage that finishes quickly -- a stubbed model in a test, a compile --
        settles its own state from the job thread while the request thread is
        still on its way out. If replying also saved, that last write would put
        the pre-launch state back and lose the transition. So saving happens at
        named points instead: before a job is started, and by the job itself.
        """
        payload = {"response": reply, "status": status, "state": self.state,
                   "files": [], "job": ""}
        payload.update(extra)
        return payload

    def _canned(self, key: str) -> str:
        return intake.canned(self.language, key)

    def _text(self, key: str, **fields) -> str:
        """One of this module's own strings, in the user's language."""
        return _MESSAGES[_family(self.language)][key].format(**fields)

    def _ready(self) -> str:
        """Empty when a call could be made, otherwise why it cannot."""
        lib.use_config(self.config)
        return "" if lib.has_key() else self._text("no_key")

    # ═══════════════════════════════════════════════════════════════════
    #  The one entry point
    # ═══════════════════════════════════════════════════════════════════

    def handle(self, message: str) -> dict:
        """
        One user turn. Returns exactly what `/api/chat` sends back.

        The whole dispatch sits inside one process-wide gate (MRT-05): the
        busy check, the project/pointer selection and the job registration
        used to be three separate moments, so two simultaneous requests
        could both see "nothing running", both mutate the pointer and the
        session state, and only one of them would discover at the very end
        that it cannot start -- with the other's project already selected.
        The gate makes check-select-register one critical section. It is
        cheap: every slow stage runs on its job thread, never under it.
        """
        with _DISPATCH_GATE:
            return self._handle(message)

    def _handle(self, message: str) -> dict:
        """
        One user turn. Returns exactly what `/api/chat` sends back.

        The busy check comes first for two reasons: the honest one is that the
        user should be told a build is running rather than have their message
        quietly ignored, and the structural one is that it makes the job thread
        the only writer to `session.json` for as long as it runs.
        """
        running = self.registry.active()
        if running is not None:
            return self._say(self._text("busy", label=running.label or running.kind),
                             WORKING, job=running.id)

        if self.state == LIVE_EDITING and running is None:
            # An edit is one small job; a LIVE_EDITING state on disk with no
            # thread behind it is a crash's fingerprint, not a session. The
            # site itself is still live, so the honest state is LIVE.
            self.data["state"] = LIVE

        detected = intake.detect_language(message)
        if intake.is_substantive(message):
            # A stray "ok" must not flip the conversation into English.
            self.data["language"] = detected

        route = {
            PROPOSAL_REVIEW: self._review_proposal,
            BLUEPRINT_REVIEW: self._review_blueprint,
            PROGRAM_REVIEW: self._review_program,
            BUILT: self._review_built,
            LIVE: self._live_chat,
            LIVE_EDITING: self._live_chat,
            ARCHIVED: self._idle,
        }.get(self.state, self._idle)
        payload = route(message)
        if payload["status"] != WORKING:
            # Nothing is running, so this thread is the only writer and the
            # counters and state this turn changed are safe to persist.
            self.save()
        return payload

    # ═══════════════════════════════════════════════════════════════════
    #  idle -- the only state that classifies
    # ═══════════════════════════════════════════════════════════════════

    def _idle(self, message: str) -> dict:
        kind = intake.screen_message(message)

        if kind in ("greeting", "about", "smalltalk", "nonsense"):
            self.data["unclear"] = 0
            return self._say(self._canned(
                {"greeting": "greet", "about": "about",
                 "smalltalk": "smalltalk", "nonsense": "nonsense"}[kind]))

        if kind == "quit":
            return self._say(self._canned("bye"))

        if kind == "unclear" and intake.is_substantive(message):
            return self._weigh(message)

        if kind in ("empty", "filler", "unclear"):
            # The same escalation intake uses: gentle, then explicit, then a
            # template, then a warning. Repeating one line four times is how a
            # user concludes nothing is listening.
            step = min(self.data.get("unclear", 0), len(_LADDER) - 1)
            self.data["unclear"] = self.data.get("unclear", 0) + 1
            return self._say(self._canned(_LADDER[step]))

        # "signal", and "force" -- a user who insists gets taken at their word.
        self.data["unclear"] = 0
        return self._begin(message, forced=(kind == "force"))

    def _weigh(self, message: str) -> dict:
        """
        An `unclear` message long enough to be an attempt at a brief.

        The screen only knows the words it was given, and a real brief can miss
        every one of them: "وب لاگ" written with a space is not the "وبلاگ" in
        the signal list, so a paragraph describing a whole project screened as
        `unclear` and got answered with a greeting. Intake itself does not stop
        there -- `unclear` is absent from its USELESS_KINDS -- so weigh the
        message the way intake does instead of dismissing it.

        The weighing is intake's own: `local_readiness` on the `READY_SCORE`
        line, and the same bounded questioning underneath. A brief under the
        line earns the same ask intake gives ("partial"), and after the same
        two rounds intake would stop asking too -- the build goes ahead on
        professional assumptions rather than the user repeating themselves a
        third time.
        """
        if intake.local_readiness(message) >= intake.READY_SCORE:
            self.data["unclear"] = 0
            return self._begin(message)
        if self.data.get("unclear", 0) >= 2:
            # Mirrors intake's MAX_CLARIFY_ROUNDS: two asks, then take the user
            # at their word instead of asking a third time.
            self.data["unclear"] = 0
            return self._begin(message, forced=True)
        self.data["unclear"] = self.data.get("unclear", 0) + 1
        return self._say(self._canned("partial"))

    def _review_built(self, message: str) -> dict:
        """
        Files exist but nothing is installed. Yes installs; a clear no closes
        the project; anything else re-asks.

        Falling through to `_idle` here was the single most expensive bug in the
        flow: after an hour of building, "نصب کن" (or a message that quoted the
        build report back and then said it) did not match `_YES` as a *whole
        message*, so it landed in `_idle`, screened as a fresh brief, and
        started writing a new proposal -- silently discarding the build the
        user was standing on.

        So this gate is deliberately narrower than the others:
          * an install verb anywhere in the message installs,
          * a whole-message no closes,
          * everything else re-asks instead of guessing.
        A new project still starts from a fresh chat, which is honest about the
        fact that editing a built project is a stage that does not exist yet.
        """
        if _matches(message, _YES) or _contains_install(message):
            return self._start_install()
        if _matches(message, _NO):
            # Closed, not live: LIVE means a site is serving, and two projects
            # could not both be that. ARCHIVED still accepts a new brief.
            self.data["state"] = ARCHIVED
            return self._say(self._text("cancelled"))
        return self._say(self._text("install_gate"))

    # ═══════════════════════════════════════════════════════════════════
    #  Stage 1 -- the proposal
    # ═══════════════════════════════════════════════════════════════════

    def _begin(self, message: str, *, forced: bool = False) -> dict:
        """A real description arrived. Make the project and write a proposal."""
        blocked = self._ready()
        if blocked:
            return self._say(blocked, ERROR)

        self.project = projects.get(self.config, message)
        projects.set_current(self.config, self.project)
        # A fresh project starts from a blank session, not from whatever the
        # previous one left in memory -- except the language, which the user
        # has just demonstrated again.
        language = self.data.get("language") or "Persian"
        self.data = self._read()
        self.data["language"] = language
        self.data["description"] = message
        self.data["notes"] = []
        if forced:
            self.data["notes"].append(self._canned("forced"))
        self.save()
        if self._one_shot_enabled():
            return self._run_one_shot(self._text("one_shot_started"))
        return self._run_proposal(self._text("proposal_started"))

    def _one_shot_enabled(self) -> bool:
        """
        True when a fresh quick brief should go straight to a live site.

        The AI-Studio shape: one message, one job -- proposal, blueprint,
        compile, build, serve -- with no "yes" gates in between. Gated on
        the config flag so a caller (and the review-gate tests) that never
        asked for it keeps the step-by-step flow.
        """
        data = getattr(self.config, "data", None) or {}
        depth = data.get("build_depth") or "quick"
        return depth == "quick" and bool(data.get("quick_one_shot"))

    def _run_one_shot(self, opening: str) -> dict:
        """
        The whole quick build in one job, from the user's message to LIVE.

        proposal (1 call) -> quick blueprint (1 call) -> compile -> executor ->
        toolchain.build (pages, publish, serve, repair, runtime agent).
        A failure at any step settles at PROPOSAL_REVIEW, where saying
        "yes" continues from the artifacts already on disk -- nothing built
        is thrown away.
        """
        blocked = self._ready()
        if blocked:
            return self._say(blocked, ERROR)
        description = self.data.get("description") or ""
        project = self.project
        config = self.config
        output_dir = self.config.output_dir

        def work(job):
            lib.use_config(self.config)
            project.activate()
            job.log("one-shot: proposal -> blueprint -> compile -> build -> live")
            try:
                proposal = proposal_engine.quick(
                    description, path=str(project.proposal_path),
                    language=self.language,
                    should_stop=lambda: job.stopping)
                if proposal.get("quick_stopped"):
                    self._settle(IDLE)
                    return self._say(self._text("stopped") + "\n"
                                     + self._text("proposal_retry"))
                name = (proposal.get("project_brief") or {}).get("project_name")
                if name:
                    project.set_name(name)
                blueprint = blueprint_engine.quick_blueprint(
                    proposal, path=str(project.blueprint_path),
                    proposal_path=str(project.proposal_path),
                    should_stop=lambda: job.stopping)
                if job.stopping:
                    self._settle(BLUEPRINT_REVIEW)
                    return self._say(self._text("stopped") + "\n"
                                     + self._text("resume"))
                program = compiler_engine.compile_blueprint(
                    blueprint, depth="quick",
                    blueprint_path=str(project.blueprint_path))
                compiler_engine.save_program(program, str(project.program_path))
                report = executor.Executor(project, job=job).run()
                if report["halted"]:
                    raise RuntimeError(str(report["halted"]))
                if report["pending"]:
                    self._settle(PROGRAM_REVIEW)
                    return self._say(self._text("stopped") + "\n"
                                     + self._text("resume"))
            except Exception as exc:  # noqa: BLE001 -- report, never strand the session
                self._settle(PROPOSAL_REVIEW)
                return self._say(
                    self._text("failed", stage="one-shot", reason=exc)
                    + "\n" + self._text("resume"), ERROR)
            result = toolchain.build(project, output_dir, job=job,
                                     ask=lib.ask_ai)
            if not result.get("ok"):
                self._settle(PROPOSAL_REVIEW)
                return self._say(
                    self._text("failed", stage=result.get("failed") or "build",
                               reason=result.get("reason") or "")
                    + "\n" + self._text("resume"), ERROR)
            self._settle(LIVE, site_url=result.get("url") or "")
            message = self._text("live_at", url=result["url"]) \
                if result.get("url") else self._text("live")
            return self._say(message, "done", files=_published(output_dir))

        return self._launch("build", work, opening, label="one-shot build")

    def _run_proposal(self, opening: str, change: str = "") -> dict:
        description = self.data.get("description") or ""
        project = self.project

        def work(job):
            lib.use_config(self.config)
            project.activate()
            job.log(f"endpoint: {lib.describe_endpoint()}")
            # The settings page's depth chooses the proposal path too (spec
            # row 1: quick = the whole document in one call, 180s). Before
            # 5.13.2 `quick()` existed only as a library -- the session always
            # walked the five-stage loop, whose 10-20 calls quietly spent most
            # of a quick run's whole 17-call purse on stage one alone.
            depth = (self.config.data or {}).get("build_depth") or "quick"
            if depth not in ("standard", "quick"):
                depth = "quick"
            path = str(project.proposal_path)
            try:
                if change:
                    # A revision regenerates only the answers the change
                    # touches; the one-call map has no revision shape of its
                    # own, so every depth walks `apply_change` here. Its own
                    # label map: this engine's "[2/5] answering all sections"
                    # is not the blueprint's "[2/10] architecture", and the
                    # shared map once rendered the first as the second.
                    report = _stage_reporter(
                        job, proposal_engine.STAGE_COUNT,
                        labels=_STANDARD_PROPOSAL_LABELS_FA)
                    proposal = proposal_engine.load_proposal(path)
                    change_report = proposal_engine.apply_change(
                        proposal, change, progress=report,
                        should_stop=lambda: job.stopping)
                    if job.stopping:
                        # `apply_change` only reaches the caller's save when it
                        # ran to the end, so the proposal on disk is still the
                        # last complete one -- the user says the word and it
                        # replays.
                        self._settle(PROPOSAL_REVIEW)
                        return self._say(self._text("stopped") + "\n"
                                         + self._text("resume"))
                    if not change_report.get("ok"):
                        # PB-02: a failed revision used to be persisted with
                        # its mutated brief and confirmed=True still set --
                        # the next build then mixed the new scope with the
                        # old answers. Nothing is saved now: the failed
                        # change surfaces as the job's error, the confirmed
                        # proposal on disk stays authoritative.
                        raise lib.AIError(str(change_report.get("error")
                                              or "the change could not be "
                                                "applied"))
                    proposal_engine.save_proposal(proposal, path)
                elif depth == "quick":
                    # The one-call document, with the quick map's own three
                    # honest steps driving the bar -- "[2/3] applying the
                    # answers" reads as work because it is work.
                    proposal = proposal_engine.quick(
                        description, path=path,
                        progress=_stage_reporter(
                            job, proposal_engine.QUICK_STAGE_COUNT,
                            labels=_QUICK_PROPOSAL_LABELS_FA),
                        language=self.language,
                        should_stop=lambda: job.stopping)
                    if proposal.get("quick_stopped"):
                        # PB-10: the stop landed before or during the one
                        # call -- the engine polled it and persisted nothing,
                        # so the honest landing is the same as the standard
                        # depth's: back to idle, start over. (A stop that
                        # arrives after the save carries no marker: the
                        # document is complete on disk and the normal
                        # landing below is the truthful one.)
                        self._settle(IDLE)
                        return self._say(self._text("stopped") + "\n"
                                         + self._text("proposal_retry"))
                    # quick saves a complete document by design -- even the
                    # degrade path writes a full rule-based skeleton -- so a
                    # stop that lands mid-call has nothing half-written to
                    # unwind: the review settle below is the honest landing,
                    # not idle-with-retry.
                else:
                    proposal = proposal_engine.build_proposal(
                        description, path=path,
                        progress=_stage_reporter(
                            job, proposal_engine.STAGE_COUNT,
                            labels=_STANDARD_PROPOSAL_LABELS_FA),
                        language=self.language,
                        should_stop=lambda: job.stopping)
                    if job.stopping:
                        # `build_proposal` saves nothing on a stop, so there is
                        # no half-written proposal on disk to resume into: the
                        # honest answer is back to idle and start over.
                        self._settle(IDLE)
                        return self._say(self._text("stopped") + "\n"
                                         + self._text("proposal_retry"))
            except Exception:
                # Same contract as the blueprint stage: what is on disk is
                # whatever got built before the raise, and PROPOSAL_REVIEW is
                # the state whose answer can resume it. Without the settle,
                # the session stayed wherever it was -- a state no answer
                # could move, with the failure reported as raw text.
                self._settle(PROPOSAL_REVIEW)
                raise
            name = (proposal.get("project_brief") or {}).get("project_name")
            if name:
                project.set_name(name)
            self._settle(PROPOSAL_REVIEW)
            return self._say(self._text("proposal_ready",
                                        summary=_describe_proposal(proposal)))

        return self._launch("proposal", work, opening, label="proposal")

    def _review_proposal(self, message: str) -> dict:
        if _matches(message, _YES):
            return self._run_blueprint()
        if _matches(message, _NO):
            return self._say(intake.review_nudge(self.language, 1))

        # Anything else is a change request. `apply_change` rather than a full
        # rebuild: it updates the binding brief first and then regenerates only
        # the answers the change touches, which is both cheaper and the reason
        # that function exists.
        blocked = self._ready()
        if blocked:
            return self._say(blocked, ERROR)
        _append_revision(self.data, message)
        self.save()
        return self._run_proposal(self._text("revising"), change=message)

    # ═══════════════════════════════════════════════════════════════════
    #  Stage 2 -- the blueprint
    # ═══════════════════════════════════════════════════════════════════

    def _run_blueprint(self) -> dict:
        blocked = self._ready()
        if blocked:
            return self._say(blocked, ERROR)
        project = self.project

        # A previous run ended on units the engine had written off. Answering
        # again means "try harder", so this run clears their attempt counters
        # -- otherwise `_run_units` skips them, no call is made, and the same
        # "N units remain" comes back forever.
        retry = bool(self.data.get("blueprint_stuck"))
        self.data["blueprint_stuck"] = False
        # The settings page's depth chooses the blueprint path too: quick is
        # the one-call map (spec row 3: <=3 calls / 420s, degrade fills every
        # gap from the template pack instead of retrying), standard keeps the
        # resumable ten-stage loop. Before 5.13.1 the session always walked
        # the standard loop -- the released quick map was never wired in, and
        # a single API hiccup mid-marathon looked like the counter lost work.
        depth = (self.config.data or {}).get("build_depth") or "quick"
        if depth not in ("standard", "quick"):
            depth = "quick"

        def work(job):
            lib.use_config(self.config)
            project.activate()
            proposal = proposal_engine.load_proposal(str(project.proposal_path))
            if retry and depth == "standard":
                design = blueprint_engine.load_blueprint(
                    str(project.blueprint_path))
                cleared = blueprint_engine.clear_attempts(design)
                if cleared:
                    blueprint_engine.save_blueprint(
                        design, str(project.blueprint_path))
                    job.log(self._text("blueprint_retry", count=cleared))
            if depth == "standard":
                # A resume lands here with the units the previous run
                # checkpointed. Saying so is what keeps "4/10" from reading
                # as lost work.
                try:
                    prior = blueprint_engine.load_blueprint(
                        str(project.blueprint_path))
                    done_before = len((prior.get("progress") or {}).get(
                        "completed") or [])
                except Exception:
                    done_before = 0
                if done_before:
                    job.log(f"ادامه از دیسک: {done_before} بخش انجام‌شده "
                            "پرش می‌خورد")
            try:
                if depth == "quick":
                    # The quick map announces its own four numbered steps
                    # ("[2/4] mapping entities onto tables..."); this reporter
                    # turns them into the bar's counter in Persian. A bare
                    # `job.log` here is how 5.13.1 lost the detail the owner
                    # had learned to read: the stage showed only its name.
                    blueprint = blueprint_engine.quick_blueprint(
                        proposal,
                        path=str(project.blueprint_path),
                        proposal_path=str(project.proposal_path),
                        progress=_stage_reporter(
                            job, blueprint_engine.QUICK_STAGE_COUNT,
                            labels=_QUICK_BLUEPRINT_LABELS_FA),
                        should_stop=lambda: job.stopping)
                else:
                    blueprint = blueprint_engine.build_blueprint(
                        proposal,
                        path=str(project.blueprint_path),
                        proposal_path=str(project.proposal_path),
                        retry_failed=retry,
                        progress=_stage_reporter(job,
                                                 blueprint_engine.STAGE_COUNT),
                        should_stop=lambda: job.stopping)
            except Exception:
                # A raise here is not the same as losing the work: every unit
                # is checkpointed as it finishes, so the design on disk is
                # whatever got built before the failure. Staying at the
                # proposal is what makes "بله" resume it -- `build_blueprint`
                # skips completed units -- instead of stranding the run in a
                # state no answer moves. Without this the stage that raised
                # left the session at whatever it was before, which looked
                # identical but meant the checkpoint was unreachable.
                self._settle(PROPOSAL_REVIEW)
                raise

            # PB-04: the quick branch is taken on the artifact's
            # authoritative mode, not on the historical presence of a
            # `quick` telemetry key -- a standard run that inherited a
            # quick checkpoint used to be announced as a complete quick
            # design while its completed list held standard units.
            if blueprint_engine.blueprint_mode(blueprint) == "quick":
                quick = (blueprint or {}).get("quick") or {}
            else:
                quick = None
            if quick:
                # Complete by construction: degrade fills every gap from the
                # template pack, so the standard completeness ledger does not
                # apply -- its completed list holds the one "quick" marker,
                # not the standard unit keys, and remaining_units() would
                # misread a finished quick design as half-built.
                self._settle(BLUEPRINT_REVIEW)
                key = ("blueprint_quick_degraded" if quick.get("degraded")
                       else "blueprint_quick")
                # The engine records the degrade ledger in English; pasted
                # into the Persian sentence around it, the reply spoke two
                # languages at once ("چون seconds budget of 420s ran out...")
                # and carried the provider's raw JSON dump. Known patterns
                # translate; unknown ones travel as-is.
                fa = _family(self.language) == "Persian"
                reasons_raw = quick.get("degraded_reasons") or []
                reasons = "؛ ".join(
                    _quick_reason_fa(r) if fa else str(r) for r in reasons_raw)
                return self._say(self._text(
                    key,
                    pages=quick.get("pages", 0),
                    entities=quick.get("entities", 0),
                    calls=quick.get("calls", 0),
                    seconds=quick.get("seconds", 0),
                    reasons=reasons
                    or ("مدل پاسخ قابل‌استفاده نداد" if fa
                        else "the model was unreachable")))

            if job.stopping:
                # The engine returned at a safe boundary -- between stages,
                # before a unit, between repair rounds. Everything finished is
                # checkpointed on disk, so the next "بله" resumes instead of
                # starting over; this is the proposal gate that does exactly
                # that.
                self._settle(PROPOSAL_REVIEW)
                return self._say(self._text("stopped") + "\n"
                                 + self._text("resume"))

            # `build_blueprint` returns normally when it runs out of quota or
            # budget as well as when it finishes, and both leave a half-built
            # design on disk. Settling on that would walk the user into the
            # compile step with a blueprint that is missing most of its
            # classes. So completeness is checked here rather than inferred
            # from "the thread did not raise".
            left = blueprint_engine.remaining_units(blueprint)
            if left:
                stuck = blueprint_engine.exhausted_units(blueprint)
                if stuck:
                    # Distinguish "the API stopped serving" from "these units
                    # keep failing": only the second is escapable by retrying,
                    # and only this branch knows which one happened.
                    self._settle(PROPOSAL_REVIEW, blueprint_stuck=True)
                    return self._say(
                        self._text("blueprint_stuck", left=left,
                                   details=_describe_stuck(stuck)), ERROR)
                self._settle(PROPOSAL_REVIEW)
                return self._say(
                    self._text("blueprint_partial", left=left) + "\n"
                    + self._text("resume"), ERROR)

            self._settle(BLUEPRINT_REVIEW)
            return self._say(self._text("blueprint_ready",
                                        summary=_describe_blueprint(blueprint)))

        return self._launch("blueprint", work,
                            self._text("blueprint_started"), label="blueprint")

    def _review_blueprint(self, message: str) -> dict:
        if _matches(message, _YES):
            return self._compile()
        if _matches(message, _BACK) or _matches(message, _NO):
            self.data["state"] = PROPOSAL_REVIEW
            return self._say(self._text("back_to_proposal"))
        # The explicit boundary. `build_blueprint` takes no top-level notes, so
        # there is nothing here to apply a revision to, and inventing the
        # plumbing to fake one would be worse than the two honest options.
        return self._say(self._text("blueprint_no_revise"))

    # ═══════════════════════════════════════════════════════════════════
    #  Stage 3 -- compiling. Offline, so it happens in the request.
    # ═══════════════════════════════════════════════════════════════════

    def _compile(self) -> dict:
        project = self.project
        project.activate()
        blueprint = blueprint_engine.load_blueprint(str(project.blueprint_path))
        try:
            # The settings page chooses the build depth; a "quick" build
            # compiles only the backend core so a test project is ready in
            # minutes instead of an hour. "quick" is also the default: a build
            # the user can repeat in minutes is the one they stay in the loop
            # for. "standard" is the deliberate upgrade from settings.
            depth = (self.config.data or {}).get("build_depth") or "quick"
            if depth not in ("standard", "quick"):
                depth = "quick"
            program = compiler_engine.compile_blueprint(
                blueprint, depth=depth,
                blueprint_path=str(project.blueprint_path))
        except compiler_engine.CompileError as exc:
            return self._say(self._text("failed", stage="compile", reason=exc),
                             ERROR)
        compiler_engine.save_program(program, str(project.program_path))
        self.data["state"] = PROGRAM_REVIEW
        calls = sum(1 for i in program.get("instructions") or []
                    if i.get("op") != "CHECKPOINT")
        return self._say(self._text("program_ready",
                                    summary=_describe_program(program),
                                    calls=calls))

    # ═══════════════════════════════════════════════════════════════════
    #  Stage 4 -- the build, then the toolchain
    # ═══════════════════════════════════════════════════════════════════

    def _review_program(self, message: str) -> dict:
        if _matches(message, _YES):
            return self._start_build()
        if _matches(message, _NO):
            self.data["state"] = BLUEPRINT_REVIEW
            return self._say(self._text("cancelled"))
        # The program is compiled from the blueprint with no model involved, so
        # there is nothing in it to argue with: the argument belongs upstream.
        return self._say(self._text("blueprint_no_revise"))

    def resume_hint(self) -> str | None:
        """Tell a user who just opened the page that a build is resumable.

        After a Lazarus restart the job registry is empty, so the poll route
        answers "unknown job" even though the executor saved every
        instruction's status. When the session is sitting at the program gate
        with a program on disk that is not finished, that state is a build
        waiting for one word -- and the page should say so instead of making
        the user rediscover it.
        """
        if self.state != PROGRAM_REVIEW or self.project is None:
            return None
        program = projects.read_json(self.project.program_path, default=None)
        if not isinstance(program, dict):
            return None
        instructions = program.get("instructions") or []
        remaining = sum(1 for i in instructions if i.get("status") != "done")
        if remaining <= 0:
            return None
        return self._text("resume_after_restart",
                          remaining=remaining, total=len(instructions))

    def _start_opening(self, instructions: list) -> str:
        """The line that announces a build -- "started" or "resumed".

        A halted build resumes from where it stopped, so the opening line has
        to say so: a fresh "شروع شد" makes a resumption look like a restart,
        which is exactly the confusion a user reported. The count of `done`
        instructions is the resume marker: zero means a real start.
        """
        total = len(instructions)
        done = sum(1 for i in instructions if i.get("status") == "done")
        if done:
            return self._text("build_resumed", done=done,
                              remaining=total - done, total=total)
        return self._text("build_started", total=total)

    def _start_build(self) -> dict:
        blocked = self._ready()
        if blocked:
            return self._say(blocked, ERROR)
        project = self.project
        config = self.config

        def work(job):
            lib.use_config(config)
            project.activate()
            report = executor.Executor(project, job=job).run()

            # A build that did not finish stays at the gate rather than moving
            # on to "built". The executor saved each instruction's status as it
            # went, so saying yes again resumes from there and costs only what
            # is left -- which is the whole point of persisting that status.
            if report["halted"]:
                self._settle(PROGRAM_REVIEW)
                return self._say(
                    self._text("failed", stage="build", reason=report["halted"])
                    + "\n" + self._text("resume"), ERROR)
            if report["pending"]:
                self._settle(PROGRAM_REVIEW)
                return self._say(self._text("stopped") + "\n"
                                 + self._text("resume"))

            self._settle(BUILT)
            if report["failed"] or report["flawed"]:
                return self._say(self._text("built_flawed",
                                            flawed=report["flawed"],
                                            failed=report["failed"]))
            return self._say(self._text("built", done=report["done"],
                                        total=report["total"],
                                        files=len(report["files"])))

        program = projects.read_json(project.program_path, default={}) or {}
        return self._launch("build", work,
                            self._start_opening(program.get("instructions") or []),
                            label="build")

    def _start_install(self) -> dict:
        project = self.project
        output_dir = self.config.output_dir

        def work(job):
            # The build stage configured the API for its own calls. A resume
            # in a fresh process -- a restart, an install gate reached
            # directly -- has never done that, and the repair pass inside
            # toolchain would otherwise fail with "No API key" even though
            # the key is in the config. Same seam as _start_build.
            lib.use_config(self.config)
            # `ask` is passed so a tree that does not import can be repaired
            # against the real traceback rather than reported as a dead end.
            result = toolchain.build(project, output_dir, job=job,
                                     ask=lib.ask_ai)
            if not result["ok"]:
                # State stays at BUILT: the generated tree is untouched by a
                # failed install, so retrying is one word and costs no calls.
                return self._say(
                    self._text("failed", stage=result["failed"],
                               reason=result["reason"])
                    + "\n" + self._text("resume"), ERROR)
            self._settle(LIVE, site_url=result.get("url") or "")
            fixed = []
            for outcome in (result.get("repairs") or {}).values():
                if isinstance(outcome, dict):
                    fixed.extend(outcome.get("fixed") or [])
            fixed = list(dict.fromkeys(fixed))  # dedupe, preserve order
            message = self._text("live_at", url=result["url"]) \
                if result.get("url") else self._text("live")
            if fixed:
                message += "\n" + self._text("repaired", count=len(fixed),
                                             files=", ".join(fixed))
            return self._say(message, "done", files=_published(output_dir))

        return self._launch("install", work, self._text("install_started"),
                            label="install")

    # ═══════════════════════════════════════════════════════════════════
    #  Live site -- the chat edit loop (Fast Mode, M3)
    # ═══════════════════════════════════════════════════════════════════

    def _live_chat(self, message: str) -> dict:
        """
        The site is live: a substantive message is now an edit request.

        Before this state existed, a LIVE session routed to `_idle`, so the
        message that followed a finished build was screened as a *new*
        project -- the one outcome the owner's directive rules out. Here the
        conversation stuff (a greeting, thanks, "تو کی هستی") still gets the
        canned answer with zero calls, and everything else is a targeted
        patch against the running site.
        """
        kind = intake.screen_message(message)
        if kind in ("greeting", "about", "smalltalk", "nonsense") \
                and not intake.is_substantive(message):
            self.data["unclear"] = 0
            return self._say(self._canned(
                {"greeting": "greet", "about": "about",
                 "smalltalk": "smalltalk", "nonsense": "nonsense"}[kind]))
        if kind == "quit":
            return self._say(self._canned("bye"))
        if kind in ("empty", "filler") or (kind == "unclear"
                                           and not intake.is_substantive(message)):
            step = min(self.data.get("unclear", 0), len(_LADDER) - 1)
            self.data["unclear"] = self.data.get("unclear", 0) + 1
            return self._say(self._canned(_LADDER[step]))
        # Everything else -- "signal", "force", "project", "partial", and an
        # unclear message with real substance in it -- is an edit request: the
        # user is pointing at their live site, and the AI Studio contract says
        # take them at their word.
        blocked = self._ready()
        if blocked:
            return self._say(blocked, ERROR)
        return self._start_live_edit(message)

    def _start_live_edit(self, message: str) -> dict:
        """One message, one small edit job, the site stays live throughout."""
        blocked = self._ready()
        if blocked:
            return self._say(blocked, ERROR)
        project = self.project
        config = self.config
        output_dir = config.output_dir

        def work(job):
            lib.use_config(config)
            project.activate()
            result = live_edit.run_edit(project, message, job=job,
                                        ask=lib.ask_ai,
                                        output_dir=output_dir)
            # The site stays live whatever happened to the edit: a held patch
            # leaves it better, a rolled-back one leaves it where it was.
            self._settle(LIVE)
            applied = result.get("applied") or []
            if result.get("rolled_back"):
                return self._say(self._text(
                    "edit_rolled_back", reason=result.get("reason") or ""),
                    ERROR)
            if not applied:
                return self._say(self._text("edit_nothing"), CHAT)
            reply = self._text("edit_done", files=", ".join(applied))
            if result.get("degraded"):
                for note in (result.get("telemetry") or {}).get("degradations", []):
                    reply += f"\n• {note}"
            return self._say(reply, "done",
                             files=[{"name": name} for name in applied])

        return self._launch("edit", work, self._text("edit_started"),
                            label="live edit")

    # ═══════════════════════════════════════════════════════════════════
    #  Jobs
    # ═══════════════════════════════════════════════════════════════════

    def _launch(self, kind: str, work, opening: str, *, label: str) -> dict:
        """
        Start a stage on a thread and tell the user what is now running.

        The save happens *before* the thread starts, not after: the worker's
        first act is to re-read this file, and a save afterwards would be a race
        with it. The job id is not saved at all -- it belongs to this process,
        and a restart would leave a persisted one pointing at nothing.

        The work function returns the same payload shape `handle()` does, so
        the poll route can hand the finished job's result straight back to the
        page without a second translation layer.
        """
        self.save()
        try:
            job = self.registry.start(kind, work, label=label)
        except jobs.Busy as busy:
            return self._say(
                self._text("busy", label=busy.job.label or busy.job.kind),
                WORKING, job=busy.job.id)
        return self._say(opening, WORKING, job=job.id)

    def stop(self) -> dict:
        """Ask the running job to stop at its next safe point."""
        running = self.registry.active()
        if running is None:
            return self._say(self._text("nothing"))
        running.request_stop()
        return self._say(self._text("stopped"), WORKING, job=running.id)


# ══════════════════════════════════════════════════════════════════════
#  Turning an engine's log lines into job progress
# ══════════════════════════════════════════════════════════════════════

# The engine announces each stage as "  [3/10] naming classes, one call per
# module...". It was written as a command-line tool, so that is all it says:
# there is no callback that reports a step count.
_STAGE_LINE = re.compile(r"\[(\d+)\s*/\s*(\d+)\]\s*(.*)")


def _short_call_error(err: str) -> str:
    """
    One bounded Persian clause for a failed model call, for chat bubbles.

    The raw AIError text carries the provider's JSON dump ("HTTP 429:
    {\"error\": ...}") -- fine in a log, noise inside a sentence. The rate
    limit gets its name; another HTTP status keeps its number; a timeout is
    named; anything else is truncated rather than guessed at.
    """
    text = " ".join(str(err).split())
    lowered = text.lower()
    if "429" in text or "rate limit" in lowered or "rate_limit" in lowered:
        return "محدودیت نرخ API (429)"
    if "timed out" in lowered:
        return "پایان مهلت پاسخ"
    found = re.search(r"HTTP (\d{3})", text)
    if found:
        return f"خطای HTTP {found.group(1)}"
    return text[:80] + ("…" if len(text) > 80 else "")


def _quick_reason_fa(reason: str) -> str:
    """
    The quick blueprint's degrade ledger, in the user's language.

    The engine records the reasons in English ("seconds budget of 420s ran
    out - filled from the templates"); the owner's chat showed the seam
    where those met the Persian sentence around them. Patterns translate;
    an unknown reason travels as-is instead of being mangled.
    """
    text = " ".join(str(reason).split())
    if text.startswith("stopped by request mid-map"):
        return "وسط نقشه به درخواست شما متوقف شد — از قالب‌های پیش‌فرض تکمیل شد"
    if text.startswith("stopped by request"):
        return "به درخواست شما متوقف شد — از قالب‌های پیش‌فرض تکمیل شد"
    found = re.match(r"seconds budget of (\d+)s", text)
    if found:
        return (f"بودجهٔ {int(found.group(1))} ثانیه‌ای تمام شد — از قالب‌های "
                "پیش‌فرض تکمیل شد")
    found = re.match(r"call budget of (\d+)", text)
    if found:
        return (f"سهمیهٔ {int(found.group(1))} فراخوانی تمام شد — از قالب‌های "
                "پیش‌فرض تکمیل شد")
    if text.startswith("the API is rate limiting"):
        return "سرویس مدل محدودیت نرخ گرفت — از قالب‌های پیش‌فرض تکمیل شد"
    found = re.match(r"no usable map after (\d+) call\(s\): (.*)", text)
    if found:
        return (f"پس از {found.group(1)} فراخوانی نقشهٔ قابل‌استفاده نیامد: "
                f"{_short_call_error(found.group(2))}")
    found = re.match(r"quick gate failed with (\d+)", text)
    if found:
        return (f"دروازهٔ سریع با {found.group(1)} خطا شکست خورد — این طرح "
                "به اجرای استاندارد نیاز دارد")
    found = re.match(r"validation reports (\d+)", text)
    if found:
        return (f"اعتبارسنجی {found.group(1)} خطا گزارش کرد — نقشه ناقص "
                "تکمیل شد")
    found = re.match(r"(\d+) page\(s\) dropped - the quick cap is (\d+)",
                     text)
    if found:
        return (f"{found.group(1)} صفحه بیش از سقف بود و کنار گذاشته شد — "
                f"سقف حالت سریع {found.group(2)} صفحه است")
    return text


# The engines announce stages in English ("[6/10] mapping entities onto
# tables..."); the bubble and the stage bar speak Persian. Each numbered
# pipeline has its own fixed set of names, so each gets its own map keyed by
# the stage's index -- a map shared across pipelines is how a proposal's
# "answering all sections" once rendered as the blueprint's "طراحی معماری".
# An unknown label falls through to the raw text.
_STAGE_LABELS_FA = {
    # the standard blueprint: ten stages
    1: "خواندن پیش‌زمینهٔ پروژه",
    2: "طراحی معماری",
    3: "نام‌گذاری کلاس‌ها",
    4: "طراحی کلاس‌ها",
    5: "قرارداد متدها",
    6: "نگاشت موجودیت‌ها روی جدول‌ها",
    7: "صفحه‌ها",
    8: "اندپوینت‌ها",
    9: "موارد استفاده",
    10: "اعتبارسنجی و ترمیم",
}

# the quick blueprint: the four things the one-call map really does
_QUICK_BLUEPRINT_LABELS_FA = {
    1: "ترسیم نقشه با یک کال",
    2: "نگاشت موجودیت‌ها روی جدول‌ها",
    3: "دروازهٔ سریع نقشه",
    4: "اعتبارسنجی و ذخیرهٔ نقشه",
}

# the standard proposal: five stages
_STANDARD_PROPOSAL_LABELS_FA = {
    1: "ساخت بریف پروژه",
    2: "پاسخ‌دادن به همهٔ بخش‌ها",
    3: "دروازه‌های کیفی محلی",
    4: "بررسی تناقض میان بخش‌ها",
    5: "دور ترمیم",
}

# the quick proposal: the three things the one call really does
_QUICK_PROPOSAL_LABELS_FA = {
    1: "پیش‌نویس پروپوزال در یک کال",
    2: "اعمال پاسخ‌ها روی سند",
    3: "دروازه‌های محلی و ذخیره",
}


def _stage_reporter(job, total: int, labels: dict | None = None):
    """
    A `progress` callback that also drives the job's step counter.

    Without this the blueprint stage logs plenty but never calls `job.plan()`
    or `job.step()`, so the poll route -- which builds its bubble from `total`
    and `now` -- has nothing to show and renders the bare label "blueprint" for
    the fifteen minutes the stage takes. Every line still reaches the log; the
    numbered ones additionally move the counter, which is what the progress bar
    and the chat bubble read.

    `labels` translates the announced index into Persian. Every pipeline has
    its own map -- the standard blueprint's ten, the quick map's four, the
    proposals' five and three -- because the same index means different work
    in different pipelines.

    The counter only ever moves forward. A resumed run re-announces the
    earlier stages that still have leftover units -- the disk checkpoints are
    intact, but a counter that walks back reads as lost work, which is
    exactly what the owner reported on 5.13.0. The backward announcement
    keeps the bar where it was and says plainly what is happening instead.
    """
    job.plan(total)
    high = 0  # the highest stage this run has announced
    names = labels if labels is not None else _STAGE_LABELS_FA

    def report(message: str) -> None:
        nonlocal high
        job.log(message)
        found = _STAGE_LINE.search(str(message))
        if not found:
            return
        index, declared, label = found.groups()
        index = int(index)
        # The engine's own denominator wins: it knows how many stages it runs,
        # and hardcoding a second copy here is how the two drift apart.
        job.plan(int(declared) or total)
        if index >= high:
            high = index
            fa = names.get(index)
            job.at(index, fa or (label.strip().rstrip(".") or f"stage {index}"))
        else:
            job.at(high, f"تکمیل بخش‌های عقب‌ماندهٔ مرحلهٔ {index} از "
                         f"{declared} — بخش‌های انجام‌شده از دیسک پرش می‌خورند")

    return report


# How much revision history rides along in `description` and `notes`. Both
# are injected into later prompts (the brief, the repair pass), so an
# unbounded revision list made every future call pay for an ever-growing
# transcript of "change the colour" notes.
_MAX_NOTES = 10
_MAX_DESCRIPTION_CHARS = 4000


def _append_revision(data: dict, note: str) -> None:
    """Record one revision request, bounded: the newest notes and a
    description that cannot grow past the prompt budget."""
    note = note.strip()
    if not note:
        return
    notes = data.setdefault("notes", [])
    notes.append(note)
    del notes[:-_MAX_NOTES]
    description = (data.get("description", "") + " " + note).strip()
    data["description"] = description[-_MAX_DESCRIPTION_CHARS:]


# ══════════════════════════════════════════════════════════════════════
#  Summaries -- what a stage produced, small enough to read in a chat
# ══════════════════════════════════════════════════════════════════════
#
# Names and counts only. A proposal is fifty-odd answers and a blueprint is
# larger still; pasting either into the chat would bury the one question the
# user is being asked, which is whether to go on.

def _describe_proposal(proposal: dict) -> str:
    brief = proposal.get("project_brief") or {}
    audit = proposal.get("audit") or {}
    lines = [f"**{brief.get('project_name') or '—'}**",
             f"• {brief.get('project_type') or '—'}"
             f" · {brief.get('content_language') or '—'}"]
    one_liner = str(brief.get("one_liner") or "").strip()
    if one_liner:
        lines.append(f"• {one_liner[:200]}")
    for feature in (brief.get("core_features") or [])[:4]:
        lines.append(f"• {feature}")
    items = list(proposal_engine.iter_items(proposal)) \
        if "project_proposal" in proposal else []
    failed = sum(1 for _, item in items if item.get("sufficient") is False)
    if items and failed:
        lines.append(f"• {failed}/{len(items)} answers failed the "
                     "quality gates and were rewritten")
    status = audit.get("status")
    if status:
        clashes = len(audit.get("contradictions") or [])
        lines.append(f"• audit: {status}"
                     + (f", {clashes} contradictions" if clashes else ""))
    return "\n".join(lines)


def _describe_blueprint(blueprint: dict) -> str:
    tables = ((blueprint.get("data_model") or {}).get("tables")) or []
    screens = ((blueprint.get("ui") or {}).get("screens")) or []
    endpoints = ((blueprint.get("api") or {}).get("endpoints")) or []
    progress = blueprint.get("progress") or {}
    failed = len(progress.get("failed") or {})
    lines = [
        f"• {len(tables)} tables · {len(blueprint.get('classes') or [])} classes",
        f"• {len(endpoints)} endpoints · {len(screens)} screens",
        f"• {len(progress.get('completed') or [])} units built,"
        f" {progress.get('calls_used', 0)} calls",
    ]
    if failed:
        # Not hidden behind a green summary: an incomplete blueprint compiles
        # into a smaller program, and the user should know before approving it.
        lines.append(f"• ⚠ {failed} units did not finish")
    return "\n".join(lines)


def _describe_stuck(stuck: dict[str, str]) -> str:
    """
    One line per written-off unit: what it was and why it failed.

    The engine's reason strings are raw API errors ("429 ... rate limit",
    "design context was not a JSON object") -- rough but honest, and a real
    fix for a stuck stage starts with the user being able to see them instead
    of being told "usually it is the quota".
    """
    return "\n".join(
        f"  — {unit}: {reason if reason != 'unknown' else 'unknown reason'}"
        for unit, reason in stuck.items())


def _describe_program(program: dict) -> str:
    stats = program.get("stats") or {}
    lines = [
        f"• {stats.get('instructions', 0)} instructions"
        f" · {stats.get('files', 0)} files",
        f"• {stats.get('checks', 0)} verification passes",
        f"• ~{stats.get('est_tokens', 0):,} output tokens",
    ]
    gaps = program.get("gaps") or []
    if gaps:
        lines.append(f"• {len(gaps)} gaps the blueprint left open")
    return "\n".join(lines)


def _published(output_dir) -> list[dict]:
    """
    The pages a finished build put in the output directory.

    Read from the publish manifest rather than by walking the tree, so a file
    the user dropped in there themselves is not offered as something Lazarus
    built.
    """
    manifest = projects.read_json(
        Path(output_dir) / toolchain.PUBLISH_MANIFEST, default={}) or {}
    return [{"name": name} for name in (manifest.get("files") or [])
            if name.endswith(".html")]
