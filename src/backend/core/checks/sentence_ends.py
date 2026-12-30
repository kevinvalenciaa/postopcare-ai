"""Find where the sentences of a sheet end, though a page's own rows can stand in the middle."""

from __future__ import annotations

import re

from core.list_headings import names_an_activity

ENDS_A_SENTENCE = re.compile(r"(?<!\b[Dd]r)(?<!\b[Ss]t)[.!?][)\"'”’]*(?:\s|$)")
_IS_ONE_SENTENCE = re.compile(r"[A-Z][^.!?]*[.!?]\W*")
_MAX_WORDS_OF_A_SLOGAN = 4
_MAX_WORDS_OF_A_CONTACT = 6
_NAMES_A_PHONE = re.compile(r"\b\d{3}[-. ]\d{4}\b")


def last_sentence_of(text: str) -> str:
    """ "Do not" of "Keep it dry. Do not smoke. Do not"."""
    ends = [match.end() for match in ENDS_A_SENTENCE.finditer(text)]
    return text[max((end for end in ends if end < len(text)), default=0) :]


def ends_what_is_above(row: str) -> bool:
    """Whether a sentence ends in a row, unlike "Get well soon!" between its two halves."""
    return ENDS_A_SENTENCE.search(row) is not None and not could_stand_in_between(row)


def could_stand_in_between(row: str) -> bool:
    """ "Get well soon!" and "Questions? Call 555-0100", which a page has at its end."""
    if _NAMES_A_PHONE.search(row):
        return len(row.split()) <= _MAX_WORDS_OF_A_CONTACT
    is_short = len(row.split()) <= _MAX_WORDS_OF_A_SLOGAN
    is_one_sentence = _IS_ONE_SENTENCE.fullmatch(row.strip()) is not None
    could_be_advice = names_an_activity(row.strip()) and not row.rstrip().endswith("!")
    return is_short and is_one_sentence and not could_be_advice
