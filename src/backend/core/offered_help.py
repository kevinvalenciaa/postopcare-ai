"""Whether a sentence offers help that wasn't planned: "come see us", "the clinic has openings".

"You need an X-ray that day" offers it too, unlike "You need an X-ray at your 6-week visit".
"""

from __future__ import annotations

import re

from core.help_sentences import CLINICIAN

CARE_TEAM = rf"(?:(?:care )?{CLINICIAN}s?|office|clinic|practice|hospital|urgent care|nurse line)"

# "Do not go to bed with a fever without calling us" asks for a call.
NO_NEW_STEP = r"(?: (?!(?:and|but|or|then|without|before|until|no|call\w*|tell\w*)\b)[\w'-]+)*? "
_CARE = (  # that nobody gets at home
    r"(?:x-?rays?|(?:CT|MRI)(?: scans?)?|scans?|ultrasounds?|blood tests?|exams?"
    r"|new (?:stitches|cast|splint))"
)
_MENDED = (
    r"(?:fixed|repaired|opened|reset|drained|flushed|trimmed|re-?stitched|stitched|examined|seen)"
)
_REPLACED = r"(?:replaced|redone)"

_NO_CALL = (  # "Do not come to the clinic if you have a cold"
    r"\b(?:don't|never|not|no need to|(?:not|don't) (?:need|have) to)"
    rf" \"?(?:call|see|contact|go|come){NO_NEW_STEP}(?:us|{CARE_TEAM})\b"
)
_NO_CARE = (  # "It does not need to be replaced", "No X-ray is needed"
    r"\b(?:(?:(?:\w+n't|not|never|no longer) (?:need|require|have)|no need)(?: to| for)?"
    rf" (?:(?:(?:have|get) )?(?:\w+ )?{_CARE}|come in"
    rf"|(?:be|get) (?:{_MENDED}|{_REPLACED}|checked|looked at))"
    rf"|no (?:\w+ )?{_CARE} (?:is|are) needed)\b"
    rf"(?: (?:by|at) (?:us|(?:(?:an?|the|your|our) )?{CARE_TEAM})\b)?"
)
NO_NEED = rf"(?:{_NO_CALL}|{_NO_CARE})(?!.*\bunless\b)"
_NO_NEED = re.compile(NO_NEED, re.IGNORECASE)

_HAS_TO_BE = r"\b(?:needs?|has|have|should|must)(?: to)? be"
_NEEDS_CARE = re.compile(
    rf"\b(?:needs?|requires?|(?:should|must|have to) (?:have|get)) (?:\w+ )?{_CARE}\b"
    rf"|\b{_CARE}\b[^.;:]* (?:is|are) needed\b"
    rf"|{_HAS_TO_BE} {_MENDED}\b",
    re.IGNORECASE,
)
_NEEDS_A_NEW_ONE = re.compile(rf"{_HAS_TO_BE} {_REPLACED}\b", re.IGNORECASE)
_IS_CHANGED_AT_HOME = re.compile(r"\b(?:bandages?|dressings?|gauze|pads?|tape)\b", re.IGNORECASE)

_THE_CLINIC = rf"(?:(?:the|our|your) (?:\w+ )?{CARE_TEAM})"
_HELPS = (
    r"(?:see|help|look|fix|repair|replace|clear|loosen|reset|put on|sew|close|open|a call|to know"
    r"|to see|to hear|on the phone|here|walk-?ins)"
)
_OFFERS_HELP = re.compile(
    r"\bsame[- ]day\b|\bwalk-?ins?\b|\bopenings\b|\bdoor is (?:\w+ )?open\b"
    r"|\b(?:come|stop|drop|swing|walk) (?:see|by|in|over)\b|(?<!they )(?<!you )\b(?:see|call|text) us\b"
    r"|\b(?:let|have) (?:us|the nurse|our nurses?|someone here) (?!know\b)\w+"
    rf"|\b(?:{_THE_CLINIC}|we) (?:can|will|wants?|has to|have to|needs? to|is|are|takes?|keeps?)"
    rf" {_HELPS}\b"
    r"|\b(?:should|must|needs? to|has to|have to) (?:[\w-]+ ){1,4}?(?:at|by|to)"
    rf" (?:us\b|{_THE_CLINIC})",
    re.IGNORECASE,
)

_IS_PLANNED = re.compile(
    r"\b(?:at|to|for|until|before) (?:your|the|each|every|a) (?:[\w-]+ ){0,2}"
    r"(?:visit|appointment|check-?up)s?\b"
    r"|\b(?:in|after|within|for) (?:about )?(?:\d+|an?|one|two|three|four|five|six|eight|ten|twelve)"
    r"(?:(?: to |-| or )\w+)? (?:days?|weeks?|months?|years?)\b",
    re.IGNORECASE,
)
# "A bulge should not wait for your next visit".
_CANNOT_WAIT = re.compile(r"\b(?:not|don't|never) wait (?:for|until)\b", re.IGNORECASE)


def offers_help(sentence: str) -> bool:
    return _OFFERS_HELP.search(_NO_NEED.sub("_", sentence)) is not None and not is_planned(sentence)


def needs_care(sentence: str) -> bool:
    sentence = _NO_NEED.sub("_", sentence)
    needs_a_new_one = _NEEDS_A_NEW_ONE.search(sentence) and not _IS_CHANGED_AT_HOME.search(sentence)
    needs_someone = bool(_NEEDS_CARE.search(sentence) or needs_a_new_one)
    return needs_someone and not is_planned(sentence)


def is_planned(sentence: str) -> bool:
    return _IS_PLANNED.search(_CANNOT_WAIT.sub("_", sentence)) is not None
