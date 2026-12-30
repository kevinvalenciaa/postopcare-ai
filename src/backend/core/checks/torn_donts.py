"""A row of the clinic's sheet that lost the "Do not:" above it on its way into the guide.

"Kneel" below "Avoid:" says the opposite once it stands alone. It doesn't matter here how the sheet
was read: if "Kneel" may belong to "Avoid:", and its line doesn't say so, the clinician decides.
"""

from __future__ import annotations

import re
from typing import Iterator

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.checks.laid_lines import LaidLines, words_in
from core.checks.open_donts import Row, is_cut_off, open_donts_in, rows_below
from core.checks.sentence_ends import (
    ENDS_A_SENTENCE,
)
from core.introductions import CROSSES, TICKS, speaks_for_itself
from core.list_headings import (
    is_surely_good,
)
from db.models import Topic

_STATES_SOMETHING = re.compile(r".*\b(?:is|are|was|were|will|you|we|they|us)\b", re.IGNORECASE)
_ADDS_A_CLAUSE = re.compile(r"\b(?:while|when|if|until|unless|because|that|so|as)\b", re.IGNORECASE)
_BANS = frozenset("not no never none nothing nobody avoid avoiding without stop skip".split())
_MAX_ROWS_SHOWN = 8


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for sheet in guide.laid_sheets:
        for opening, torn in _torn_lists(sheet):
            yield _problem(opening, torn, sheet)


def words_of_openings(sheet: LaidLines) -> set[int]:
    """The words above the rows that this rule asks about, so that no other rule asks again."""
    return {
        index
        for opening, _ in _torn_lists(sheet)
        for index in sheet.words_in_row(opening.index, opening.column)
    }


def _torn_lists(sheet: LaidLines) -> Iterator[tuple[Row, list[Row]]]:
    for opening in open_donts_in(sheet.rows):
        if torn := list(_torn_off(opening, sheet)):
            yield opening, torn


def _torn_off(opening: Row, sheet: LaidLines) -> Iterator[Row]:
    """The rows that may belong to a don't, but are in lines without it, and its items in none."""
    is_in_a_table = "\t" in sheet.rows[opening.index]
    with_it = sheet.texts_at(sheet.words_in_row(opening.index, opening.column)).keys()
    for row in rows_below(opening, sheet.rows):
        texts = sheet.texts_at(_words_of(row, sheet))
        says_no = texts.keys() & with_it or any(_bans(text, row) for text in texts.values())
        is_an_item = is_in_a_table or row.mark
        if (texts or is_an_item) and not says_no and _could_be_banned(row.first_sentence, opening):
            yield row


def _words_of(row: Row, sheet: LaidLines) -> list[int]:
    """The words of its first sentence. The next one, as in "Lift. You may walk.", stands alone."""
    length = len(list(words_in(f"{row.mark} {row.first_sentence}")))
    return sheet.words_in_row(row.index, row.column)[:length]


def _could_be_banned(text: str, opening: Row) -> bool:
    if _has_its_own_side(text) and not is_cut_off(opening.text):
        return False
    main_clause = _ADDS_A_CLAUSE.split(text, maxsplit=1)[0]
    return text[:1].islower() or not _STATES_SOMETHING.match(main_clause)


def _has_its_own_side(text: str) -> bool:
    return is_surely_good(text) or speaks_for_itself(text) or text[:1] in TICKS + CROSSES


def _bans(line: str, row: Row) -> bool:
    """Whether a line says no to a row, with words that aren't its own, as in "Skip breakfast"."""
    added = {word.text for word in words_in(line)} - {word.text for word in words_in(row.text)}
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
