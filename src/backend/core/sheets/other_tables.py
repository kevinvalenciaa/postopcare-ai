"""Read a pasted table whose headings don't say what is OK and what isn't.

"Lifting<tab><tab>✓" below "Activity<tab>Yes<tab>No" turns into its opposite without its column. So
such a table stays whole, with its tabs, for the clinician to write out. It only goes row by row if
every row says it all: see core/sheets/table_rows.py.
"""

from __future__ import annotations

import re
from typing import Optional

from core.columns import cells_in, is_in_columns
from core.sheets.table_rows import (
    bans_nothing,
    is_surely_a_row,
    line_of,
    says_it_all,
    with_times_for_ticks,
)
from core.sheets.tables import Cell, Table
from core.sheets.wording import (
    ends_sentence,
    is_section_name,
    is_title,
    is_unfinished,
    opens_a_list,
    sends_for_help,
)
from core.sides import side_of_heading

_NUMBER_OR_DATE = re.compile(
    r"\d{3}[-. ]\d{4}\b|\b\d{1,2}/\d{1,2}\b"
)  # a phone number, or 3/14
_PAGE = re.compile(r"\bpage \d", re.IGNORECASE)
_WIDE_GAP = re.compile(r"(?<=[^\s.:!?])[ ]{3,}(?=\S)")
_LIST_MARK = re.compile(r"\s*(?:[^\w\s\"'“‘(]|\d{1,2}[.)])")


def read_other_table(lines: list[str]) -> Optional[Table]:
    """The table that starts on the first line, if one does."""
    has_tabs = "\t" in lines[0]
    lines = _with_tabs(lines)
    if not is_in_columns(lines[0]):
        return None
    rows = lines[: _length(lines)]
    if _is_a_line_of_its_own(rows):
        return None
    cells = _cells_of(rows, has_tabs)
    return _read_row_by_row(cells) or Table((), (Cell(_whole(cells), None),), len(rows))


def _with_tabs(lines: list[str]) -> list[str]:
    """A PDF can have spaces between its columns. One such row alone is no table."""
    if len(lines) > 1 and all(
        is_in_columns(_WIDE_GAP.sub("\t", line)) for line in lines[:2]
    ):
        return [_WIDE_GAP.sub("\t", line) for line in lines]
    return lines


def _length(lines: list[str]) -> int:
    """Up to an empty line, or up to a row that starts something else."""
    for index, (above, line) in enumerate(zip(lines, lines[1:]), 1):
        if not line.strip() or not (is_in_columns(line) or _lost_its_tabs(above, line)):
            return index
    return len(lines)


def _lost_its_tabs(above: str, row: str) -> bool:
    """ "see your surgeon" goes on with a cell, and "Swimming" may be one more row."""
    text = " ".join(row.split())
    if text[0].islower() or is_unfinished(above):
        return True
    is_a_heading = (
        is_section_name(text) or opens_a_list(text) or side_of_heading(text) is not None
    )
    is_text = ends_sentence(text) or _LIST_MARK.match(row) or sends_for_help(text)
    return not (is_a_heading or is_text)


def _is_a_line_of_its_own(rows: list[str]) -> bool:
    """ "Oakwood Surgical Center<tab>Page 1", a line that every printed page has."""
    cells = cells_in(rows[0])
    return len(rows) == 1 and any(
        is_title(cell) or _PAGE.search(cell) or _NUMBER_OR_DATE.search(cell)
        for cell in cells
    )


def _cells_of(rows: list[str], has_tabs: bool) -> list[list[str]]:
    """The cells of every row. Tabs also show which ones at the end of a row are empty."""
    header = rows[0]
    columns = (
        header.count("\t") + 1 if header.startswith("\t") else len(cells_in(header))
    )
    cells = [cells_in(row, columns) for row in rows]
    is_clear = has_tabs and not any(row.startswith("\t") for row in rows)
    return [row + [""] * (columns - len(row)) for row in cells] if is_clear else cells


def _whole(rows: list[list[str]]) -> str:
    return "\n".join("\t".join(row).rstrip() for row in rows)


def _read_row_by_row(rows: list[list[str]]) -> Optional[Table]:
    if any(len(row) != len(rows[0]) for row in rows):
        return None
    if is_surely_a_row(rows[0]):
        return _table_of([], rows) if all(map(says_it_all, rows)) else None
    headings = rows[0]
    below = [with_times_for_ticks(row, headings) for row in rows[1:]]
    is_clear = bans_nothing(headings, below) and all(
        says_it_all(row, headings) for row in below
    )
    return _table_of(headings, below) if is_clear and below else None


def _table_of(headings: list[str], rows: list[list[str]]) -> Table:
    lines = tuple(Cell(line_of(row, headings or None), None) for row in rows)
    return Table(tuple(filter(None, headings)), lines, len(rows) + bool(headings), True)
