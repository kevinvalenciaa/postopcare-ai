"""A row of the clinic's sheet that lost the "Do not:" above it on its way into the guide.

"Kneel" below "Avoid:" says the opposite once it stands alone. It doesn't matter here how the sheet
was read: if "Kneel" may belong to "Avoid:", and its line doesn't say so, the clinician decides.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Iterator, NamedTuple

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.checks.laid_lines import LaidLines, words_in
from core.checks.open_donts import needs_rows_below, open_donts_in, rows_below
from core.checks.sentence_ends import ENDS_A_SENTENCE, last_sentence_of
from core.checks.sheet_rows import Row, is_cut_off
from core.introductions import CROSSES, TICKS, speaks_for_itself
from core.list_headings import is_surely_good
from db.models import Topic

_STATES_SOMETHING = re.compile(r".*\b(?:is|are|was|were|will|you|we|they|us)\b", re.IGNORECASE)
_ADDS_A_CLAUSE = re.compile(r"\b(?:while|when|if|until|unless|because|that|so|as)\b", re.IGNORECASE)
_BANS = frozenset("not no never none nothing nobody avoid avoiding without stop skip".split())
_MAX_ROWS_SHOWN = 8


class _List(NamedTuple):
    """A don't of the sheet, and the rows that may belong to it."""

    opening: Row
    torn: list[Row]  # in lines without the don't, or items that are in none
    is_said_otherwise: bool  # "Avoid:" above "Kneel", if a line says "Do not kneel"


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for sheet in guide.laid_sheets:
        for opening, torn, _ in _lists(sheet):
            if torn:
                yield _problem(opening, torn, sheet)


def rows_told(sheet: LaidLines) -> set[int]:
    """The rows that this rule asks about."""
    return {row.index for _, torn, _ in _lists(sheet) for row in torn}


def words_told(sheet: LaidLines) -> set[int]:
    """The words of openings that no other rule needs to ask about."""
    told: set[int] = set()
    for opening, torn, is_said_otherwise in _lists(sheet):
        words = _words_of_the_dont(opening, sheet)
        if torn:
            told.update(words)
        elif is_said_otherwise:
            told.update(index for index in words if sheet.words[index].text in _BANS)
    return told


def _lists(sheet: LaidLines) -> Iterator[_List]:
    for opening in open_donts_in(sheet.rows):
        below = rows_below(opening, sheet.rows)
        rows = [row for row in below if _could_be_banned(row.first_sentence, opening)]
        unsettled = [row for row in rows if not _is_settled(row, opening, sheet)]
        is_said_otherwise = bool(rows) and not unsettled and needs_rows_below(opening)
        torn = [row for row in unsettled if _is_torn_off(row, sheet)]
        yield _List(opening, torn, is_said_otherwise)


def _is_torn_off(row: Row, sheet: LaidLines) -> bool:
    is_an_item = bool(row.mark) or "\t" in sheet.rows[row.index]
    return is_an_item or any(map(sheet.is_covered, _words_of(row, sheet)))


def _is_settled(row: Row, opening: Row, sheet: LaidLines) -> bool:
    """Whether a line says no to a row, or a reviewer took the row out."""
    words = _words_of(row, sheet)
    texts = sheet.texts_at(words)
    with_it = sheet.texts_at(_words_of_the_dont(opening, sheet))
    says_no = texts.keys() & with_it.keys() or any(_bans(text, row.text) for text in texts.values())
    is_taken_out = bool(texts) and not sheet.lines_at(words)
    return bool(says_no) or is_taken_out


def _words_of_the_dont(opening: Row, sheet: LaidLines) -> list[int]:
    """Without the sentences before it: "Do not smoke. Do not" has a don't that is whole."""
    length = len(list(words_in(last_sentence_of(opening.text))))
    return sheet.words_in_cell(opening)[-length:]


def _words_of(row: Row, sheet: LaidLines) -> list[int]:
    """The words of its first sentence. The next one, as in "Lift. You may walk.", stands alone."""
    length = len(list(words_in(f"{row.mark} {row.first_sentence}")))
    return sheet.words_in_cell(row)[:length]


def _could_be_banned(text: str, opening: Row) -> bool:
    if _has_its_own_side(text) and not is_cut_off(opening.text):
        return False
    main_clause = _ADDS_A_CLAUSE.split(text, maxsplit=1)[0]
    return text[:1].islower() or not _STATES_SOMETHING.match(main_clause)


def _has_its_own_side(text: str) -> bool:
    return is_surely_good(text) or speaks_for_itself(text) or text[:1] in TICKS + CROSSES


@lru_cache(maxsize=4096)  # a sheet can have the same row a thousand times
def _bans(line: str, row: str) -> bool:
    """Whether a line says no to a row, with words that aren't its own, as in "Skip breakfast"."""
    added = {word.text for word in words_in(line)} - {word.text for word in words_in(row)}
    return bool(added & _BANS) or any(cross in line for cross in CROSSES)


def _problem(opening: Row, torn: list[Row], sheet: LaidLines) -> Problem:
    words = [index for row in torn for index in _words_of(row, sheet)]
    lines = sheet.lines_at(words)
    last_shown = min(torn[-1].index, opening.index + _MAX_ROWS_SHOWN)
    return Problem(
        key=key_for(Kind.dropped_dont, words_key("\n".join(row.text for row in (opening, *torn)))),
        kind=Kind.dropped_dont,
        message=(
            f"{_named(opening, torn)} may belong to “{opening.text}” in your sheet, but the guide "
            "doesn’t say so."
        ),
        needs=(Need.do_or_dont,),
        lines=lines,
        missing=None if lines else Topic.other,
        sheet_rows=sheet.rows_shown(opening.index, last_shown),
    )


def _named(opening: Row, torn: list[Row]) -> str:
    *in_between, last = torn
    is_one_sentence = is_cut_off(opening.text) and ENDS_A_SENTENCE.search(last.text) is not None
    if is_one_sentence or not in_between:
        return f"“{last.text}”"
    return f"“{torn[0].text}” and {len(in_between)} more"
