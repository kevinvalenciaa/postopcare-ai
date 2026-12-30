"""Find the don'ts of a sheet that more rows may belong to, and those rows.

"Avoid:" has a list below it, and "Keep it dry. Do not" the rest of its sentence.
"""

from __future__ import annotations

import re
from typing import Iterable, Iterator, Optional

from core.checks.harmless_numbers import is_of_a_page
from core.checks.sentence_ends import ends_what_is_above
from core.checks.sheet_rows import (
    MAX_ROWS_BELOW,
    Row,
    cells_of,
    is_cut_off,
    is_the_next_section,
    row_below,
    stands_in_between,
    starts_something_new,
)
from core.checks.waiting_rows import row_waiting_for_a_number
from core.cut_donts import leaves_a_dont_open
from core.list_headings import could_be_a_heading, names_an_activity, side_of_items_below
from core.sides import Side

_ONLY_A_NUMBER = re.compile(r"\s*\d+\W*")
_MAX_ROWS_UP_TO_A_NUMBER = 8


def open_donts_in(rows: list[str]) -> Iterator[Row]:
    """ "Avoid:", "Keep it dry. Do not", and the "DON'T" above a table's column."""
    for index in range(len(rows)):
        if not _only_lacks_a_number(rows, index):
            yield from (cell for cell in cells_of(rows, index) if _opens_donts(cell.text))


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
    below = _up_to_the_next_item(opening, _up_to_something_new(opening, rows))
    if opening.is_in_a_table:
        yield from (row for row in below if row.is_in_a_table)
    elif _is_a_heading(opening.text):
        yield from _items(below)
    else:
        rest = _up_to_the_end(row for row in below if not row.mark)
        yield from (row for row in rest if is_cut_off(opening.text) or row.text[:1].islower())


def _up_to_something_new(opening: Row, rows: list[str]) -> Iterator[Row]:
    for index in range(opening.index + 1, min(opening.index + 1 + MAX_ROWS_BELOW, len(rows))):
        row = row_below(opening, rows, index)
        if starts_something_new(row) or (opening.is_in_a_table and _ends_a_table(rows, index)):
            return
        if row.text and not is_of_a_page(rows, index) and not stands_in_between(row):
            yield row


def _ends_a_table(rows: list[str], index: int) -> bool:
    """Whether "You may:" stands below a table, unlike "Week 2" in the middle of one."""
    cells = cells_of(rows, index)
    return len(cells) == 1 and side_of_items_below(cells[0].text) is not None


def _up_to_the_next_item(opening: Row, rows: Iterable[Row]) -> Iterator[Row]:
    """ "2. Rest" ends what "1. Avoid:" says, unless "1. Avoid:" has no other item."""
    has_an_item = not _is_a_heading(opening.text)
    is_like_its_items = False
    for row in rows:
        if opening.mark and row.style == opening.style:
            is_like_its_items = is_like_its_items or not has_an_item
            if not is_like_its_items:
                return
        has_an_item = has_an_item or bool(row.mark) or names_an_activity(row.text)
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
        if not first_item and _ends_a_sentence_of_its_own(row):
            return


def _ends_a_sentence_of_its_own(row: Row) -> bool:
    """ "drive for 2 weeks." and "Swim. You may walk.", unlike "Swim." in a list without marks."""
    is_no_item = row.text[:1].islower() or row.first_sentence != row.text
    return is_no_item and ends_what_is_above(row.text)


def _up_to_the_end(rows: Iterable[Row]) -> Iterator[Row]:
    for row in rows:
        yield row
        if ends_what_is_above(row.text):
            return
