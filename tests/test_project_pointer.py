"""
Regression tests for MRT-05: the project pointer and the dispatch gate.

The audit probe: `set_current()` picked the fixed `.current.tmp` name for
every writer; two threads racing the replace died with
`FileNotFoundError: .current.tmp -> .current`. Worse, the busy check,
the project selection and the job registration were three separate
moments -- two simultaneous requests could both mutate the pointer and
the session before either job existed.
"""
import json
import threading
import time

from lazarus.modules import jobs, projects, session as S


class FakeConfig:
    def __init__(self, base):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": "", "model": "m"}}


def test_two_threads_race_the_pointer_without_errors(tmp_path):
    """The audit probe, verbatim: 2 writers x 50 set_current each."""
    config = FakeConfig(tmp_path)
    errs = []

    def writer(i):
        try:
            for _ in range(50):
                projects.set_current(config,
                                     projects.Project(tmp_path / f"p{i}"))
        except Exception as exc:  # noqa: BLE001
            errs.append(f"{type(exc).__name__}: {exc}")

    threads = [threading.Thread(target=writer, args=(i,)) for i in (1, 2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    assert errs == [], f"the pointer race produced: {errs[:2]}"
    slug = (tmp_path / "projects" / ".current").read_text("utf-8").strip()
    assert slug in ("p1", "p2"), slug
    assert list((tmp_path / "projects").glob(".current.tmp*")) == [], \
        "a predictable temp name survived the write"


def test_write_json_survives_concurrent_session_savers(tmp_path):
    path = tmp_path / "session.json"
    errs = []

    def saver(i):
        try:
            for n in range(30):
                projects.write_json(path, {"writer": i, "n": n})
        except Exception as exc:  # noqa: BLE001
            errs.append(f"{type(exc).__name__}: {exc}")

    threads = [threading.Thread(target=saver, args=(i,)) for i in (1, 2, 3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    assert errs == [], f"concurrent savers produced: {errs[:2]}"
    data = json.loads(path.read_text("utf-8"))
    assert data["writer"] in (1, 2, 3)
    assert list(tmp_path.glob("session.json.tmp*")) == []


def test_simultaneous_starts_produce_exactly_one_job(tmp_path, monkeypatch):
    """The critical section: both requests pass through handle() while a
    slow job is being registered -- the second must meet the busy state,
    not race it to the pointer."""
    config = FakeConfig(tmp_path)
    registry = jobs.Registry()
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    started, release = threading.Event(), threading.Event()

    def slow_build(description, **kw):
        started.set()
        release.wait(timeout=5)
        return {"project_brief": {"project_name": "X"}}

    monkeypatch.setattr(S.proposal_engine, "quick", slow_build)

    project = projects.get(config, "a shop")
    projects.set_current(config, project)
    outcomes = []
    barrier = threading.Barrier(2)

    def send():
        sess = S.Session(config, registry=registry)
        barrier.wait(timeout=5)
        outcomes.append(sess.handle("یک فروشگاه بساز"))

    threads = [threading.Thread(target=send) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    release.set()

    statuses = sorted(o["status"] for o in outcomes)
    assert statuses == ["chat", "working"] or statuses == ["working",
                                                           "working"], statuses
    # Exactly one description ever reached a job:
    assert started.wait(timeout=5)
    running = [j for j in registry._jobs.values()
               if j.state == jobs.RUNNING]
    assert len(running) == 1, "two jobs were registered for one description"
    busy_replies = [o for o in outcomes if o["status"] == S.WORKING
                    and "در حال اجراست" in o["response"]]
    assert len(busy_replies) <= 1
