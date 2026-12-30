"""Tell a finished rule for a case, "If you have a drain, keep it dry", from the words that only
open a list, "If you have a drain".

What stands below a finished rule is no part of it. The next row may be for every patient.
"""

from __future__ import annotations

import re

from core.commands import starts_with_a_command
from core.wording import straight_quotes

# More than core.commands has, for these words can also be things: "a drain, cut or cast".
_MORE_COMMANDS = re.compile(
    r"\W*(?:add|alert|bathe|be|breathe|brush|buy|call|carry|chew|climb|come|consult|contact|cut"
    r"|dial|dry|flush|gargle|head|hold|ice|inform|lie|loosen|measure|move|note|notify|pack|page"
    r"|phone|pin|point|practice|press|prop|reach|record|report|ring|rinse|roll|save|secure|seek"
    r"|set|shave|sip|skip|slide|speak|squeeze|store|stretch|strip|swallow|switch|talk|tape|text"
    r"|throw (?:away|out)|unwrap|visit|wipe|wrap)\s+(?!(?:or|and|of|on|in)\b)\w",
    re.IGNORECASE,
)
A_VERB = (
    r"(?:\b(?:may|might|can|cannot|can't|could|should|shouldn't|must|will|won't|needs?|have|has"
    r"|is|isn't|are|aren't|do|does)\b|'ll\b|'re\b)"
)
_SUBJECT_AND_VERB = re.compile(
    rf"(?:you|we|it|they|this|that|there|the|your|our|a|an|any|some)\b.*?{A_VERB}", re.IGNORECASE
)
_BAN = re.compile(r"(?:do not|don't|never|no|avoid|stop)\s+\w", re.IGNORECASE)


def is_a_command(text: str) -> bool:
    """ "Keep it dry" and "Rinse the cut"."""
    return starts_with_a_command(text) or _MORE_COMMANDS.match(text) is not None


def starts_a_clause(text: str) -> bool:
    """ "keep it dry" and "a nurse will call you", unlike "a cast or a splint"."""
    return bool(
        is_a_command(text)
        or _SUBJECT_AND_VERB.match(text)
        or _BAN.match(text)
    )


# "When to call us" and "When you should call us" ask for a time.
_ASKS_WHEN = r"when(?:ever)? (?:you )?(?:to|should|must|can|may|need|do)\b"
_FOR_SOME = r"if|when|whenever|while|as long as|(?:for )?(?:patients|people|those)"
_STARTS_WITH_SOME = re.compile(rf"\W*(?!{_ASKS_WHEN})(?:{_FOR_SOME})\b", re.IGNORECASE)
_STARTS_WITH_A_CASE = re.compile(
    rf"\W*(?!{_ASKS_WHEN})(?:{_FOR_SOME}|once|before|after|until)\b", re.IGNORECASE
)
_SAYS_ENOUGH = re.compile(r"(?:rest|sit|sleep|stop|wait|walk)\W*", re.IGNORECASE)
_PART_BREAK = re.compile(r",\s*|\s*—\s*|\s+[-–]\s+")
_CALLS = re.compile(r"\b(?:call|contact|phone)\s+(?:us|911|your|the)\b", re.IGNORECASE)
# "If you have pain, take these" and "If you take opioids, do not" need the rows below them.
_NEEDS_MORE = re.compile(
    r"(?::|\b(?:if|when|for|to|not|don't|never|avoid|no|a|an|the|your|and|or|of|have|like|about"
    r"|until|unless|include|these|those|this|following|below|you (?:may|can|should|must|will)))"
    r"\W*$",
    re.IGNORECASE,
)
# "If you have any problems, call us" says nothing without the problems below it.
_NAMES_WHAT_IS_BELOW = re.compile(
    r"\b(?:problems?|symptoms?|signs?|emergency|emergencies|trouble)\s*(?:,|—|\s[-–]\s)"
    r"|\b(?:any|one) of (?:these|the)\b",
    re.IGNORECASE,
)


def names_a_case(heading: str) -> bool:
    """Whether what is below a heading is only for some: "If you have a drain", not "Week 2"."""
    return _STARTS_WITH_SOME.match(heading) is not None and not is_advice_for_a_case(heading)


def is_advice_for_a_case(text: str) -> bool:
    """ "If you have a drain, keep it dry", unlike "If you have a drain, stitches or a cast"."""
    text = straight_quotes(text)
    needs_the_rows_below = _NEEDS_MORE.search(text) or _NAMES_WHAT_IS_BELOW.search(text)
    if needs_the_rows_below or not _STARTS_WITH_A_CASE.match(text):
        return False
    _, *parts = _PART_BREAK.split(text)
    has_advice = any(starts_a_clause(part) or _SAYS_ENOUGH.fullmatch(part) for part in parts)
    return has_advice or _CALLS.search(text) is not None
