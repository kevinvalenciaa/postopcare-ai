"""Tell a line that only says what not to do from every other line.

Nothing stored says which one a line is, so this reads the wording. What counts as a "don't" is
decided in core/wording.py, for this and for the checks before approval. A line it is unsure
about is not an "avoid" line: "Don't drive" is still clear under Do, but "Take your medicine"
under Avoid would tell the patient the opposite.
"""

from __future__ import annotations

import re

from core.dont_lists import read_dont_list
from core.headings import is_heading
from core.introductions import CROSSES, LEAD_IN, NOT_A_LAST_MARK, STEP, TICKS
from core.next_rows import has_a_sign_of_a_next_row
from core.sides import is_a_lone_sign
from core.wording import instructions, is_only_a_dont

# Even before a small letter, as in "No driving. take your medicine". "3." numbers a line.
_SENTENCE_END = re.compile(
    rf"(?<=[.!])(?<!\bDr\.)(?<!^\d\.)(?<!^\d\d\.)\s+{NOT_A_LAST_MARK}",
    re.IGNORECASE | re.MULTILINE,
)
_MARK = re.compile(rf"[{TICKS}{CROSSES}]")
# "Stay out of the pool for 4 weeks Drink plenty of water", unlike "until Dr. Lee says it's OK"
_CAPITAL_IN_THE_MIDDLE = re.compile(r"[a-z\d]\s+(?!Dr\b)[A-Z][a-z]")

# What a step can come after, whatever its verb: "Do not smoke, drink 8 glasses of water a day".
_JOINS = r"(?:[,:()&]|\.\.|\b(?:plus|also|then|so|while\s+you)\b)"
_MAY_ADD_A_STEP = re.compile(rf"{_JOINS}|\band\b", re.IGNORECASE)
# "Until it heals and we've checked it" goes on with no step.
_STILL_WAITS = (
    r"(?:is|has|we(?:'ve|\s+have|\s+say|\s+tell)"
    r"|your\s+(?:surgeon|doctor|nurse)\s+(?:has|says|tells))\b"
)
_GOES_ON = rf"(?:{_JOINS}|\b(?:and|or)\s+(?!{_STILL_WAITS})|\b(?:by|using)\b|\bno\W*$|{STEP})"
_NOTHING_ELSE = rf"(?:(?!{_GOES_ON}).)*$"
# "Stay out of bed" and "Keep your arm out of the sling" name none of these.
_BAD_FOR_A_WOUND = (
    r"(?:(?:the|any|a|direct|hot|swimming)\s+)*(?:sun(?:light|shine)?|water|(?:bath)?tubs?|baths?"
    r"|showers?|spray|pools?|lakes?|rivers?|ocean|sea|saunas?)\b"
)
_KEEPS_AWAY = (
    r"(?:(?:you\s+(?:should|must|need\s+to|have\s+to)|try\s+to)\s+)?"
    r"(?:stay\s+away\s+from\s+(?=\w)"
    r"|(?:stay|keep(?:\s+(?:it|them|(?:your|the)(?:\s+(?!(?:and|or)\b)\w+){1,5}))?)"
    rf"\s+(?:out\s+of|away\s+from)\s+{_BAD_FOR_A_WOUND}"
    rf"(?:(?:,\s*|\s+)(?:(?:and|or)\s+)?{_BAD_FOR_A_WOUND})*"
    r"(?=\W*$|\s+(?:for|until|while|when|if|unless|during|after|as)\b))"
    rf"{_NOTHING_ELSE}"
)
_ONLY_KEEPS_AWAY = re.compile(rf"{LEAD_IN}{_KEEPS_AWAY}", re.IGNORECASE)
_AND_KEEPS_AWAY = re.compile(rf"(?:,\s+(?:and\s+)?|\s+and\s+)(?={_KEEPS_AWAY})", re.IGNORECASE)

_WE = r"(?:we|your\s+(?:surgeon|doctor|nurse|dentist|therapist|(?:care\s+)?team))(?:\s+will|'ll)"
_TELL_YOU = (
    r"(?:tell\s+you|let\s+you\s+know)\s+(?:when|if|whether)\b"
    r"(?:\s+you\s+(?:can|may)\s+(?!(?:and|or|so|then|also|plus)\b)\w+)?"
)
_TAKE_CARE_OF_IT = (
    r"(?:change|remove|replace|check|talk\s+about|take(?:\s+(?:off|out)|(?=.*\s(?:off|out)\b)))\s+"
    r"(?:it|them|this|that|(?:the|your)\s+\w+)\b"
    r"(?!.*\byou\s+(?:can|may|should|must|need|have)\b)"
)
_WHAT_WE_DO = re.compile(
    rf"{_WE}\s+(?:{_TELL_YOU}|{_TAKE_CARE_OF_IT}){_NOTHING_ELSE}", re.IGNORECASE
)


def is_avoid_line(text: str) -> bool:
    """True when every sentence that asks something of the patient is a "don't"."""
    dont_list = read_dont_list(text)
    if dont_list and dont_list.is_clear:
        return all(map(_only_says_donts, dont_list.single_donts))
    if _only_says_donts(text):
        return True
    return dont_list is None and not _has_a_sign(text) and _means_only_donts(text)


def _only_says_donts(text: str) -> bool:
    advice = _advice_in(text)
    return bool(advice) and all(map(is_only_a_dont, advice))


def _means_only_donts(text: str) -> bool:
    """ "Don't remove the bandage. We will change it." and "Stay out of the sun."."""
    advice = _advice_in(text)
    if any(map(_may_go_on_in_the_next_row, advice)):
        return False
    asked = [part for part in advice if not _WHAT_WE_DO.match(part)]
    return bool(asked) and all(_is_a_single_dont(part) or _only_keeps_away(part) for part in asked)


def _may_go_on_in_the_next_row(instruction: str) -> bool:
    lost_a_full_stop = _CAPITAL_IN_THE_MIDDLE.search(instruction) is not None
    return lost_a_full_stop or has_a_sign_of_a_next_row(instruction)


def _is_a_single_dont(instruction: str) -> bool:
    return is_only_a_dont(instruction) and not _MAY_ADD_A_STEP.search(instruction)


def _only_keeps_away(instruction: str) -> bool:
    """ "Stay out of the sun", and "do not smoke, and stay away from people who do"."""
    if _ONLY_KEEPS_AWAY.match(instruction):
        return True
    first, *others = _AND_KEEPS_AWAY.split(instruction)
    return bool(others) and _is_a_single_dont(first)


def _advice_in(text: str) -> list[str]:
    parts = [part for sentence in _SENTENCE_END.split(text) for part in instructions(sentence)]
    return [part for part in parts if not is_heading(part)]


def _has_a_sign(text: str) -> bool:
    """A "✗" near "Stay out of the sun" could cross it out, or stand for it."""
    return _MARK.search(text) is not None or any(map(is_a_lone_sign, text.split("\n")))
