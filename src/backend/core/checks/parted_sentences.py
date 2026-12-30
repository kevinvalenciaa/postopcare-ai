"""Two halves of a sentence of the clinic's sheet that got into different lines, or one in none.

"You may lift up to" and "10 pounds." mean nothing apart, and "not put cream on it" without its "Do"
is no don't. Which row stood in between doesn't matter.
"""

from __future__ import annotations

from typing import Iterator

from core.checks import torn_donts
from core.checks.cut_sentences import first_half_of
from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.checks.laid_lines import LaidLines


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for sheet in guide.laid_sheets:
        told = torn_donts.rows_told(sheet)
        for below in (index for index in range(1, len(sheet.rows)) if index not in told):
            above = first_half_of(sheet.rows, below)
            seam = None if above is None else sheet.seam_between(above, below)
            if seam and _are_parted(sheet, *seam) and sheet.lines_at(seam):
                yield _problem(sheet, *seam)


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
