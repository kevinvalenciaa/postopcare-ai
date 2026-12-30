"""Find the don'ts of a sheet that more rows may belong to, and those rows.

"Avoid:" has a list below it, and "Keep it dry. Do not" the rest of its sentence.
"""

from __future__ import annotations

import re
from typing import Iterable, Iterator, Optional

from core.checks.harmless_numbers import is_of_a_page
from core.checks.sentence_ends import could_stand_in_between, ends_what_is_above
from core.checks.sheet_rows import (
    MAX_ROWS_BELOW,
    Row,
    is_cut_off,
    is_the_next_section,
    read_row,
    starts_something_new,
)
from core.checks.waiting_rows import row_waiting_for_a_number
from core.cut_donts import leaves_a_dont_open
from core.list_headings import could_be_a_heading, side_of_items_below
from core.sides import Side

_ONLY_A_NUMBER = re.compile(r"\s*\d+\W*")
_MAX_ROWS_UP_TO_A_NUMBER = 8


def open_donts_in(rows: list[str]) -> Iterator[Row]:
    """ "Avoid:", "Keep it dry. Do not", and the "DON'T" above a table's column."""
    for index, row in enumerate(rows):
        if _only_lacks_a_number(rows, index):
            continue
        for column in range(row.count("\t") + 1):
            cell = read_row(rows, index, column)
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


def _is_a_heading(text: str) -> bool:
    """Whether a list of don'ts may stand below it."""
    return could_be_a_heading(text) and side_of_items_below(text) is Side.dont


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
    for index in range(opening.index + 1, min(opening.index + 1 + MAX_ROWS_BELOW, len(rows))):
        row = read_row(rows, index, opening.column)
        if not row.text or is_of_a_page(rows, index):
            continue
        is_the_next_item = opening.mark and row.style == opening.style
        if is_the_next_item or starts_something_new(row):
            return
        if not could_stand_in_between(row.text):
            yield row


def _items(rows: Iterable[Row]) -> Iterator[Row]:
    """Only the rows with marks once there is one, for the others stand in between."""
    first_item: Optional[Row] = None
    for row in rows:
        if is_the_next_section(row, first_item):
            return
        first_item = first_item or (row if row.mark else None)
        if row.mark or not first_item:
            yield row
        if not first_item and ends_what_is_above(row.text):
            return


def _up_to_the_end(rows: Iterable[Row]) -> Iterator[Row]:
    for row in rows:
        yield row
        if ends_what_is_above(row.text):
            return
