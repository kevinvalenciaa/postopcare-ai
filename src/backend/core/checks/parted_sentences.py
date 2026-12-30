"""Two halves of a sentence of the clinic's sheet that got into different lines, or one in none.

"You may lift up to" and "10 pounds." mean nothing apart, and "not put cream on it" without its "Do"
is no don't. Which row stood in between doesn't matter.
"""

from __future__ import annotations

import re
from typing import Iterator, Optional

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.checks.harmless_numbers import is_of_a_list, is_of_a_page
from core.checks.laid_lines import LaidLines
from core.checks.sentence_ends import could_stand_in_between, ends_what_is_above
from core.checks.waiting_rows import row_waiting_for_a_not, row_waiting_for_a_number
from core.page_details import is_a_name

_ADDS_A_LIMIT = frozenset("only until till unless except without".split())
_MAX_ROWS_IN_BETWEEN = 8
_AMOUNT = re.compile(r"\d+(?:[.,/]\d+)*")  # and no "8:00"


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for sheet in guide.laid_sheets:
        for below in range(1, len(sheet.rows)):
            above = _first_half(sheet, below)
            seam = None if above is None else sheet.seam_between(above, below)
            if seam and _are_parted(sheet, *seam) and sheet.lines_at(seam):
                yield _problem(sheet, *seam)


def _first_half(sheet: LaidLines, below: int) -> Optional[int]:
    first_word = next((sheet.words[index].text for index in sheet.words_in_row(below)), "")
    if first_word == "not":
        return row_waiting_for_a_not(sheet.rows, below)
    if first_word in _ADDS_A_LIMIT and sheet.rows[below].lstrip()[0].islower():
        return _row_that_goes_on(sheet.rows, below)
    is_an_amount = _AMOUNT.fullmatch(first_word) is not None and not (
        is_of_a_page(sheet.rows, below) or is_of_a_list(sheet.rows, below)
    )
    return row_waiting_for_a_number(sheet.rows, below) if is_an_amount else None


def _row_that_goes_on(rows: list[str], below: int) -> Optional[int]:
    """ "Take off the bandage" above "only if it is soaked."."""
    for index in range(below - 1, max(below - 1 - _MAX_ROWS_IN_BETWEEN, -1), -1):
        if ends_what_is_above(rows[index]):
            return None
        is_in_between = could_stand_in_between(rows[index]) or is_a_name(rows[index])
        if not is_in_between and not is_of_a_page(rows, index):
            return index
    return None


def _are_parted(sheet: LaidLines, last_word: int, first_word: int) -> bool:
    is_in_a_line = sheet.is_covered(first_word)  # a word that is in none is a problem already
    return is_in_a_line and not (
        sheet.texts_at([last_word]).keys() & sheet.texts_at([first_word]).keys()
    )


def _problem(sheet: LaidLines, last_word: int, first_word: int) -> Problem:
    above, below = sheet.words[last_word].row, sheet.words[first_word].row
    first, second = sheet.rows[above].strip(), sheet.rows[below].strip()
    return Problem(
        key=key_for(Kind.lost_words, words_key(f"{first}\n{second}")),
        kind=Kind.lost_words,
        message=f"“{first}” may go on with “{second}” in your sheet, but no line has both.",
        needs=(Need.whole_sentence,),
        lines=sheet.lines_at([last_word, first_word]),
        sheet_rows=sheet.rows_shown(above, below),
    )
