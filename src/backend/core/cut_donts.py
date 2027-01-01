"""Don'ts without their end, such as "Do not" above a page number and "put cream on it" below it.

The half with the "do not" bans nothing by itself, and the other half says the opposite of the
sheet. So nothing may tear them apart, or show only one of them to a patient.
"""

from __future__ import annotations

import re
from functools import lru_cache

from core.introductions import LEAD_IN, STEP, read_through_introduction, speaks_for_itself
from core.list_headings import is_surely_good, names_an_activity
from core.wording import donts, straight_quotes

_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")
_HAS_AN_END = re.compile(r"[.!?:][)\"'”’]*$")

_DO_NOT = (
    r"(?:(?:you\s+)?(?:do|should|must|may)\s+not|(?:you\s+)?(?:don't|shouldn't|mustn't)|never"
    r"|(?:you\s+(?:should|must)\s+)?(?:try|be\s+(?:careful|sure)|make\s+sure|take\s+care)\s+not\s+to)"
)
# Nobody stops after "Do not take". After "Do not drive", a sentence can be over.
_NEEDS_AN_OBJECT = (
    r"(?:take|taking|use|using|put|putting|apply|applying|place|get|getting|let|make|give|have"
    r"|wear|wearing|add|mix|insert|do|doing|be|start|begin|allow|keep|operate"
    r"|(?:go|return)(?:\s+(?:back|in|on))?(?:\s+to)?)"
)
_LEADS_ON = (
    r"(?:a|an|the|your|our|and|or|nor|than|every|each|if|when|while|until|unless|because|as|into"
    r"|without|for)"
)
_AT_THE_START = r"^\W*(?:\d{1,2}[.)]\s+)?"
_OPENS_A_DONT = (
    rf"(?:(?:{_AT_THE_START}{LEAD_IN}|\b(?:and|but|or|so|then)\s+|[,;]\s+){_DO_NOT}"
    rf"|{_AT_THE_START}{LEAD_IN}(?:(?:you\s+(?:should|must)\s+)?try\s+to\s+)?avoid)"
)
_NEEDS_A_VERB = re.compile(rf"{_OPENS_A_DONT}$", re.IGNORECASE)
_NEEDS_A_NAME = re.compile(
    rf"{_OPENS_A_DONT}\s+(?:(?:ever|also|just|even)\s+)?{_NEEDS_AN_OBJECT}$", re.IGNORECASE
)
_STOPS_LATER = re.compile(
    rf"(?:{_OPENS_A_DONT}|{_AT_THE_START}{LEAD_IN}no)\s+"
    rf"(?:.*\s)?(?:{_LEADS_ON}|(?:and|or)\s+{_NEEDS_AN_OBJECT}|taking|using|wearing"
    r"|(?:while|when|if)\s+you\s+(?:take|use|wear)"
    r"|(?:until|before|after|for)\s+(?:\d+|(?:the\s+)?(?:day|week|month)))$",
    re.IGNORECASE,
)

_MIN_WORDS_OF_A_REST = 3
_MAX_LENGTH_OF_A_SENTENCE = 500  # a paste of rows without a full stop would take minutes
_STATES_SOMETHING = re.compile(  # "Pain medicine can make you sleepy", unlike "Aleve if you are"
    r"(?:(?!(?:if|when|while|until|unless|that|or|and)\b)[\w'-]+\s+){1,4}"
    r"(?:is|are|can|may|will|should|must|has|have|helps?|makes?)\b",
    re.IGNORECASE,
)
_STEP = re.compile(STEP, re.IGNORECASE)
_GOES_ON_WITH_ONE_MORE = re.compile(r"(?:,|\b(?:and|or|nor))$", re.IGNORECASE)
_DO_ABOVE_A_NOT = re.compile(r"\b(?:do|should|must|may|can):\s+not\b", re.IGNORECASE)


@lru_cache(maxsize=4096)
def stops_in_a_dont(text: str) -> bool:
    """Whether the last words are half a don't: "Keep it dry. Do not", "Never take", "Avoid the"."""
    if is_a_lone_no(text):
        return is_in_a_paragraph(text) and "?" not in text
    sentence = _last_sentence(text)
    return any(end.search(sentence) for end in (_NEEDS_A_VERB, _NEEDS_A_NAME, _STOPS_LATER))


def needs_a_verb(text: str) -> bool:
    """ "Do not" and "Never", which no name can follow."""
    sentence = _last_sentence(text)
    return _NEEDS_A_VERB.search(sentence) is not None and not sentence.lower().endswith("avoid")


def is_a_lone_no(text: str) -> bool:
    return _last_sentence(text).lower() == "no"


def can_head_a_list(text: str) -> bool:
    """ "Do not" and "Never take" on a row of their own, unlike "Keep it dry. Do not"."""
    if is_in_a_paragraph(text):
        return False
    return stops_in_a_dont(text) and _STOPS_LATER.search(straight_quotes(text)) is None


def is_in_a_paragraph(text: str) -> bool:
    """Whether other sentences come before the last one."""
    return _last_sentence(text) != straight_quotes(text).strip()


@lru_cache(maxsize=4096)
def leaves_a_dont_open(text: str) -> bool:
    """Whether a don't has no full stop: "Do not take Advil, Motrin". It may go on below."""
    is_open = _HAS_AN_END.search(text) is None
    return is_open and (stops_in_a_dont(text) or bool(donts(f"{_last_sentence(text)}.")))


def could_be_the_rest(row: str) -> bool:
    """ "Aleve or aspirin for 2 weeks.", unlike "Rest for 2 weeks." and "Soft foods are best."."""
    is_long_enough = len(row.split()) >= _MIN_WORDS_OF_A_REST
    return is_long_enough and row.endswith(".") and not says_enough(row)


def could_be_banned(row: str) -> bool:
    """ "Drive a car", or "Tampons or" with more to come, unlike "Rivertown Ortho"."""
    goes_on = row[0].islower() or _GOES_ON_WITH_ONE_MORE.search(row) is not None
    return goes_on or names_an_activity(row)


def says_enough(row: str) -> bool:
    """Whether it reads like advice of its own."""
    return _STEP.match(row) is not None or _is_surely_advice(row)


def _is_surely_advice(row: str) -> bool:
    plain = straight_quotes(row)
    return bool(
        speaks_for_itself(plain)
        or _STATES_SOMETHING.match(plain)
        or is_surely_good(plain)
        or donts(plain)
    )


def is_surely_the_rest(row: str, opening: str) -> bool:
    """ "Put weight on your leg." below "Try not to", though not below "Do not"."""
    if row[0].islower():
        return True
    takes_a_step = _last_sentence(opening).lower().endswith(" to")
    return not (_is_surely_advice(row) if takes_a_step else says_enough(row))


def is_cut_in_two(text: str) -> bool:
    """Whether a line holds half a don't, or two halves that may not belong together."""
    rows = list(filter(str.strip, text.split("\n")))
    return _DO_ABOVE_A_NOT.search(text) is not None or any(
        _is_cut(row, rows[index + 1 :]) for index, row in enumerate(rows)
    )


def _is_cut(row: str, below: list[str]) -> bool:
    if is_a_lone_no(row) and below:
        return _changes_its_style(below)
    if _is_a_cut_item(row):
        return True
    if stops_in_a_dont(row):
        return not (below and can_head_a_list(row)) or _changes_its_style(below)
    if not below or not leaves_a_dont_open(row):
        return False
    return could_be_the_rest(below[0]) or _changes_its_style(below)


def _is_a_cut_item(row: str) -> bool:
    """ "DON'T: Drive until", from a table or a list."""
    has_a_heading = ": " in row
    return has_a_heading and stops_in_a_dont(read_through_introduction(row))


def _changes_its_style(rows: list[str]) -> bool:
    """ "Harbor Joint Institute" above "put cream on it" is no list."""
    first, *others = rows
    return first[0].isupper() and any(row[0].islower() for row in others)


def _last_sentence(text: str) -> str:
    return _SENTENCE_BREAK.split(straight_quotes(text[-_MAX_LENGTH_OF_A_SENTENCE:]).strip())[-1]
