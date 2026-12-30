"""Find the don'ts of a sheet that more rows may belong to, and those rows.

"Avoid:" has a list below it, and "Keep it dry. Do not" the rest of its sentence.
"""

from __future__ import annotations

import re
from typing import Iterable, Iterator, NamedTuple

from core.checks.harmless_numbers import is_of_a_page
from core.checks.sentence_ends import (
    ENDS_A_SENTENCE,
    could_stand_in_between,
    ends_what_is_above,
)
from core.checks.subjects import subjects_in
from core.checks.waiting_rows import row_waiting_for_a_number
from core.cut_donts import leaves_a_dont_open, stops_in_a_dont
from core.headings import is_heading
from core.list_headings import (
    could_be_a_heading,
    is_unclear,
    names_an_activity,
    side_of_items_below,
)
from core.quantities import Measure, quantities
from core.sides import Side
from core.warning_headings import names_warnings

_MARK = re.compile(r"\s*(?P<mark>[^\w\s(\"“'‘*]|\*(?!\*)|(?:o|\d{1,2}[.)])(?=\s))\s*")
_ONLY_A_NUMBER = re.compile(r"\s*\d+\W*")
_NUMBER = re.compile(r"\d+[.)]")
_ENDS_IN_A_BAN = re.compile(
    r"\b(?:(?:not|\w+n['’]t|never|no|avoid)(?:\s+to)?|nobody\s+(?:may|can|should))$", re.IGNORECASE
)
_MAX_ROWS_BELOW = 30
_MAX_ROWS_UP_TO_A_NUMBER = 8


class Row(NamedTuple):
    """A row, or one column of it in a table."""

    index: int
    column: int
    mark: str
    text: str

    @property
    def style(self) -> str:
        return re.sub(r"\d+", "1", self.mark)

    @property
    def first_sentence(self) -> str:
        end = ENDS_A_SENTENCE.search(self.text)
        return self.text[: end.end()] if end else self.text


def open_donts_in(rows: list[str]) -> Iterator[Row]:
    """ "Avoid:", "Keep it dry. Do not", and the "DON'T" above a table's column."""
    for index, row in enumerate(rows):
        if _only_lacks_a_number(rows, index):
            continue
        for column in range(row.count("\t") + 1):
            cell = _read(rows, index, column)
            if _opens_donts(cell.text):
                yield cell


def _only_lacks_a_number(rows: list[str], index: int) -> bool:
    """ "Do not lift a child before week" above "12." """
    return any(
        _ONLY_A_NUMBER.fullmatch(rows[below]) and row_waiting_for_a_number(rows, below) == index
        for below in range(index + 1, min(index + 1 + _MAX_ROWS_UP_TO_A_NUMBER, len(rows)))
    )


def _opens_donts(text: str) -> bool:
    return _is_a_heading(text) or is_cut_off(text) or leaves_a_dont_open(text)


def needs_rows_below(opening: Row) -> bool:
    """ "Avoid:" and "Do not", unlike "Do not take Advil, Motrin", which may be over."""
    return _is_a_heading(opening.text) or is_cut_off(opening.text)


def is_cut_off(text: str) -> bool:
    """ "Keep it dry. Try not to", whose rest can start with a capital."""
    return _ENDS_IN_A_BAN.search(text) is not None or stops_in_a_dont(text)


def _is_a_heading(text: str) -> bool:
    """Whether a list of don'ts may stand below it."""
    return could_be_a_heading(text) and side_of_items_below(text) is Side.dont


def _read(rows: list[str], index: int, column: int) -> Row:
    cells = rows[index].split("\t")
    cell = cells[column].strip() if column < len(cells) else ""
    mark = _MARK.match(cell)
    end = mark.end() if mark else 0
    return Row(index, column, cell[:end].strip(), cell[end:])


def rows_below(opening: Row, rows: list[str]) -> Iterator[Row]:
    """The rows that a don't may reach."""
    below = _up_to_something_new(opening, rows)
    if "\t" in rows[opening.index]:
        yield from (row for row in below if "\t" in rows[row.index])
    elif _is_a_heading(opening.text):
        yield from _items(below)
    else:
        rest = _up_to_the_end(row for row in below if not row.mark)
        yield from (row for row in rest if is_cut_off(opening.text) or row.text[:1].islower())


def _up_to_something_new(opening: Row, rows: list[str]) -> Iterator[Row]:
    for index in range(opening.index + 1, min(opening.index + 1 + _MAX_ROWS_BELOW, len(rows))):
        row = _read(rows, index, opening.column)
        if not row.text or is_of_a_page(rows, index):
            continue
        is_the_next_item = opening.mark and row.style == opening.style
        if is_the_next_item or _starts_something_new(row):
            return
        if not could_stand_in_between(row.text):
            yield row


def _items(rows: Iterable[Row]) -> Iterator[Row]:
    """Only the rows with marks once there is one, for the others stand in between."""
    first_mark = ""
    for row in rows:
        is_the_next_section = _NUMBER.match(row.mark) and not _NUMBER.match(first_mark or row.mark)
        if is_the_next_section:
            return
        first_mark = first_mark or row.mark
        if row.mark or not first_mark:
            yield row
        if not first_mark and ends_what_is_above(row.text):
            return


def _up_to_the_end(rows: Iterable[Row]) -> Iterator[Row]:
    for row in rows:
        yield row
        if ends_what_is_above(row.text):
            return


def _starts_something_new(row: Row) -> bool:
    """ "Wound care", "Week 2" and "You may:", unlike "Rivertown Ortho" and "Kneel"."""
    if row.first_sentence != row.text:
        return False
    if side_of_items_below(row.text) is not None or row.text.endswith(":"):
        return True
    if is_cut_off(row.text) and not row.mark:
        return True
    if row.mark or names_an_activity(row.text) or not could_be_a_heading(row.text):
        return False
    if is_unclear(row.text):
        return False
    names_a_time = any(each.measure is Measure.time for each in quantities(row.text))
    names_a_topic = is_heading(row.text.upper()) or names_warnings(row.text)
    return names_a_time or names_a_topic or bool(subjects_in(row.text))
