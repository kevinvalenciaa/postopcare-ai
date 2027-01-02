"""Tell a line that only says what not to do from every other line.

Nothing stored says which one a line is, so this reads the wording. What counts as a "don't" is
decided in core/wording.py, for this and for the checks before approval. A line that also gives an
order is not an "avoid" line: "Don't drive" is still clear under Do, but "Take your medicine" under
Avoid would tell the patient the opposite. Where a part behind a "don't" can be both, the line stays
under Avoid, and the clinician is asked about it (core/checks/mixed_sides.py).
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import NamedTuple

from core.dont_lists import read_dont_list
from core.dont_parts import Part
from core.headings import TIME_WORDS, is_heading
from core.hidden_bans import (
    asks_for_less,
    bans_its_subject,
    may_forbid_something,
    orders_none,
)
from core.introductions import CROSSES, NOT_A_LAST_MARK, TICKS
from core.known_steps import asks_for_something
from core.names_to_avoid import is_often_done
from core.reasons import only_says_why
from core.short_forms import ENDS_NO_SHORT_FORM
from core.sides import is_a_lone_sign
from core.turning_words import may_turn_around
from core.whole_donts import read_dont, read_keep_away
from core.wording import instructions, split_dont, straight_quotes

# Even before a small letter, as in "No driving. take your medicine". "3." numbers a line.
_SENTENCE_END = re.compile(
    rf"(?<=[.!]){ENDS_NO_SHORT_FORM}(?<!^\d\.)(?<!^\d\d\.)\s+{NOT_A_LAST_MARK}",
    re.IGNORECASE | re.MULTILINE,
)
_MARK = re.compile(rf"[{TICKS}{CROSSES}]")
# "In the weeks after surgery:" or "TODAY" above a list
_TIME_ABOVE = re.compile(rf"^\W*(?:(?:in|for|during)\s+)?{TIME_WORDS}:?[^\S\n]*\n", re.IGNORECASE)
# "Do not run, swim instead"
_DOES_THIS_INSTEAD = re.compile(r"(?:,|\(|\band\b)[^.!?;:\n]*\binstead\b(?!\s+of\b)", re.IGNORECASE)
_ASKS = re.compile(
    r"\b(?:can|may|should|must|will|do|am)\s+I\b", re.IGNORECASE
)  # "When can I drive"
# "This means no swimming"
_MEANS = re.compile(r"(?:this|that)\s+means\s+", re.IGNORECASE)
# "Drain: No". What needs to be asked about "Pets in bed: No" is in core/checks/mixed_sides.py.
_ONLY_AN_ANSWER = re.compile(r":\s*no(?:ne)?\W*$", re.IGNORECASE | re.MULTILINE)
_WORDS_OF_A_SUBJECT = 8


class Reading(NamedTuple):
    is_avoid: bool
    is_sure: bool


def is_avoid_line(text: str) -> bool:
    """True when nothing in a line with a "don't" is known to be a step, or to be allowed."""
    return read_line(text).is_avoid


def is_clear_dont(text: str) -> bool:
    """The same, and nobody has to be asked about any part of it."""
    return read_line(text) == Reading(is_avoid=True, is_sure=True)


@lru_cache(maxsize=4096)
def read_line(text: str) -> Reading:
    """The one place that decides if a line goes under Do or Avoid, and if anybody has to be asked.

    A line with a "don't" is sure to be right under Do only with a known step in another part of it,
    and under Avoid only if each part of it is a known don't.
    """
    parts = _parts_of(text)
    found = set().union(*parts)
    if not found & {Part.dont, Part.step} and _may_hide_a_ban(text):
        found = {Part.dont, Part.unclear}
    has_a_dont, has_a_step = Part.dont in found, Part.step in found
    has_both_in_one = any({Part.dont, Part.step} <= part for part in parts)
    is_clear = not has_a_dont or has_a_step or Part.unclear not in found
    is_sure = is_clear and not has_both_in_one
    return Reading(is_avoid=has_a_dont and not has_a_step, is_sure=is_sure)


def _may_hide_a_ban(text: str) -> bool:
    return any(map(may_forbid_something, _advice_in(_ONLY_AN_ANSWER.sub("", text))))


def _parts_of(text: str) -> list[set[Part]]:
    """What each instruction of a text says."""
    dont_list = read_dont_list(text)
    is_plain = dont_list is None and not _has_a_sign(text)
    read = _read_in_plain_text if is_plain else _read_beside_signs
    rows = dont_list.single_donts if dont_list and dont_list.is_clear else [text]
    found = [read(part) for row in rows for part in _advice_in(row)]
    return [*found, {Part.step}] if _DOES_THIS_INSTEAD.search(text) else found


def _read_in_plain_text(instruction: str) -> set[Part]:
    parts = read_keep_away(instruction) or read_dont(instruction)
    if parts is None and (only_says_why(instruction) or _ASKS.search(instruction)):
        return set()
    return parts or _read_beside_signs(instruction)


def _read_beside_signs(instruction: str) -> set[Part]:
    """Without "stay out of the sun": a "✗" near it could cross it out, or stand for it."""
    parts = read_dont(_MEANS.sub("", instruction))
    if parts is not None:
        return parts
    if bans_its_subject(instruction):
        return {Part.dont, Part.unclear}
    if asks_for_less(instruction):
        return {Part.step, Part.dont}
    if asks_for_something(instruction):
        return {Part.step, Part.dont} if orders_none(instruction) else {Part.step}
    return {Part.unclear}


def _advice_in(text: str) -> list[str]:
    sentences = _SENTENCE_END.split(_TIME_ABOVE.sub("", text))
    return [part for sentence in sentences for part in _parts_of_sentence(sentence)]


def _parts_of_sentence(sentence: str) -> list[str]:
    parts = instructions(sentence)
    return [part for part in parts if not (is_heading(part) or _is_a_subject(part, sentence))]


def _is_a_subject(part: str, sentence: str) -> bool:
    """ "Operated hand" from "Operated hand: no lifting", unlike "Showers only: no baths"."""
    text = straight_quotes(sentence)
    if f"{part}?" in text:
        return True
    has_a_colon = f"{part}:" in text and len(part.split()) <= _WORDS_OF_A_SUBJECT
    return has_a_colon and not (
        split_dont(part) or may_turn_around(part) or is_often_done(part) or asks_for_something(part)
    )


def _has_a_sign(text: str) -> bool:
    """A "✗" near "Stay out of the sun" could cross it out, or stand for it."""
    return _MARK.search(text) is not None or any(map(is_a_lone_sign, text.split("\n")))
