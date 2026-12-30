"""One row of a sheet at a time, by its words alone: its mark, its text and what it starts."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Iterator, NamedTuple, Optional

from core.checks.sentence_ends import ENDS_A_SENTENCE, could_stand_in_between
from core.checks.subjects import subjects_in
from core.columns import with_marks_joined
from core.cut_donts import stops_in_a_dont
from core.headings import is_heading
from core.list_headings import (
    could_be_a_heading,
    is_unclear,
    names_an_activity,
    side_of_items_below,
)
from core.quantities import Measure, quantities
from core.warning_headings import names_warnings

MAX_ROWS_BELOW = 30  # of a heading
_MARK = re.compile(
    r"\s*(?P<mark>\(?(?:\d{1,2}|[a-zA-Z])[.)](?=\s)|[oOØüþûý](?=\s)|\d{1,2}(?=\s*\t)"
    r"|\[\s?[xX]?\]|[^\w\s(\"“'‘*\[]+(?=\s)|[^\w\s(\"“'‘*\[]|\*(?!\*))\s*"
)
_COUNTS = re.compile(r"\(?(?:\d+|[a-zA-Z])[.)]")
_SAYS_SOMETHING = re.compile(r"[^\W\d_]{2}")
_ENDS_IN_A_BAN = re.compile(
    r"\b(?:(?:not|\w+n['’]t|never|no|avoid)(?:\s+to)?|nobody\s+(?:may|can|should))$", re.IGNORECASE
)


class Row(NamedTuple):
    """A row, or one column of it in a table."""

    index: int
    column: int
    columns: int  # of its row. A heading with nothing but a tab in front of it is in no table
    start: int  # of the mark, in the row
    end: int
    mark: str
    text: str

    @property
    def is_in_a_table(self) -> bool:
        return self.columns > 1

    @property
    def style(self) -> str:
        return re.sub(r"[a-zA-Z](?=[.)])", "a", re.sub(r"\d+", "1", self.mark))

    @property
    def first_sentence(self) -> str:
        end = ENDS_A_SENTENCE.search(self.text)
        return self.text[: end.end()].rstrip() if end else self.text


def cells_of(rows: list[str], index: int) -> list[Row]:
    """The columns of a row that say something, or the whole row outside of a table."""
    cells = list(_split(rows, index, with_marks_joined(rows[index])))
    telling = [cell for cell in cells if _SAYS_SOMETHING.search(cell.text)] or cells[:1]
    if len(telling) > 1:
        return telling
    [alone] = telling
    in_front = rows[index][: alone.start].strip()  # "•" of "•<tab><tab>Drive"
    mark = f"{in_front} {alone.mark}".strip()
    return [alone._replace(columns=1, start=0, mark=mark)]


def row_below(heading: Row, rows: list[str], index: int) -> Row:
    """What stands in the column of a heading, or what a row starts with outside of a table."""
    row = rows[index]
    if heading.is_in_a_table and row.count("\t") == rows[heading.index].count("\t"):
        cell = _in_column(heading.column, _split(rows, index, row))  # "1<tab>Drive"
        if _SAYS_SOMETHING.search(cell.text):
            return cell
    cell = _in_column(heading.column, _split(rows, index, with_marks_joined(row)))
    says_nothing_here = not _SAYS_SOMETHING.search(cell.text)
    return cells_of(rows, index)[0] if says_nothing_here and not heading.is_in_a_table else cell


def _split(rows: list[str], index: int, row_in_columns: str) -> Iterator[Row]:
    start = 0
    cells = row_in_columns.split("\t")
    for column, cell in enumerate(cells):
        end = start + len(cell)
        yield _cell(rows[index], Row(index, column, len(cells), start, end, "", ""))
        start = end + 1


def _cell(row: str, place: Row) -> Row:
    text = row[place.start : place.end]
    mark = _MARK.match(text)
    end = mark.end() if mark else 0
    return place._replace(mark=text[:end].strip(), text=" ".join(text[end:].split()))


def _in_column(column: int, cells: Iterator[Row]) -> Row:
    empty = Row(-1, column, 1, 0, 0, "", "")
    return next((cell for cell in cells if cell.column == column), empty)


def stands_in_between(row: Row) -> bool:
    """ "Get well soon!" in the middle of a list, unlike "• Ride a bike." and "Ride a bike."."""
    return not row.mark and could_stand_in_between(row.text) and not row.text.endswith(".")


def is_the_next_section(row: Row, first: Optional[Row]) -> bool:
    """ "3. Driving" below a list with bullets."""
    is_another_kind = first is not None and first.mark and not _COUNTS.match(first.mark)
    return bool(is_another_kind) and _COUNTS.match(row.mark) is not None


@lru_cache(maxsize=4096)  # each row is below up to MAX_ROWS_BELOW headings
def starts_something_new(row: Row) -> bool:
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


def is_cut_off(text: str) -> bool:
    """ "Keep it dry. Try not to", whose rest can start with a capital."""
    return _ENDS_IN_A_BAN.search(text) is not None or stops_in_a_dont(text)
