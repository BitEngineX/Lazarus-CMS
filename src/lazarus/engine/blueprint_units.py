"""
The unit driver and the prompt kit.

`_run_units` is the checkpointed parallel loop every batch stage rides on:
skip what is done, gate what is exhausted, charge the Budget before the call,
checkpoint the moment a unit lands, and classify quota failures so a wall
pauses instead of burns. The roster/block helpers here are the shared
prompt-kit pieces the stage prompts are assembled from.

Imports only the store; the stage builders import this module.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

from .lib import AIError
from .proposal_engine import _Stopped, normalize_text
from .blueprint_store import (Budget, MAX_UNIT_ATTEMPTS, _is_quota_error,
                              attempts_on, classes_of, is_done, mark_done,
                              mark_failed, save_blueprint)



# Lower than the proposal engine's 6: a blueprint run makes an order of
# magnitude more calls, so it hits rate limits far more easily.
MAX_WORKERS = int(os.environ.get("LAZARUS_BP_WORKERS", "3"))



class BudgetSkipped(AIError):
    """
    A unit that never reached the API because the wall was already up.

    It is an AIError so every existing quota handling keeps working, and it
    is its own type so the completion loop can tell "skipped before any call"
    apart from "refused after real retries": only the first gets its charge
    refunded -- the second genuinely spent the attempt.
    """



# ══════════════════════════════════════════════════════════════════════
#  Small helpers
# ══════════════════════════════════════════════════════════════════════


def _clean(value, limit: int = 400) -> str:
    return normalize_text(str(value or ""))[:limit]



def _as_list(value) -> list:
    if isinstance(value, list):
        return value
    if value in (None, ""):
        return []
    return [value]



def _str_list(value, limit: int = 200) -> list[str]:
    return [_clean(v, limit) for v in _as_list(value) if _clean(v, limit)]



_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")



def _ident(value) -> str:
    """Return `value` if it is a usable identifier, else an empty string."""
    text = str(value or "").strip()
    return text if _IDENT.match(text) else ""



# ══════════════════════════════════════════════════════════════════════
#  Prompt building blocks
# ══════════════════════════════════════════════════════════════════════


def _context_block(data: dict) -> str:
    return json.dumps(data.get("design_context") or {}, ensure_ascii=False, indent=2)



def _architecture_block(data: dict) -> str:
    architecture = data.get("architecture") or {}
    lines = [f'style: {architecture.get("style")}']
    for layer in architecture.get("layers") or []:
        lines.append(f'layer {layer.get("id")}: {_clean(layer.get("responsibility"), 110)}')
    for module in architecture.get("modules") or []:
        lines.append(f'module {module.get("id")}: {_clean(module.get("responsibility"), 110)}')
    return "\n".join(lines)



def _class_roster(data: dict, limit: int = 90) -> str:
    """Every class name in one line each, so calls stay consistent with reality."""
    rows = [
        f'{c["id"]} [{c.get("stereotype")}, {c.get("module")}] {_clean(c.get("purpose"), limit)}'
        for c in classes_of(data)
    ]
    return "\n".join(rows) or "(none yet)"



def _enum_roster(data: dict) -> str:
    rows = [
        f'{e.get("id")}: ' + ", ".join(v.get("name", "") for v in e.get("values") or [])
        for e in data.get("enums") or []
    ]
    return "\n".join(rows) or "(none)"



def _method_roster(data: dict) -> str:
    rows = []
    for entry in classes_of(data):
        names = [m.get("name") for m in entry.get("methods") or [] if m.get("name")]
        if names:
            rows.append(f'{entry["id"]}: ' + ", ".join(names))
    return "\n".join(rows) or "(none yet)"



def _notes_block(notes: str) -> str:
    if not notes:
        return ""
    return (
        "\n\nThe previous version of this unit was REJECTED by validation. "
        "Fix exactly these problems and change nothing else:\n"
        f"{notes}\n"
    )



_TYPE_RULE = (
    "Every type must be one of: a class id from the roster above, an enum id, "
    "or a primitive from this exact list - string, int, float, decimal, bool, "
    "datetime, date, time, uuid, json, bytes, void. Containers are written "
    "list<T> and map<K,V>. Never invent a type that is not on the roster."
)



# ══════════════════════════════════════════════════════════════════════
#  Unit driver
# ══════════════════════════════════════════════════════════════════════


def _run_units(
    data: dict,
    units: list[tuple[str, object]],
    worker,
    apply_result,
    budget: Budget,
    path: str,
    progress=None,
    label: str = "",
    retry_failed: bool = False,
    should_stop: Callable[[], bool] | None = None,
) -> int:
    """
    Run a batch of independent work units.

    `worker(payload)` runs in a pool thread and may raise AIError.
    `apply_result` runs on the caller's thread, and that single-writer
    arrangement is what keeps `data` coherent without a lock: the pool
    threads only read, and each unit reads slices disjoint from whatever is
    being applied at that moment. It is not the GIL doing the protecting.
    Every successful unit is checkpointed immediately, so an interrupt costs
    at most one unit of work.

`should_stop`, when given, is polled before each unit is submitted. A stop
request keeps every unit that already finished -- each one is checkpointed
-- and never submits another call: units still queued, submitted but not
yet started, are cancelled, so a stop lands within one wave of workers.
The caller resumes by running the same stage again.
    """
    pending, exhausted = [], []
    for key, payload in units:
        if is_done(data, key):
            continue
        if not retry_failed and attempts_on(data, key) >= MAX_UNIT_ATTEMPTS:
            exhausted.append(key)
            continue
        pending.append((key, payload))

    if progress and exhausted:
        progress(f"      skipping {len(exhausted)} unit(s) that keep failing "
                 f"(--retry-failed to try again)")
    if not pending:
        return 0

    done = 0
    failures = 0
    stalled = 0  # units the quota wall swallowed; reported once, not once each

    def guarded(payload):
        # Once the wall is up every call returns the same 429 after five
        # retries. Failing here costs nothing and keeps the run short; the
        # completion loop refunds the charge taken at submit.
        if budget.walled:
            raise BudgetSkipped("skipped: the API is rate limiting")
        # The pool can start a queued unit between a stop request and the
        # cancel sweep; this check is what makes the stop airtight rather
        # than probabilistic. The charge is returned by the completion loop.
        if stopped():
            raise _Stopped()
        return worker(payload)

    def stopped() -> bool:
        return bool(should_stop and should_stop())

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        # The submission window is the worker count, never the whole queue
        # (PB-01): a stage of ten units used to submit everything up front,
        # so a stop that arrived after the first wave still watched every
        # queued call start. Now at most MAX_WORKERS calls are in flight;
        # the next submit happens only when one completes, and the stop
        # check sits on every submit. Even if the propagation regressed,
        # the blast radius is one wave, not the backlog.
        futures: dict = {}
        queue = list(pending)

        def drain():
            """Refill the window: submit while workers are free and no one
            has asked to stop and the budget still has calls."""
            while queue and len(futures) < MAX_WORKERS:
                if stopped():
                    queue.clear()
                    return
                if not budget.take():
                    queue.clear()
                    return
                key, payload = queue.pop(0)
                futures[pool.submit(guarded, payload)] = (key, payload)

        drain()
        while futures:
            done_set, _ = wait(futures, return_when=FIRST_COMPLETED)
            for future in done_set:
                if future.cancelled():
                    futures.pop(future, None)
                    continue
                key, payload = futures.pop(future)
                if stopped():
                    # A stop that arrived while calls were in flight keeps
                    # every unit already finished and cancels the ones
                    # still queued.
                    for f in futures:
                        if f.cancel():
                            budget.refund()
                try:
                    result = future.result()
                except _Stopped:
                    # The guard refused real work after a stop; nothing was
                    # called and this unit is neither done nor failed -- a
                    # rerun picks it up exactly as if it were new.
                    budget.refund()
                    continue
                except BudgetSkipped:
                    # Skipped before any call was made: the submit-time charge
                    # comes back off the bill, the attempt counter stays at zero
                    # and a later run retries the unit as if it were new.
                    budget.refund()
                    stalled += 1
                    mark_failed(data, key, "skipped: the API is rate limiting",
                                transient=True)
                    continue
                except AIError as exc:
                    failures += 1
                    if _is_quota_error(exc):
                        # Not this unit's fault, so its attempt counter is untouched
                        # and a later run will retry it exactly as if it were new.
                        if budget.walled:
                            stalled += 1
                        else:
                            budget.hit_quota()
                            if progress:
                                progress(f"      {key}: rate limited - {exc}")
                        mark_failed(data, key, str(exc), transient=True)
                    else:
                        budget.clear_quota()
                        mark_failed(data, key, str(exc))
                        if progress:
                            progress(f"      {key}: failed - {exc}")
                    continue

                try:
                    apply_result(data, payload, result)
                except (KeyError, TypeError, ValueError) as exc:
                    budget.clear_quota()
                    mark_failed(data, key, f"unusable reply: {exc}")
                    failures += 1
                    if progress:
                        progress(f"      {key}: unusable reply - {exc}")
                    continue

                budget.clear_quota()
                mark_done(data, key)
                data["progress"]["calls_used"] = budget.total
                save_blueprint(data, path)
                done += 1
            drain()

    if stalled and progress:
        progress(f"      {stalled} more unit(s) left untouched - waiting on the "
                 f"quota, not retried")

    if failures:
        # Persist the attempt counters even when nothing succeeded, so the next
        # run knows which units are hopeless rather than retrying them blindly.
        data["progress"]["calls_used"] = budget.total
        save_blueprint(data, path)

    if stopped() and progress:
        progress(f"      stopped by request - {done}/{len(pending)} done, "
                 f"rerun to finish the rest")

    if progress and label:
        progress(f"      {label}: {done}/{len(pending)}")
    return done
