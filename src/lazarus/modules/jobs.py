"""
Background jobs, so a build does not happen inside a request.

A full build is many model calls. Nothing survives being done inside
`POST /api/chat`: the browser gives up, and any proxy in front of the app gives
up sooner. So the request starts a thread and returns a job id, and the chat
page polls `GET /api/build/<job>` until the job reports it is finished.

The work function is handed a `Job` and talks back through it:

    def work(job):
        job.plan(81)
        for i, instruction in enumerate(program, 1):
            if job.stopping:
                return
            job.step(f"{instruction['op']} {instruction['target']}")
            ...
            job.log("wrote backend/app.py")

`stopping` is polled rather than enforced: a thread cannot be killed safely
mid-write, and the executor is writing files. It checks between instructions,
where stopping leaves the project consistent and resumable.
"""

from __future__ import annotations

import logging
import threading
import time
import traceback
import uuid

from ..engine import lib

# Enough log to show what happened, bounded so a long build cannot grow without
# limit in a process that stays up for weeks.
_LOG_LIMIT = 500

# Finished jobs are kept so a poll that arrives after the job ends still gets an
# answer instead of "unknown job", which the page would have to treat as an
# error. Only the most recent few: they hold their whole log.
_KEEP_FINISHED = 8

RUNNING = "running"
DONE = "done"
FAILED = "failed"
STOPPED = "stopped"

# WEBCLI-04: the protected log a failed job's traceback belongs to. The poll
# shows the job id; this entry, keyed by the same id, is where the frames are.
logger = logging.getLogger(__name__)


class Job:
    """One unit of background work and everything the poller wants to know."""

    def __init__(self, kind: str, label: str = ""):
        self.id = uuid.uuid4().hex[:12]
        self.kind = kind
        self.label = label
        self.state = RUNNING
        self.total = 0
        self.done = 0
        self.now = ""
        self.error = ""
        self.result = None
        self.started = time.time()
        self.finished = 0.0
        self._log: list[str] = []
        # Liveness during a long transport retry (rate limit, slow endpoint):
        # the note rides on `now` without touching the counters, and the
        # next step clears it. Without it a stage waiting out HTTP 429
        # backoffs reads as frozen -- the owner's report on 5.13.2.
        self._note = ""
        self._lock = threading.Lock()
        self._stop = threading.Event()
        # Set by `at()`. A job that numbers its own steps has already counted
        # the one it is on, so `_finish` must not add another.
        self._numbered = False

    # ===== written by the worker =====

    def plan(self, total: int) -> None:
        """Declare how many steps there are, once it is known."""
        with self._lock:
            self.total = int(total)

    def step(self, now: str) -> None:
        """Begin a step. Counts the previous one as finished."""
        with self._lock:
            if self.now:
                self.done += 1
            self.now = now
            self._note = ""

    def at(self, index: int, now: str) -> None:
        """
        Begin a *numbered* step, when the worker knows which one it is.

        `step()` counts, which suits the executor: it walks a list and every
        call is the next one. The blueprint does not work that way -- it
        announces "[3/10]", skips stages that are already done on a resume, and
        would have its counter drift the moment one is skipped. Here the worker
        states the number instead, and it only ever moves forward so a resumed
        run cannot appear to go backwards.

        `_numbered` records that this job counts its own steps, so finishing it
        does not add the extra one `step()` callers rely on.
        """
        with self._lock:
            self._numbered = True
            self.done = max(self.done, max(0, int(index)))
            self.now = now
            self._note = ""

    def log(self, line: str) -> None:
        with self._lock:
            self._log.append(str(line))
            if len(self._log) > _LOG_LIMIT:
                del self._log[:-_LOG_LIMIT]

    def retry_note(self, message: str) -> None:
        """
        Liveness while a model call waits out a transport retry.

        A rate-limited endpoint can hold one call for minutes between its
        attempts; with nothing on the line the stage reads as frozen. The
        note composes into the snapshot's `now` -- the bar keeps its step
        label and counter and gains a waiting marker -- and the next
        step()/at() clears it. It never moves `done`.
        """
        with self._lock:
            self._note = str(message)

    @property
    def stopping(self) -> bool:
        """True once someone asked the job to stop. Worker polls this."""
        return self._stop.is_set()

    # ===== read by the poller =====

    def snapshot(self) -> dict:
        """A plain dict for JSON. Never leaks the lock or the event."""
        with self._lock:
            now = self.now
            if self._note:
                now = f"{now} · {self._note}" if now else self._note
            return {
                "id": self.id,
                "kind": self.kind,
                "label": self.label,
                "state": self.state,
                "done": self.done,
                "total": self.total,
                "now": now,
                "error": self.error,
                "log": list(self._log),
                "elapsed": round((self.finished or time.time()) - self.started, 1),
            }

    # ===== lifecycle =====

    def request_stop(self) -> None:
        self._stop.set()

    def _finish(self, state: str, error: str = "") -> None:
        with self._lock:
            # A worker that returns without a failure has finished its last
            # step; counting it here is what makes a completed job read 81/81
            # rather than 80/81. A job driven by `at()` has already counted
            # that step itself, so adding one there would report 11/10.
            if state == DONE and self.now and not self._numbered:
                self.done += 1
            if state == DONE and self._numbered and self.total:
                # A stage the engine skipped on a resume is still done as far
                # as the bar is concerned: a finished job reads full, never
                # stuck at 8/10 because two stages had nothing left to do.
                self.done = self.total
            self.now = ""
            self.state = state
            self.error = error
            self.finished = time.time()


class Registry:
    """Every job this process has run, and the one running now."""

    def __init__(self):
        self._lock = threading.Lock()
        self._jobs: dict[str, Job] = {}
        self._order: list[str] = []
        self._active: Job | None = None

    # ── retry liveness ────────────────────────────────────────────────

    @staticmethod
    def _retry_listener(job: Job):
        """
        ask_ai's retry facts, spoken on the job's step line.

        The engine reports (kind, which try, of how many, wait seconds);
        the line speaks the user's language. Thread-local registration is
        what scopes it: the worker thread gets the note, every other
        thread's ask_ai stays untouched.
        """
        kinds = {
            "rate_limit": "محدودیت نرخ API",
            "server": "خطای سرور ارائه‌دهنده",
            "timeout": "پاسخ دیرهنگام",
            "network": "خطای شبکه",
            "empty": "پاسخ خالی مدل",
            "retry": "تلاش مجدد",
            "fallback": "سوییچ به ارائه‌دهندهٔ پشتیبان",
        }

        def on_retry(kind: str, try_no: int, total: int, wait: float) -> None:
            label = kinds.get(kind, kind)
            line = f"⏳ {label} — تلاش {try_no} از {total}"
            if wait > 0:
                line += f" · صبر {max(1, round(wait))} ثانیه"
            job.retry_note(line)
        return on_retry

    # ===== queries =====

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def finished(self) -> list[Job]:
        """
        Every job that has stopped, oldest first.

        The poll route records a finished job's reply the first time it
        collects it, so a browser that stopped polling -- a reload, a closed
        tab, a dropped connection -- left the reply unrecorded and the chat
        history missing a line that a stage really did produce. This lets a
        route sweep up those replies afterwards.

        Sweeping is also the one moment pruning has to happen: `start()` alone
        never runs when the process sits idle, so without a prune here the
        finished pool only ever grew in a long-lived process.
        """
        with self._lock:
            self._prune()
            return [self._jobs[jid] for jid in self._order
                    if self._jobs[jid].state != RUNNING]

    def active(self) -> Job | None:
        """The running job, or None. Clears itself once the thread is done."""
        with self._lock:
            if self._active is not None and self._active.state != RUNNING:
                self._active = None
            return self._active

    # ===== running =====

    def start(self, kind: str, work, *, label: str = "") -> Job:
        """
        Run `work(job)` on a thread and hand back the job.

        One at a time. Two concurrent builds would race over the same project
        directory and the same `program.json`, and the second would overwrite
        the first's progress with its own stale copy.
        """
        with self._lock:
            if self._active is not None and self._active.state == RUNNING:
                raise Busy(self._active)
            job = Job(kind, label)
            self._jobs[job.id] = job
            self._order.append(job.id)
            self._active = job
            self._prune()

        thread = threading.Thread(
            target=self._run, args=(job, work), name=f"lazarus-{kind}-{job.id}",
            daemon=True)
        thread.start()
        return job

    @staticmethod
    def _run(job: Job, work) -> None:
        lib.set_retry_listener(Registry._retry_listener(job))
        try:
            job.result = work(job)
        except Exception as exc:  # noqa: BLE001 -- a dead thread must report why
            # WEBCLI-04: the traceback belongs to protected logs only. It goes
            # to the in-memory job log (registry diagnostics; the poll no
            # longer ships it) and to the server log keyed by the job id --
            # the id is the correlation handle the browser's catalog message
            # shows, so whoever can read the log can match the frames. Raw
            # exception text stays in `job.error` for classification and log
            # matching; it never crosses to the page or the history.
            job.log("TRACEBACK\n" + traceback.format_exc())
            logger.error("job %s (%s) failed", job.id, job.kind, exc_info=exc)
            job._finish(FAILED, str(exc) or exc.__class__.__name__)
            return
        finally:
            # The thread is leaving; it must not carry this job's listener
            # into whatever runs on it next.
            lib.clear_retry_listener()
        job._finish(STOPPED if job.stopping else DONE)

    def _prune(self) -> None:
        """Drop the oldest finished jobs. Caller holds the lock."""
        finished = [jid for jid in self._order
                    if self._jobs[jid].state != RUNNING]
        for jid in finished[:-_KEEP_FINISHED] if len(finished) > _KEEP_FINISHED else []:
            self._jobs.pop(jid, None)
            self._order.remove(jid)


class Busy(RuntimeError):
    """Raised when a second job is started while one is still running."""

    def __init__(self, job: Job):
        super().__init__(f"a {job.kind} job is already running")
        self.job = job


# The app uses one registry. Tests make their own rather than sharing this.
registry = Registry()
