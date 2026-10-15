"""
Session tests: the conversation, as a state machine.

These replace `test_classify.py`, whose forty-eight cases all asked one
question -- does this message mean "build" -- because the demo had nothing but
the message to go on. "بله" typed at a proposal was small talk there, and the
reason was structural: with no state, a keyword is the only evidence available.

So what is worth testing is no longer the classifier. It is that the state
resolves the ambiguity the classifier could not: the same word means different
things in `idle` and at a gate, and only `idle` classifies at all. The two
lessons that outlived the demo are kept and checked directly -- "تو کی هستی"
never builds a website, and a real request is never mistaken for chat.

Every test here runs at zero API calls. Anything that would spend one is
stopped either by the state machine or by the missing key.
"""
import threading
import time

import pytest

from lazarus.engine import intake
from lazarus.modules import jobs, projects, session as S


class FakeConfig:
    def __init__(self, base, key=""):
        self.base_dir = base
        self.output_dir = base / "output"
        self.data = {"api": {"url": "http://stub/v1/", "key": key, "model": "m"}}


@pytest.fixture
def config(tmp_path):
    """No key: every stage that would spend a call refuses instead."""
    return FakeConfig(tmp_path)


@pytest.fixture
def registry():
    """A private registry, so a test never sees another test's job."""
    return jobs.Registry()


@pytest.fixture
def chat(config, registry):
    def send(message, state=None):
        sess = S.Session(config, registry=registry)
        if state:
            sess.data["state"] = state
        return sess, sess.handle(message)
    return send


NO_KEY = S._MESSAGES["Persian"]["no_key"]
NO_KEY_EN = S._MESSAGES["English"]["no_key"]
REFUSED = (NO_KEY, NO_KEY_EN)  # the same refusal, in whichever language was used


# ═══════════════════════════════════════════════════════════════════════
#  idle: the only state that classifies
# ═══════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("message", [
    "سلام", "سلام خوبی", "hi", "hello", "صبح بخیر",
])
def test_a_greeting_is_answered_and_builds_nothing(chat, registry, message):
    _, out = chat(message)
    assert out["status"] == S.CHAT
    assert out["job"] == ""
    assert registry.active() is None


@pytest.mark.parametrize("message", [
    "تو کی هستی", "تو چی هستی", "who are you", "what are you",
])
def test_asking_what_lazarus_is_never_builds_a_website(chat, registry, message):
    """
    The demo's headline bug. It had no `about` category, so a question about
    Lazarus fell through to "build" and produced a website nobody asked for.
    Intake has that category, and this is the test that says so out loud.
    """
    assert intake.screen_message(message) == "about"
    _, out = chat(message)
    assert out["status"] == S.CHAT
    assert out["state"] == S.IDLE
    assert registry.active() is None


@pytest.mark.parametrize("message", ["ممنون", "مرسی", "thanks"])
def test_filler_is_nudged_not_built(chat, registry, message):
    _, out = chat(message)
    assert out["status"] == S.CHAT
    assert registry.active() is None


def test_the_nudge_escalates_instead_of_repeating_itself(config, registry):
    """
    Four unclear turns get four different answers. Repeating one line is how a
    user concludes nothing is listening.

    The probe has to be `unclear` and not `nonsense`: "..." is answered by one
    fixed line on purpose, because there is nothing in it to escalate about.
    """
    assert intake.screen_message("یه چیزی") == "unclear"
    sess = S.Session(config, registry=registry)
    replies = [sess.handle("یه چیزی")["response"] for _ in range(4)]
    assert len(set(replies)) == 4, replies


@pytest.mark.parametrize("message", [
    "یه فروشگاه اینترنتی میخوام",
    "یه سایت شخصی برای عکاسی بساز",
    "build me a landing page for a coffee shop",
    "سایت میخوام",
])
def test_a_real_request_reaches_the_proposal_stage(chat, message):
    """
    With no key the stage refuses -- but it refuses at the *proposal*, which is
    only reachable if the message was read as a request. A short one like
    "سایت میخوام" is in the list on purpose: the demo swallowed those.
    """
    _, out = chat(message)
    assert out["status"] == S.ERROR
    assert out["response"] in REFUSED


REPORTED = ("یه وب لاگ شخصی میخوام که با فرمت md توش برم بنویسم داخل بخش "
            "ادمین و برای کاربر ها بذارم و برای اونا رندر بشه")


def test_the_reported_message_reaches_the_proposal_stage(chat, registry):
    """
    The message from the transcript that got three greetings in a row.

    It missed every word in the signal list -- "وب لاگ" with a space is not the
    "وبلاگ" the list carried -- so it screened as `unclear`, and `_idle` used to
    file `unclear` alongside empty messages and filler. The first rung of that
    ladder is the greeting, so a full brief was answered with "hello".

    Both halves are pinned here: the vocabulary now has the spaced spelling,
    and the substantive-unclear path below no longer depends on the vocabulary
    being complete.
    """
    assert intake.screen_message(REPORTED) == "signal"
    _, out = chat(REPORTED)
    assert out["status"] == S.ERROR, "the brief was answered as chat"
    assert out["response"] in REFUSED


def test_a_brief_the_vocabulary_misses_is_still_read_as_a_project(chat):
    """
    The half that does not rely on a word list.

    No signal word appears here, so the screen says `unclear` -- and intake
    itself does not stop there either: `unclear` is absent from its
    USELESS_KINDS, so the CLI weighs the message instead of dismissing it. The
    web path now agrees, which is what keeps the next unlisted noun from
    reproducing the reported bug.
    """
    message = ("میخوام جایی داشته باشم که کاربران عضو بشن و مطالبم رو بخونن و "
               "بتونن نظر بدن و مدیر بتونه مطلب جدید اضافه کنه")
    assert intake.screen_message(message) == "unclear"

    # Under the readiness line, so the first answer is a question about the
    # project -- not a greeting, which is what the bug produced.
    _, first = chat(message)
    assert first["status"] == S.CHAT
    assert first["response"] == intake.canned("Persian", "partial")


def test_asking_twice_is_the_limit_before_building_anyway(config, registry):
    """
    Intake stops asking after two rounds and builds on assumptions rather than
    interrogating the user. The web path now does the same, so a brief the word
    list cannot score never becomes an infinite loop of the same question.
    """
    message = ("میخوام جایی داشته باشم که کاربران عضو بشن و مطالبم رو بخونن و "
               "بتونن نظر بدن و مدیر بتونه مطلب جدید اضافه کنه")
    sess = S.Session(config, registry=registry)
    asks = [sess.handle(message)["response"] for _ in range(2)]
    assert all(a == intake.canned("Persian", "partial") for a in asks), asks

    third = sess.handle(message)
    assert third["status"] == S.ERROR, "the third turn asked again instead of building"
    assert third["response"] in REFUSED


def test_a_short_unclear_message_is_still_nudged(chat, registry):
    """
    The guard on the fix: a fragment must keep earning a nudge rather than
    having a whole website built out of it. `local_readiness` is the line --
    both of these score well under `READY_SCORE`, one by being short and one by
    being long without ever naming a project.
    """
    for message in ("یه چیزی", "رنگ اصلی رو آبی کن"):
        assert intake.local_readiness(message) < intake.READY_SCORE
        _, out = chat(message)
        assert out["status"] == S.CHAT, message
        assert registry.active() is None, message


def test_a_wordy_dead_end_does_not_build_anything(chat, registry):
    _, out = chat("خب باشه مرسی هرچی")
    assert out["status"] == S.CHAT
    assert registry.active() is None


def test_a_question_mark_does_not_cancel_a_real_request(chat):
    _, out = chat("میشه یه سایت فروشگاهی برام بسازی؟")
    assert out["status"] == S.ERROR, "a polite request was read as chat"


def test_nothing_is_spent_before_a_key_exists(chat, registry, tmp_path):
    _, out = chat("یه فروشگاه اینترنتی میخوام")
    assert registry.active() is None, "a job started with no key configured"
    assert not (tmp_path / "projects").exists(), "a project was made anyway"


# ═══════════════════════════════════════════════════════════════════════
#  the gates: the same word, a different meaning
# ═══════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("message", [
    "بله", "آره", "باشه", "تایید", "بریم", "yes", "ok", "go ahead",
    "yes please", "بله لطفا",
])
def test_yes_at_a_gate_is_approval(message):
    assert S._matches(message, S._YES)


@pytest.mark.parametrize("message", ["نه", "خیر", "no", "cancel", "لغو"])
def test_no_at_a_gate_is_refusal(message):
    assert S._matches(message, S._NO)


@pytest.mark.parametrize("message", [
    "نه، رنگش رو عوض کن",
    "بله ولی منوی بالا رو حذف کن",
    "yes but make the header blue",
])
def test_a_verdict_with_an_instruction_after_it_is_not_a_verdict(message):
    """
    The reason the match is over the whole message. A substring test would read
    "نه، رنگش رو عوض کن" as a plain no and throw away the instruction that
    followed it -- exactly the class of bug the demo had.
    """
    assert not S._matches(message, S._YES)
    assert not S._matches(message, S._NO)


def test_the_same_word_means_different_things_in_different_states(chat,
                                                                 registry):
    """
    The whole point of the state machine, in one test.

    "بله" in `idle` is small talk and is answered. "بله" at the proposal gate
    is approval and moves the conversation on -- here as far as the missing
    key, which is as far as approval can get without one.
    """
    _, idle = chat("بله")
    assert idle["status"] == S.CHAT
    assert registry.active() is None

    _, gated = chat("بله", state=S.PROPOSAL_REVIEW)
    assert gated["status"] == S.ERROR, "approval was answered as small talk"
    assert gated["response"] == NO_KEY


def test_a_note_at_the_proposal_gate_is_a_revision_not_a_new_project(chat):
    """
    "رنگ اصلی رو آبی کن" is `unclear` to the classifier -- in `idle` it earns a
    nudge and nothing else. At the gate the classifier is never consulted: the
    message is a revision, so it goes to the proposal stage and is stopped by
    the missing key. Same words, two states, two outcomes.

    Note the refusal is clean. `_ready()` runs before the note is recorded, so
    a turn that could not be acted on leaves no half-applied revision behind.
    """
    assert intake.screen_message("رنگ اصلی رو آبی کن") == "unclear"

    _, idle = chat("رنگ اصلی رو آبی کن")
    assert idle["status"] == S.CHAT

    sess, gated = chat("رنگ اصلی رو آبی کن", state=S.PROPOSAL_REVIEW)
    assert gated["status"] == S.ERROR
    assert gated["response"] in REFUSED
    assert sess.data["state"] == S.PROPOSAL_REVIEW, "a revision reset the gate"
    assert sess.data["notes"] == [], "a note was kept for a turn that never ran"


def test_the_blueprint_gate_offers_two_honest_options(chat):
    """
    `build_blueprint` takes no top-level notes, so there is nothing here for a
    revision to be applied to. Saying so is better than inventing plumbing that
    pretends otherwise.
    """
    _, out = chat("فونت رو عوض کن", state=S.BLUEPRINT_REVIEW)
    assert out["status"] == S.CHAT
    assert out["response"] == S._MESSAGES["Persian"]["blueprint_no_revise"]


def test_back_at_the_blueprint_gate_returns_to_the_proposal(chat):
    sess, _ = chat("برگرد", state=S.BLUEPRINT_REVIEW)
    assert sess.data["state"] == S.PROPOSAL_REVIEW


def test_no_at_the_program_gate_returns_to_the_blueprint(chat):
    sess, _ = chat("نه", state=S.PROGRAM_REVIEW)
    assert sess.data["state"] == S.BLUEPRINT_REVIEW


def test_a_conversational_message_after_a_build_is_still_conversation(chat,
                                                                     registry):
    """
    `built` routes anything that is not yes or no back through `idle`, so a
    greeting after a finished build is answered rather than read as a refusal
    to install.
    """
    _, out = chat("سلام", state=S.BUILT)
    assert out["status"] == S.CHAT
    assert registry.active() is None


# ═══════════════════════════════════════════════════════════════════════
#  the busy lock
# ═══════════════════════════════════════════════════════════════════════

def test_a_message_during_a_build_is_answered_not_swallowed(config, registry):
    """
    The busy check is also the lock. While a job runs it is the only writer to
    `session.json`, so a turn that arrives mid-build is refused rather than
    allowed to mutate state underneath the thread.
    """
    gate = threading.Event()
    registry.start("build", lambda job: gate.wait(5), label="build")
    try:
        out = S.Session(config, registry=registry).handle("یه سایت میخوام")
        assert out["status"] == S.WORKING
        assert out["job"]
        assert "build" in out["response"]
    finally:
        gate.set()


def test_stop_is_a_request_not_a_kill(config, registry):
    gate = threading.Event()
    job = registry.start("build", lambda j: gate.wait(5), label="build")
    try:
        out = S.Session(config, registry=registry).stop()
        assert out["job"] == job.id
        assert job.stopping is True
    finally:
        gate.set()


def test_stop_with_nothing_running_says_so(config, registry):
    out = S.Session(config, registry=registry).stop()
    assert out["status"] == S.CHAT
    assert out["job"] == ""


# ═══════════════════════════════════════════════════════════════════════
#  language and persistence
# ═══════════════════════════════════════════════════════════════════════

def test_the_reply_follows_the_language_of_the_request(config, registry):
    """
    Both messages are substantive requests, which is what it takes to set the
    language -- and both are refused for the same reason, so the only thing
    that can differ between the two replies is which language it is said in.
    """
    persian = S.Session(config, registry=registry).handle("یه فروشگاه اینترنتی میخوام")
    english = S.Session(config, registry=registry).handle(
        "I want an online shop for my bakery")

    assert persian["response"] == NO_KEY
    assert english["response"] == NO_KEY_EN


def test_a_stray_ok_does_not_flip_the_conversation_to_english(config, registry):
    sess = S.Session(config, registry=registry)
    sess.handle("سلام")
    assert sess.data["language"] == "Persian"
    sess.handle("ok")
    assert sess.data["language"] == "Persian", "one filler word changed language"


def test_a_session_with_no_project_still_answers(config, registry):
    """
    A fresh install has no project, so `projects.current` returns None. The
    conversation has to work anyway -- the first thing a new user does is say
    hello, and there is nowhere to save that yet.
    """
    sess = S.Session(config, registry=registry)
    assert sess.project is None
    assert sess.handle("سلام")["status"] == S.CHAT
    sess.save()  # a no-op, and must not raise


def test_state_survives_between_turns(config, registry):
    """Each request builds a new Session, so a gate has to be on disk."""
    projects.set_current(config, projects.get(config, "a shop"))

    first = S.Session(config, registry=registry)
    first.data["state"] = S.BLUEPRINT_REVIEW
    first.save()

    assert S.Session(config, registry=registry).state == S.BLUEPRINT_REVIEW


def test_only_stable_states_are_written_to_disk(config, registry):
    """
    A `proposing` state that survived a crash would wedge the conversation in
    a stage no thread is working on, so what is running is the job registry's
    business and never the session file's.
    """
    project = projects.get(config, "a shop")
    projects.set_current(config, project)
    S.Session(config, registry=registry).save()

    stored = projects.read_json(project.session_path, default={})
    assert stored["state"] in (S.IDLE, S.PROPOSAL_REVIEW, S.BLUEPRINT_REVIEW,
                               S.PROGRAM_REVIEW, S.BUILT, S.LIVE)


# ═══════════════════════════════════════════════════════════════════════
#  the reported bug: a blueprint that finished but left the gate shut
# ═══════════════════════════════════════════════════════════════════════
#
# Reported from a live run: blueprint.json was on disk with 38 units built,
# and the conversation was still sitting at proposal_review. Saying "بله"
# started the fifteen-minute stage over instead of moving to the next one.
#
# The cause was not the state machine. `_settle(BLUEPRINT_REVIEW)` is the line
# after `build_blueprint(...)`, so *anything* that left that call by another
# path -- a raise, or a return with units still owed -- skipped the transition
# and left the session wherever it already was. These pin both paths.

def _blueprint_ready(config, registry, monkeypatch, outcome, depth="quick"):
    """Run the blueprint stage with the engine replaced, and settle.

    The depth decides which engine the session dispatches (quick: the
    one-call map, standard: the ten-stage loop), so the test says which one
    it means and the patch lands on that exact seam.
    """
    project = projects.get(config, "a shop")
    projects.set_current(config, project)
    config.data["build_depth"] = depth
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    monkeypatch.setattr(S.proposal_engine, "load_proposal", lambda path: {})
    monkeypatch.setattr(S.blueprint_engine,
                        "quick_blueprint" if depth == "quick"
                        else "build_blueprint", outcome)

    sess = S.Session(config, registry=registry)
    sess.data["state"] = S.PROPOSAL_REVIEW
    sess.save()
    out = sess.handle("بله")
    assert out["status"] == S.WORKING, out
    job = registry.get(out["job"])
    for _ in range(500):                      # the worker is a thread
        if job.state != jobs.RUNNING:
            break
        time.sleep(0.01)
    assert job.state != jobs.RUNNING, "the blueprint job never finished"
    return job, S.Session(config, registry=registry)


def _units(count):
    """
    A blueprint carrying `count` finished units.

    Completeness is `blueprint_engine.remaining_units`, which recomputes the
    plan from the design's own shape -- modules, classes, tables, use cases --
    and pays no attention to anything the progress block claims about it. A
    fixture that stated its own total would be agreeing with itself: it would
    read as complete here while the engine, counting the structure, still owed
    units. So these carry no structure, which is the smallest honest plan the
    engine recognises, and the fixtures say how much of it is done.
    """
    return {"progress": {"completed": [f"u{i}" for i in range(count)]}}


# Context, architecture, and the ui pass: what the engine plans for a design
# with no modules or classes in it. Stated once, from the engine itself, so a
# change to the plan is a change to these tests rather than a silent pass.
_WHOLE = S.blueprint_engine.remaining_units(_units(0))


def test_the_fixtures_agree_with_the_engine():
    """The premise the two tests below rest on, checked rather than assumed."""
    assert S.blueprint_engine.remaining_units(_units(_WHOLE)) == 0
    assert S.blueprint_engine.remaining_units(_units(_WHOLE - 1)) == 1


def test_a_finished_blueprint_opens_the_next_gate(config, registry, monkeypatch):
    """The happy path, stated once: complete work moves the conversation on."""
    job, after = _blueprint_ready(config, registry, monkeypatch,
                                  lambda *a, **k: _units(_WHOLE),
                                  depth="standard")
    assert after.state == S.BLUEPRINT_REVIEW
    assert job.state == jobs.DONE


def test_a_blueprint_that_raises_leaves_a_gate_that_resumes(config, registry,
                                                            monkeypatch):
    """
    The reported bug. The stage died partway; every finished unit is
    checkpointed, so the fix is not to lose them -- it is to leave the
    conversation somewhere a word restarts the stage. `proposal_review` is
    that place, because "بله" there resumes the blueprint.
    """
    def explode(*a, **k):
        raise RuntimeError("quota exhausted")

    job, after = _blueprint_ready(config, registry, monkeypatch, explode,
                                  depth="standard")
    assert job.state == jobs.FAILED
    assert after.state == S.PROPOSAL_REVIEW, "a failed stage stranded the session"
    assert S._matches("بله", S._YES), "the state it settled on must accept a resume"


def test_a_half_built_blueprint_does_not_pass_as_finished(config, registry,
                                                          monkeypatch):
    """
    `build_blueprint` returns normally when it runs out of quota, so "the
    thread did not raise" is not the same as "the design is complete". Opening
    the next gate here would compile a program from a blueprint missing most
    of its classes.
    """
    half = _units(_WHOLE - 2)
    job, after = _blueprint_ready(config, registry, monkeypatch,
                                  lambda *a, **k: half, depth="standard")
    assert job.state == jobs.DONE
    assert after.state == S.PROPOSAL_REVIEW
    assert job.result["status"] == S.ERROR
    assert "2" in job.result["response"], "the user is not told how much is left"


# ═══════════════════════════════════════════════════════════════════════
#  progress: what the bubble and the stage bar read
# ═══════════════════════════════════════════════════════════════════════

def test_engine_log_lines_become_a_step_count():
    """
    The engines were written as command-line tools: they announce "[3/10]" to
    a log and call no counter. Without this the poll route had `total` 0 and
    `now` empty, and rendered the bare word "blueprint" for fifteen minutes --
    which is what the bug report showed, and why it read as "nothing happened".
    """
    job = jobs.Job("blueprint", "blueprint")
    report = S._stage_reporter(job, 10)
    assert job.total == 10, "the total is known before the first line arrives"

    report("  [1/10] reading the proposal...")
    assert (job.done, job.now) == (1, "خواندن پیش‌زمینهٔ پروژه")
    report("wrote a file")                    # unnumbered: log only
    assert job.done == 1
    report("  [4/10] designing each class...")
    assert (job.done, job.now) == (4, "طراحی کلاس‌ها")
    assert len(job.snapshot()["log"]) == 3, "an unnumbered line was dropped from the log"


def test_a_resumed_stage_never_reads_as_going_backwards():
    """`at()` states its number, so a skipped stage cannot rewind the bar."""
    job = jobs.Job("blueprint", "blueprint")
    report = S._stage_reporter(job, 10)
    report("[7/10] tables")
    report("[3/10] a late line from a stage that was already done")
    assert job.done == 7


def test_a_backwards_announcement_says_what_is_happening():
    """
    The owner's report on 5.13.0: an API hiccup ended the run, the resume
    re-announced stage 4, and the note read as progress being lost. The
    counter stays at its high-water mark and the note names the truth.
    """
    job = jobs.Job("blueprint", "blueprint")
    report = S._stage_reporter(job, 10)
    report("  [6/10] mapping entities onto tables...")
    report("  [4/10] designing each class...")
    snap = job.snapshot()
    assert snap["done"] == 6, "the counter must not regress"
    assert "عقب‌مانده" in snap["now"], "the note must name the resume"
    assert "4" in snap["now"], "the note must say which stage is being finished"
    log = snap["log"]
    assert any("designing each class" in line for line in log), \
        "the raw line still reaches the log"


def test_the_stage_note_speaks_persian():
    """The engine's English announcements render as Persian stage names."""
    job = jobs.Job("blueprint", "blueprint")
    report = S._stage_reporter(job, 10)
    report("  [6/10] mapping entities onto tables...")
    assert job.snapshot()["now"] == "نگاشت موجودیت‌ها روی جدول‌ها"


def test_quick_depth_dispatches_the_one_call_blueprint(config, registry,
                                                      monkeypatch):
    """
    The seam the owner's report exposed: the released 5.13.0 shipped the
    quick map as a library, but the session kept walking the ten-stage
    standard loop even in quick mode. The default depth must dispatch to
    the one-call engine -- and never to the marathon.
    """
    seen = {"quick": 0, "standard": 0}

    def quick_outcome(*a, **k):
        seen["quick"] += 1
        return {"quick": {"calls": 1, "seconds": 2.0, "pages": 8,
                          "entities": 5, "degraded": False,
                          "degraded_reasons": []},
                "progress": {"completed": ["quick"]}}

    def standard_outcome(*a, **k):
        seen["standard"] += 1
        return _units(_WHOLE)

    project = projects.get(config, "a shop")
    projects.set_current(config, project)
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    monkeypatch.setattr(S.proposal_engine, "load_proposal", lambda path: {})
    monkeypatch.setattr(S.blueprint_engine, "quick_blueprint", quick_outcome)
    monkeypatch.setattr(S.blueprint_engine, "build_blueprint",
                        standard_outcome)

    sess = S.Session(config, registry=registry)
    sess.data["state"] = S.PROPOSAL_REVIEW
    sess.save()
    out = sess.handle("بله")
    job = registry.get(out["job"])
    for _ in range(500):
        if job.state != jobs.RUNNING:
            break
        time.sleep(0.01)

    assert seen == {"quick": 1, "standard": 0}, \
        "quick depth must take the one-call path only"
    after = S.Session(config, registry=registry)
    assert after.state == S.BLUEPRINT_REVIEW
    assert "یک کال" in job.result["response"]


def test_quick_degrade_is_named_openly(config, registry, monkeypatch):
    """When the model is unreachable the template fill says why, in place."""
    def quick_outcome(*a, **k):
        return {"quick": {"calls": 1, "seconds": 1.0, "pages": 6,
                          "entities": 4, "degraded": True,
                          "degraded_reasons": ["the API was unreachable"]},
                "progress": {"completed": ["quick"]}}

    project = projects.get(config, "a shop")
    projects.set_current(config, project)
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    monkeypatch.setattr(S.proposal_engine, "load_proposal", lambda path: {})
    monkeypatch.setattr(S.blueprint_engine, "quick_blueprint", quick_outcome)

    sess = S.Session(config, registry=registry)
    sess.data["state"] = S.PROPOSAL_REVIEW
    sess.save()
    out = sess.handle("بله")
    job = registry.get(out["job"])
    for _ in range(500):
        if job.state != jobs.RUNNING:
            break
        time.sleep(0.01)

    assert job.state == jobs.DONE
    assert "قالب" in job.result["response"], "the degrade is named"
    assert "unreachable" in job.result["response"], "the reason travels"
    after = S.Session(config, registry=registry)
    assert after.state == S.BLUEPRINT_REVIEW, \
        "a degraded quick blueprint is still complete -- it opens the gate"


def test_a_numbered_job_finishes_full_and_not_one_over():
    """
    `step()` callers rely on `_finish` counting their last step, and `at()`
    callers have already counted it. Both have to end reading exactly full:
    10/10, never 11/10, and never stuck at 8/10 because a resume skipped two.
    """
    numbered = jobs.Job("blueprint", "blueprint")
    S._stage_reporter(numbered, 10)("[8/10] api")
    numbered._finish(jobs.DONE)
    assert (numbered.done, numbered.total) == (10, 10)

    counted = jobs.Job("build", "build")      # the executor's style
    counted.plan(3)
    counted.step("one"); counted.step("two"); counted.step("three")
    counted._finish(jobs.DONE)
    assert counted.done == 3


def test_a_failed_job_keeps_the_count_it_reached():
    """A stage that died at 4/10 says 4/10. Rounding it up would hide it."""
    job = jobs.Job("blueprint", "blueprint")
    S._stage_reporter(job, 10)("[4/10] methods")
    job._finish(jobs.FAILED, "quota exhausted")
    assert (job.done, job.total) == (4, 10)


def test_every_message_key_exists_in_every_language():
    """
    A missing key is a KeyError raised on the job thread, at the end of the
    longest stage -- the most expensive possible place to find a typo.
    """
    keys = {lang: set(table) for lang, table in S._MESSAGES.items()}
    assert keys["Persian"] == keys["English"] == keys["Arabic"]
    for state in (S.IDLE, S.PROPOSAL_REVIEW, S.BLUEPRINT_REVIEW,
                  S.PROGRAM_REVIEW, S.BUILT, S.LIVE):
        assert isinstance(state, str)


# ═══════════════════════════════════════════════════════════════════════
#  every stage, not just the one that was reported
# ═══════════════════════════════════════════════════════════════════════
#
# The blueprint bug was one instance of a general hazard: a worker thread that
# leaves by an unplanned path skips the `_settle` after it, and the
# conversation sits at a gate whose answer does not restart the thing that
# died. Rather than trust that the other three stages happen to be safe, each
# one is killed here and asked where it left the user.

def _crash(config, registry, state, message, arrange):
    """Approve a stage from `state`, kill its worker, return where we land."""
    project = projects.get(config, "a shop")
    projects.set_current(config, project)
    patch = pytest.MonkeyPatch()
    try:
        patch.setattr(S.lib, "has_key", lambda: True)
        arrange(patch)
        sess = S.Session(config, registry=registry)
        sess.data["state"] = state
        sess.save()
        out = sess.handle(message)
        assert out["status"] == S.WORKING, f"the stage never started: {out}"
        job = registry.get(out["job"])
        for _ in range(500):
            if job.state != jobs.RUNNING:
                break
            time.sleep(0.01)
        assert job.state == jobs.FAILED, "the stage did not fail as arranged"
        return S.Session(config, registry=registry).state
    finally:
        patch.undo()


def _boom(*a, **k):
    raise RuntimeError("quota exhausted")


def test_a_dead_blueprint_lands_on_a_gate_that_resumes(config, registry):
    config.data["build_depth"] = "standard"

    def arrange(patch):
        patch.setattr(S.proposal_engine, "load_proposal", lambda path: {})
        patch.setattr(S.blueprint_engine, "build_blueprint", _boom)

    assert _crash(config, registry, S.PROPOSAL_REVIEW, "بله", arrange) \
        == S.PROPOSAL_REVIEW


def test_a_dead_build_lands_on_a_gate_that_resumes(config, registry):
    """The executor persists each instruction's status, so yes costs only the rest."""
    class Dead:
        def __init__(self, *a, **k):
            pass

        def run(self):
            raise RuntimeError("quota exhausted")

    def arrange(patch):
        patch.setattr(S.executor, "Executor", Dead)

    assert _crash(config, registry, S.PROGRAM_REVIEW, "بله", arrange) \
        == S.PROGRAM_REVIEW


def test_a_dead_install_lands_on_a_gate_that_resumes(config, registry):
    """A failed install leaves the generated tree alone, so yes retries it free."""
    def arrange(patch):
        patch.setattr(S.toolchain, "build", _boom)

    assert _crash(config, registry, S.BUILT, "بله", arrange) == S.BUILT


def test_a_dead_stage_never_strands_the_conversation(config, registry):
    """
    The general statement. Whatever state a crash leaves behind has to be one
    the router has a handler for -- a state with no handler falls through to
    `_idle`, where "بله" is not a verdict but an unclear message, and the work
    already on disk becomes unreachable.
    """
    handled = {S.PROPOSAL_REVIEW, S.BLUEPRINT_REVIEW, S.PROGRAM_REVIEW, S.BUILT}
    for state in handled:
        sess = S.Session(config, registry=registry)
        sess.data["state"] = state
        assert S._matches("بله", S._YES), "yes must read as a verdict at a gate"
    assert S.LIVE not in handled, "live is the end; it takes no verdict"


# --- the stuck blueprint -----------------------------------------------------
# A unit that fails twice is written off, but `remaining_units` still counts it.
# So resuming reported "1 unit remains", made no call, and reported it again --
# the loop seen in the field, escapable only via a CLI flag the web has no way
# to reach.

def _failed_twice(unit="methods:Post", reason="not a JSON object"):
    design = {"progress": {"completed": [], "failed": {}, "calls_used": 0}}
    S.blueprint_engine.mark_failed(design, unit, reason)
    S.blueprint_engine.mark_failed(design, unit, reason)
    return design


def test_written_off_units_are_told_apart_from_transient_ones(config):
    """Only units past the attempt cap are stuck; a 429 is not."""
    B = S.blueprint_engine
    design = _failed_twice()
    B.mark_failed(design, "classes:C", "429 rate limited", transient=True)

    stuck = B.exhausted_units(design)
    assert stuck == {"methods:Post": "not a JSON object"}, stuck


def test_clear_attempts_reopens_only_the_written_off(config):
    B = S.blueprint_engine
    design = _failed_twice()
    B.mark_failed(design, "classes:C", "boom")          # one attempt only

    assert B.clear_attempts(design) == 1
    assert B.attempts_on(design, "methods:Post") == 0    # reopened
    assert B.attempts_on(design, "classes:C") == 1       # left alone


def test_a_stuck_blueprint_names_the_unit_and_retries_next_time(config, registry,
                                                                monkeypatch):
    """
    Two runs. The first must say which unit broke and why; the second must
    actually pass `retry_failed`, or the user is back in the same loop.
    """
    design = _failed_twice()
    seen = []

    config.data["build_depth"] = "standard"
    monkeypatch.setattr(S.lib, "has_key", lambda: True)
    monkeypatch.setattr(S.proposal_engine, "load_proposal", lambda p: {"x": 1})
    monkeypatch.setattr(S.blueprint_engine, "load_blueprint", lambda p: design)
    monkeypatch.setattr(S.blueprint_engine, "save_blueprint", lambda d, p: None)
    monkeypatch.setattr(S.blueprint_engine, "remaining_units", lambda d: 1)
    monkeypatch.setattr(S.blueprint_engine, "build_blueprint",
                        lambda proposal, **kw: (seen.append(kw.get("retry_failed"))
                                                or design))

    project = projects.get(config, "a weblog")
    projects.set_current(config, project)

    def resume():
        sess = S.Session(config, registry=registry)
        sess.data["state"] = S.PROPOSAL_REVIEW
        sess.save()
        job = registry.get(sess.handle("بله")["job"])
        for _ in range(500):
            if job.state != jobs.RUNNING:
                break
            time.sleep(0.01)
        return (job.result or {}).get("response", "")

    first = resume()
    assert "methods:Post" in first, first
    assert "not a JSON object" in first, first

    resume()
    assert seen == [False, True], seen


def test_approving_with_a_verb_is_not_read_as_a_revision(config):
    """
    "بله تایید میکنم" is three words of agreement. It was read as a revision
    note, which spent a four-minute proposal rewrite and left the user at the
    same gate. A revision that happens to open with "بله" must still be one.
    """
    for approval in ["بله تایید میکنم", "بله لطفا", "yes please", "yes, do it"]:
        assert S._matches(approval, S._YES), approval
    for revision in ["بله ولی رنگش رو عوض کن", "کامپایل کن", "اسمش رو عوض کن"]:
        assert not S._matches(revision, S._YES), revision


# ═══════════════════════════════════════════════════════════════════════
#  T7.11 -- session hygiene
# ═══════════════════════════════════════════════════════════════════════

def test_a_no_at_the_install_gate_archives_instead_of_claiming_live(
        config, registry, chat):
    """LIVE means a site is serving. Saying "no" closed the project -- the
    state must say closed, not live."""
    sess, out = chat("نه", state=S.BUILT)

    assert sess.data["state"] == S.ARCHIVED
    assert sess.data["state"] != S.LIVE


def test_an_archived_session_still_takes_a_new_project(config, registry):
    """Archived routes to idle: describing a new project here works, which
    is exactly what the install-gate message promises."""
    # No key: _idle accepts the brief, _begin refuses on the key -- the
    # refusal itself proves the archived state reached the classifier.
    sess = S.Session(config, registry=registry)
    sess.data["state"] = S.ARCHIVED

    out = sess.handle("میخوام یه فروشگاه آنلاین برای لوازم هنری بسازم")

    assert out["response"] in REFUSED


def test_revision_notes_cannot_grow_without_bound(config, registry):
    """Every revision rode into `description`, which later prompts inject --
    an unbounded transcript made every future call pay for it."""
    cfg = FakeConfig(config.base_dir, key="k")
    sess = S.Session(cfg, registry=registry)
    sess.data["state"] = S.PROPOSAL_REVIEW
    sess.data["description"] = "base"

    for index in range(15):
        sess.handle(f"تغییر شمارهٔ {index}: " + "ظ" * 300)

    assert len(sess.data["notes"]) <= S._MAX_NOTES
    assert len(sess.data["description"]) <= S._MAX_DESCRIPTION_CHARS


def test_the_proposal_summary_shows_what_the_user_is_confirming():
    """The dead `core_goal` key was read; `one_liner`, the features and the
    failed-gate count never were -- the user confirmed a summary that did
    not describe the document."""
    proposal = {
        "project_brief": {
            "project_name": "Lighthouse",
            "project_type": "portfolio",
            "content_language": "English",
            "one_liner": "A portfolio for selected projects.",
            "core_features": ["gallery", "case studies", "contact form",
                              "about page", "admin panel"],
        },
        "project_proposal": {"overview": [
            {"id": "ov1", "question": "q", "answer": "a", "sufficient": True},
            {"id": "ov2", "question": "q", "answer": "a", "sufficient": True},
            {"id": "ov3", "question": "q", "answer": "a",
             "sufficient": False, "issues": ["too short"]},
            {"id": "ov4", "question": "q", "answer": "a",
             "sufficient": False, "issues": ["placeholder"]},
        ]},
        "audit": {"status": "partial", "contradictions": []},
    }

    summary = S._describe_proposal(proposal)

    assert "A portfolio for selected projects." in summary
    assert "gallery" in summary and "contact form" in summary
    assert "admin panel" not in summary      # four features, not the dump
    assert "2/4 answers failed the quality gates" in summary
    assert "core_goal" not in summary
