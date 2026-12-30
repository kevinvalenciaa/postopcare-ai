"""A "not", an "until" or a number of the clinic's sheet that no line of the guide has.

The code that sorts a sheet knows many layouts, and the next sheet has another one. So this only
compares words: what forbids or limits something is in a line, or the clinician hears about it.
"""

from __future__ import annotations

import re
from itertools import groupby
from typing import Callable, Iterator

from core.checks import torn_donts
from core.checks.cut_sentences import first_half_of, leads_on
from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.checks.harmless_numbers import is_in_a_page_number, is_of_a_list, is_of_a_page
from core.checks.laid_lines import LaidLines, Word
from core.checks.sentence_ends import ENDS_A_SENTENCE
from core.checks.waiting_rows import row_waiting_for_a_number
from core.quantities import NUMBER
from db.models import Topic

_LIMITS = frozenset(
    "not no never none nothing nobody nor neither without avoid avoiding until till unless except"
    " only before skip stop".split()
)
_IS_A_NUMBER = re.compile(rf"(?!one$)(?:{NUMBER}|\d.*)")
_BOTH_SIDES = re.compile(  # "Dos and don'ts", "What you can and can't do"
    r"\bdo['’]?s?\s*(?:and|&|/|\+)\s*don['’]?t['’]?s?\b"
    r"|\b(can|may|should)\s+(?:and|or)\s+(?:\1not|\1\s+not|(?:ca|should)n['’]t)\b",
    re.IGNORECASE,
)
_MAX_ROWS_BELOW = 2
_MAX_LENGTH_QUOTED = 80


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for sheet in guide.laid_sheets:
        told = torn_donts.words_told(sheet)
        lost = [i for i in range(len(sheet.words)) if i not in told and _is_lost(i, sheet)]
        for _, in_a_row in groupby(lost, key=lambda index: sheet.words[index].row):
            yield _problem(list(in_a_row), sheet)


def _is_lost(index: int, sheet: LaidLines) -> bool:
    """Whether a word that patients need is in no line."""
    if sheet.is_covered(index):
        return False
    word = sheet.words[index]
    if _starts_a_second_half(index, sheet):
        return True
    if word.text in _LIMITS:
        return not _is_in_a_title(word, sheet.rows[word.row])
    return _IS_A_NUMBER.fullmatch(word.text) is not None and not _is_harmless(word, sheet.rows)


def _starts_a_second_half(index: int, sheet: LaidLines) -> bool:
    """ "with food." below "Take the pills", if a line has only the first half."""
    below = sheet.words[index].row
    is_first_in_its_row = index == sheet.words_in_row(below)[0]
    if not is_first_in_its_row or not leads_on(sheet.rows[below].strip()):
        return False
    above = first_half_of(sheet.rows, below)
    seam = None if above is None else sheet.seam_between(above, below)
    return seam is not None and sheet.is_covered(seam[0])


def _is_in_a_title(word: Word, row: str) -> bool:
    """ "Dos and don'ts", above the lists themselves."""
    titles = _BOTH_SIDES.finditer(row)
    return any(title.start() <= word.start < title.end() for title in titles)


def _is_harmless(number: Word, rows: list[str]) -> bool:
    row = rows[number.row]
    if is_of_a_page(rows, number.row) or is_in_a_page_number(row, number.start):
        return True
    opens_its_row = not row[: number.start].strip(" \t(")
    return opens_its_row and is_of_a_list(rows, number.row)


def _problem(lost: list[int], sheet: LaidLines) -> Problem:
    words, sentence = _quote(lost, sheet), _sentence_around(lost, sheet)
    rows = sheet.rows_shown(sheet.words[sentence[0]].row, sheet.words[sentence[-1]].row)
    lines = sheet.lines_at(sentence)
    return Problem(
        key=key_for(Kind.lost_words, words_key(f"{words}\n{rows}")),
        kind=Kind.lost_words,
        message=f"“{words}” from your sheet is in no line.",
        needs=(Need.whole_sentence,),
        lines=lines,
        missing=None if lines else Topic.other,
        sheet_rows=rows,
    )


def _sentence_around(lost: list[int], sheet: LaidLines) -> range:
    """The words that the lost ones are read with, over a few rows at most."""
    row = sheet.words[lost[0]].row
    waiting = row_waiting_for_a_number(sheet.rows, row)
    first_row = row - 1 if waiting is None else waiting

    def goes_on(index: int, word_before: int) -> bool:
        is_near = first_row <= sheet.words[index].row <= row + _MAX_ROWS_BELOW
        is_between_the_halves = first_row < sheet.words[word_before].row < row
        before = f"{sheet.words[word_before].text}{sheet.between(word_before)}"
        return is_near and (is_between_the_halves or ENDS_A_SENTENCE.search(before) is None)

    return _widened(lost, sheet, goes_on)


def _quote(lost: list[int], sheet: LaidLines) -> str:
    """The lost words, with those beside them in the row that are lost too."""
    row = sheet.words[lost[0]].row

    def is_lost_too(index: int, _: int) -> bool:
        return sheet.words[index].row == row and not sheet.is_covered(index)

    around = _widened(lost, sheet, is_lost_too)
    quote = sheet.rows[row][sheet.words[around[0]].start : sheet.words[around[-1]].end]
    return quote if len(quote) <= _MAX_LENGTH_QUOTED else f"{quote[:_MAX_LENGTH_QUOTED].rstrip()}…"


def _widened(words: list[int], sheet: LaidLines, belongs: Callable[[int, int], bool]) -> range:
    """Some words, and those on both sides for as long as each one belongs to them.

    It is asked about a word, with the first word of the two that it stands between.
    """
    first, last = words[0], words[-1]
    while first > 0 and belongs(first - 1, first - 1):
        first -= 1
    while last + 1 < len(sheet.words) and belongs(last + 1, last):
        last += 1
    return range(first, last + 1)
