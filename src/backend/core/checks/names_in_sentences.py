"""A sentence of the clinic's sheet that a name got into, as at the end of a page.

"Do not drive until", "Rivertown Ortho" and "you see us." become one line. Nobody can read it, and
the code can't know whether the name belongs there, as in "Call Rivertown Ortho if you bleed.".
"""

from __future__ import annotations

import re
from typing import Iterator, NamedTuple, Optional

from core.checks.cut_sentences import first_half_of, leads_on
from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.checks.harmless_numbers import is_of_a_page
from core.checks.laid_lines import LaidLines
from core.checks.medicines import names_a_medicine
from core.checks.page_ends import could_be_a_clinic
from core.checks.sheet_rows import cells_of

_TAKES_A_NAME = re.compile(  # unlike "You may eat", which can be whole
    r"\b(?:an?|ask|at|by|call|contact|from|of|our|phone|see|take|tell|the|to|use|visit|wear|with"
    r"|your)$",
    re.IGNORECASE,
)


class _Cut(NamedTuple):
    above: int
    names: list[int]
    below: int


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for sheet in guide.laid_sheets:
        for cut in _cuts(sheet):
            seam = sheet.seam_between(cut.above, cut.below)
            words_of_names = [word for row in cut.names for word in sheet.words_in_row(row)]
            if seam and sheet.lines_with_all([*seam, *words_of_names]):
                yield _problem(cut, sheet)


def _cuts(sheet: LaidLines) -> Iterator[_Cut]:
    names: list[int] = []
    above: Optional[int] = None
    own_rows = (i for i in range(len(sheet.rows)) if not is_of_a_page(sheet.rows, i))
    for index in own_rows:
        if _is_a_name(index, sheet):
            names.append(index)
            continue
        if names and above is not None and _go_together(above, index, sheet.rows):
            yield _Cut(above, names, index)
        above, names = index, []


def _is_a_name(index: int, sheet: LaidLines) -> bool:
    row = cells_of(sheet.rows, index)[0]
    return could_be_a_clinic(row) and not names_a_medicine(row.text)


def _go_together(above: int, below: int, rows: list[str]) -> bool:
    """Whether two rows are one sentence, which has no place for a name between them."""
    has_a_place = _TAKES_A_NAME.search(rows[above].rstrip()) and leads_on(rows[below].lstrip())
    without_names = rows[: above + 1] + rows[below:]
    return not has_a_place and first_half_of(without_names, above + 1) == above


def _problem(cut: _Cut, sheet: LaidLines) -> Problem:
    first, second = sheet.rows[cut.above].strip(), sheet.rows[cut.below].strip()
    name = " ".join(sheet.rows[row].strip() for row in cut.names)
    seam = sheet.seam_between(cut.above, cut.below) or ()
    return Problem(
        key=key_for(Kind.lost_words, "name", words_key(f"{first}\n{name}\n{second}")),
        kind=Kind.lost_words,
        message=(
            f"“{name}” got into a sentence: “{first}” may go on with “{second}” in your sheet."
        ),
        needs=(Need.whole_sentence,),
        lines=tuple(sheet.lines_with_all(seam)),
        sheet_rows=sheet.rows_shown(cut.above, cut.below),
    )
