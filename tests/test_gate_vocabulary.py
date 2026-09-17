"""
Every word the canned prompts tell the user to write, the stack that shows
the prompt must actually understand.

The shared canned table (`intake._CANNED`) is served to *both* stacks: the
web session shows `review1/review2` at its verdict gates (`session.py:552`)
and the CLI prints the same strings (`proposal_runner.py:366`). The Arabic
prompt says: "اكتب «نعم» للتأكيد" -- and «نعم» was in `proposal_runner._YES`
but not in `session._YES`, so the Arabic web user who followed the
instruction verbatim fell through to a paid `apply_change` rewrite
(zone-3-crosscheck C1, probe-proven). The same table taught "exit"/«خروج» at
gates where the web vocabulary had no exit at all.

This file is the table test that makes such a divergence structurally
impossible to reintroduce: it parses every instructional canned string in
every language, extracts the single-word verdicts the user is told to type,
and cross-checks them against the vocabulary of both stacks.

The `KNOWN_BROKEN` ledger records the promises that are broken *today*. It
ratchets in both directions: a new broken instruction fails the first test,
and a repaired one fails the second until the stale entry is deleted. T7.2
(the shared `gates_vocabulary` module) is expected to empty this ledger.
"""
import re

from lazarus.engine import intake
from lazarus.engine import proposal_runner
from lazarus.modules import session

# Verbs whose sentence is an instruction to type something.
_INSTRUCTION_VERBS = ("اكتب", "اُكتب", "بنویس", "بنویسید", "type", "write")

# Hints that say which verdict the instructed word stands for. The hint can
# sit before or after the quoted word ("برای تأیید «بله»" / "اكتب «نعم»
# للتأكيد" / "type 'exit' to leave").
_CONFIRM_HINTS = ("تأیید", "تأکید", "تأكيد", "confirm", "درست است")
_LEAVE_HINTS = ("خروج", "بیرون", "للمغادرة", "leave")

_TOKEN = re.compile(r"«([^»]+)»|'([^']+)'")

# The keys shown while the user sits at a verdict gate. A word taught here
# must be understood by the gate classifiers of both stacks, not by the idle
# screen.
_GATE_KEYS = {"review1", "review2"}


def _instructed(text: str) -> list[tuple[str, str]]:
    """(token, intent) pairs the canned string tells the user to type."""
    lowered = text.lower()
    if not any(verb in lowered for verb in _INSTRUCTION_VERBS):
        return []
    found = []
    for match in _TOKEN.finditer(text):
        token = match.group(1) or match.group(2)
        if len(token.split()) != 1:
            # Multi-word quotes are examples of change requests
            # ("دیتابیس را MySQL کن"), not verdict words.
            continue
        # The hint usually FOLLOWS the word ("اكتب «نعم» للتأكيد" / "type
        # 'exit' to leave"); Persian puts it before ("برای تأیید «بله»").
        # Search after first: in Arabic review2 the previous clause's confirm
        # hint is still inside a wide backward window and must not win.
        after = text[match.end():match.end() + 40]
        before = text[max(0, match.start() - 40):match.start()]
        if any(hint in after for hint in _CONFIRM_HINTS):
            intent = "confirm"
        elif any(hint in after for hint in _LEAVE_HINTS):
            intent = "leave"
        elif any(hint in before for hint in _CONFIRM_HINTS):
            intent = "confirm"
        elif any(hint in before for hint in _LEAVE_HINTS):
            intent = "leave"
        elif intake.normalize(token) in intake._QUIT:
            # "type 'exit' and come back later": the verb itself is the
            # canonical exit word, no directional hint anywhere.
            intent = "leave"
        else:
            intent = "unknown"
        found.append((token, intent))
    return found


def _satisfied(token: str, intent: str, key: str) -> bool:
    """Does the vocabulary of both stacks understand this promised word?"""
    norm = intake.normalize(token)
    if intent == "confirm":
        return norm in session._YES and norm in proposal_runner._YES
    if intent == "leave":
        if key in _GATE_KEYS:
            # At a gate the web session only reads _YES/_NO/_BACK, so the
            # exit word must live in session._NO; the CLI reads _QUIT.
            return norm in session._NO and norm in intake._QUIT
        # Idle-screen prompts are answered through intake's local screen in
        # both stacks, which knows its own quit words.
        return norm in intake._QUIT
    return False


# The promises that are broken on main today. Every entry must stay true
# (the word really is still misunderstood) and must disappear with the fix
# that repairs it -- T7.2 deletes these lines in the same PR as the shared
# vocabulary module.
KNOWN_BROKEN = {
    # The C1: the Arabic confirm word exists in proposal_runner._YES but not
    # in session._YES, so the web gate burned a paid apply_change on it.
    ("Arabic", "review1", "نعم", "confirm"),
    ("Arabic", "review2", "نعم", "confirm"),
    # The web gates have no exit word at all; the CLI does.
    ("Persian", "review2", "خروج", "leave"),
    ("English", "review2", "exit", "leave"),
    ("Arabic", "review2", "خروج", "leave"),
}


def _all_instructions():
    for language, table in intake._CANNED.items():
        for key, text in table.items():
            for token, intent in _instructed(text):
                yield language, key, token, intent


def test_every_instruction_word_is_understood_or_ledgered():
    """No canned string may teach a word the stack then fails to honour."""
    unexpected = [
        (lang, key, token, intent)
        for lang, key, token, intent in _all_instructions()
        if intent != "unknown"
        and not _satisfied(token, intent, key)
        and (lang, key, token, intent) not in KNOWN_BROKEN
    ]
    assert unexpected == [], (
        "a canned prompt teaches a word the vocabulary does not know; "
        f"fix the vocabulary or add it to KNOWN_BROKEN with a reason: "
        f"{unexpected}")


def test_the_ledger_does_not_contain_stale_entries():
    """When a repair lands, its ledger entry must be deleted in the same PR."""
    stale = [entry for entry in KNOWN_BROKEN
             if _satisfied(entry[2], entry[3], entry[1])]
    assert stale == [], (
        f"these KNOWN_BROKEN entries are fixed and must be removed: {stale}")


def test_every_instruction_is_classified():
    """The parser must understand its own input: an instructional canned with
    an unclassifiable quoted word means a new promise this test cannot see."""
    unknown = [(lang, key, token)
               for lang, key, token, intent in _all_instructions()
               if intent == "unknown"]
    assert unknown == [], (
        f"cannot classify the verdict intent of these instructed words: "
        f"{unknown}")


def test_the_parser_actually_sees_the_gate_prompts():
    """Guard against regex rot: all three languages must yield the confirm
    word from review1, or the table above is vacuously passing."""
    parsed = {(lang, key, token)
              for lang, key, token, _ in _all_instructions()}
    for lang in ("Persian", "English", "Arabic"):
        assert any(k == "review1" and l == lang for l, k, _ in parsed), lang


def test_both_stacks_agree_on_the_canonical_confirm_words():
    """بله/yes are the words every gate accepts in every stack -- the floor
    under the whole review flow."""
    for word in ("بله", "yes"):
        norm = intake.normalize(word)
        assert norm in session._YES
        assert norm in proposal_runner._YES
