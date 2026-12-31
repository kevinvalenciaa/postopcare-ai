"""Take out what a page break leaves between two rows of a table.

"Drive until", a page number, the clinic's name and "you see us" are one cell. Whatever could be
part of the table stays, so that the clinician reads the table as it was pasted.
"""

from __future__ import annotations

import re
from typing import NamedTuple, Optional

from core.sheets.page_rows import (
    MAX_ROWS_OF_A_BREAK,
    find_repeated,
    is_a_page_number,
    is_surely_letterhead,
    names_a_place,
)
from core.sheets.wording import is_unfinished

_IS_OF_MEDICINE = re.compile(
    r"\b(?:surgical|surgery|medical|medicine|health(?:care)?|hospital|clinics?|orthop(?:a)?edics?"
    r"|surgeons|physicians|institute)\b",
    re.IGNORECASE,
)
_NEEDS_A_NAME = re.compile(r"\b(?:see|call|ask|tell|visit|contact|at|to|from)$", re.IGNORECASE)


class WholeTables(NamedTuple):
    rows: list[str]
    page_furniture: list[str]


def with_tables_whole(rows: list[str]) -> WholeTables:
    kept: list[str] = []
    furniture: list[str] = []
    repeated = find_repeated(rows)
    index = 0
    while index < len(rows):
        header = _header_of_the_table_above(kept)
        gap = _Gap.below(rows, index) if header else None
        if gap and gap.is_inside(header, kept[-1], repeated):
            furniture += gap.furniture(header)
            index = gap.end + gap.has_the_header_again(header)
        else:
            kept.append(rows[index])
            index += 1
    return WholeTables(kept, furniture)


class _Gap:
    """Empty rows, page numbers and names, from a row of a table to the next row with tabs."""

    def __init__(self, rows: list[str], start: int, end: int) -> None:
        self._rows = rows
        self._names = [
            index
            for index in range(start, end)
            if rows[index].strip() and not is_a_page_number(rows, index)
        ]
        self._numbers = [index for index in range(start, end) if is_a_page_number(rows, index)]
        self.end = end

    @classmethod
    def below(cls, rows: list[str], start: int) -> Optional[_Gap]:
        for index in range(start, min(start + MAX_ROWS_OF_A_BREAK, len(rows))):
            row = rows[index]
            is_of_a_page = is_a_page_number(rows, index) or _is_a_name(row)
            if row.strip() and not is_of_a_page:
                return cls(rows, start, index) if index > start and "\t" in row else None
        return None

    def is_inside(self, header: str, above: str, repeated: set[int]) -> bool:
        below = "".join(self._rows[self.end + self.has_the_header_again(header) :][:1])
        if below.count("\t") != header.count("\t"):
            return False
        goes_on = _goes_on(above, below)
        if not (self._names or self._numbers):
            return goes_on
        may_end_a_cell = bool(self._names) and not goes_on and _has_an_open_cell(above)
        return not may_end_a_cell and all(
            self._is_of_a_page(name, repeated) for name in self._names
        )

    def _is_of_a_page(self, name: int, repeated: set[int]) -> bool:
        """Unlike "Fitness Center", which may be one more thing to avoid."""
        row = self._rows[name]
        is_beside_a_number = bool(self._numbers) or name in repeated
        is_the_clinic = _IS_OF_MEDICINE.search(row) or is_surely_letterhead(row)
        return is_beside_a_number or bool(is_the_clinic)

    def has_the_header_again(self, header: str) -> bool:
        return _plain(self._rows[self.end]) == _plain(header)

    def furniture(self, header: str) -> list[str]:
        rows = [_plain(self._rows[index]) for index in sorted(self._names + self._numbers)]
        return [*rows, _plain(header)] if self.has_the_header_again(header) else rows


def _is_a_name(row: str) -> bool:
    return is_surely_letterhead(row) or names_a_place(row)


def _header_of_the_table_above(kept: list[str]) -> Optional[str]:
    header = None
    for row in reversed(kept):
        if "\t" not in row:
            break
        header = row
    return header


def _has_an_open_cell(row: str) -> bool:
    """ "Drive until you see", which a name can end."""
    cells = map(str.strip, row.split("\t"))
    return any(is_unfinished(cell) or _NEEDS_A_NAME.search(cell) for cell in cells if cell)


def _goes_on(above: str, below: str) -> bool:
    """Whether the row below only has the rest of cells that stop in the middle."""
    pairs = [
        (cell.strip(), rest.strip())
        for cell, rest in zip(above.split("\t"), below.split("\t"))
        if rest.strip()
    ]
    return bool(pairs) and all(is_unfinished(cell) and rest[0].islower() for cell, rest in pairs)


def _plain(row: str) -> str:
    return " ".join(row.split())
