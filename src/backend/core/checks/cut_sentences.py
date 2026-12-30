"""Find the two halves of a sentence that a page break or a clinic's name cut in two.

"You may drive" is whole without its "after 6 weeks.", so only the second half gives the cut away:
it starts in small letters, or is no sentence without the first.
"""

from __future__ import annotations

import re
from typing import Iterator, Optional

from core.checks.harmless_numbers import is_of_a_list, is_of_a_page
from core.checks.sentence_ends import (
    ENDS_A_SENTENCE,
    could_stand_in_between,
    last_sentence_of,
)
from core.checks.sheet_rows import Row, cells_of, starts_something_new
from core.checks.waiting_rows import row_waiting_for_a_not, row_waiting_for_a_number
from core.cut_donts import says_enough
from core.headings import is_heading
from core.list_headings import names_an_activity
from core.page_details import is_a_name

_MAX_ROWS_IN_BETWEEN = 8
_MAX_WORDS_OF_A_REST = 6  # "Before bed."
_AMOUNT = re.compile(r"\d+(?:[.,/]\d+)*(?![:\d])\b")  # and no "8:00"
_NOT = re.compile(r"not\s", re.IGNORECASE)
_LEADS_ON = re.compile(
    r"(?:after|and|as|at|because|before|but|by|during|each|even|every|except|for|from|if|in|nor|on"
    r"|not(?!\s+(?:all|every(?:one|body)|sure)\b)"
    r"|once|only|or|provided|since|so|starting|than|that|through|till?|to|twice|unless|until|using"
    r"|when(?:ever)?|which|while|with(?:in|out)?)\b",
    re.IGNORECASE,
)
_HAS_A_MAIN_CLAUSE = re.compile(
    r",\s+\w|(?<!if\s)(?<!when\s)(?<!once\s)(?<!until\s)(?<!as\s)(?<!that\s)"
    r"\byou\s+(?:may|can|should|must|will|need)\b|\b(?:call|do\s+not|don['’]t)\b",
    re.IGNORECASE,
)
_IS_ABOUT_THE_CLINIC = re.compile(r"\b(?:our|we|us)\b", re.IGNORECASE)


def first_half_of(rows: list[str], below: int) -> Optional[int]:
    """The row that a sentence may start in, if another row looks like the rest of it."""
    rest, *other_columns = cells_of(rows, below)
    if _NOT.match(rest.text):
        waiting = row_waiting_for_a_not(rows, below)
        if waiting is not None:
            return waiting
    if _AMOUNT.match(rows[below].lstrip()):
        return _first_half_of_an_amount(rows, below)
    is_a_rest = rest.text[:1].islower() or _is_a_fragment(rest.first_sentence)
    if rest.mark or other_columns or not is_a_rest or is_of_a_page(rows, below):
        return None
    return _row_that_goes_on(rows, below)


def _first_half_of_an_amount(rows: list[str], below: int) -> Optional[int]:
    if is_of_a_page(rows, below) or is_of_a_list(rows, below):
        return None
    waiting = row_waiting_for_a_number(rows, below)
    is_a_rest = waiting is None and ENDS_A_SENTENCE.search(rows[below])
    return _row_that_goes_on(rows, below) if is_a_rest else waiting


def leads_on(text: str) -> bool:
    """ "with food." and "after 2 days.", unlike "see reverse"."""
    return _LEADS_ON.match(text) is not None


def _is_a_fragment(text: str) -> bool:
    """ "After 2 days." and "WHEN YOUR STITCHES ARE OUT.", unlike "After 2 days you may shower."."""
    is_a_rest = text.isupper() or len(text.split()) <= _MAX_WORDS_OF_A_REST
    return is_a_rest and text.endswith(".") and leads_on(text) and not _has_a_main_clause(text)


def _has_a_main_clause(text: str) -> bool:
    return _HAS_A_MAIN_CLAUSE.search(text) is not None


def _row_that_goes_on(rows: list[str], below: int) -> Optional[int]:
    """The nearest advice above it, or else whatever has no end and could be more than a name."""
    rest = cells_of(rows, below)[0].first_sentence
    above = list(_open_rows_above(rows, below))
    advice = next((row for row in above if _gives_advice(row.text)), None)
    if advice:
        return advice.index
    if _has_a_main_clause(rest) or not leads_on(rest):
        above = [row for row in above if not (is_a_name(row.text) or _is_a_heading(row))]
    above = [row for row in above if not row.text[:1].islower()]  # the items of a list
    unknown = next((row for row in above if not is_a_name(row.text)), None)
    first_half = unknown or (above[-1] if above else None)
    return first_half.index if first_half else None


def _open_rows_above(rows: list[str], below: int) -> Iterator[Row]:
    """The rows without a full stop, from the nearest one up to where another sentence ends."""
    for index in range(below - 1, max(below - 1 - _MAX_ROWS_IN_BETWEEN, -1), -1):
        row = cells_of(rows, index)[-1]
        if is_of_a_page(rows, index) or could_stand_in_between(row.text):
            continue
        last_sentence = last_sentence_of(row.text)
        if last_sentence.endswith(":") or ENDS_A_SENTENCE.search(last_sentence):
            return
        yield row
        starts_here = row.mark or last_sentence != row.text
        if starts_here or _is_a_heading(row):
            return


def _gives_advice(text: str) -> bool:
    last_sentence = last_sentence_of(text)
    if leads_on(last_sentence) or _IS_ABOUT_THE_CLINIC.search(last_sentence):
        return False
    is_only_a_name = is_a_name(last_sentence) or _is_a_topic(last_sentence)
    return says_enough(last_sentence) or (names_an_activity(last_sentence) and not is_only_a_name)


def _is_a_heading(row: Row) -> bool:
    names_what_is_below = starts_something_new(row) or _is_a_topic(row.text)
    return names_what_is_below and not _gives_advice(row.text)


def _is_a_topic(text: str) -> bool:
    """ "Driving" and "Wound care"."""
    return is_heading(text.upper())
