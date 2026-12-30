"""One row of a sheet at a time, by its words alone: its mark, its text and what it starts."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import NamedTuple, Optional

from core.checks.sentence_ends import ENDS_A_SENTENCE
from core.checks.subjects import subjects_in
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
_MARK = re.compile(r"\s*(?P<mark>[^\w\s(\"“'‘*]|\*(?!\*)|(?:o|\d{1,2}[.)])(?=\s))\s*")
_NUMBER = re.compile(r"\d+[.)]")
_ENDS_IN_A_BAN = re.compile(
    r"\b(?:(?:not|\w+n['’]t|never|no|avoid)(?:\s+to)?|nobody\s+(?:may|can|should))$", re.IGNORECASE
)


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


def read_row(rows: list[str], index: int, column: int) -> Row:
    cells = rows[index].split("\t")
    cell = cells[column].strip() if column < len(cells) else ""
    mark = _MARK.match(cell)
    end = mark.end() if mark else 0
    return Row(index, column, cell[:end].strip(), cell[end:])


def is_the_next_section(row: Row, first: Optional[Row]) -> bool:
    """ "3. Driving" below a list with bullets."""
    is_another_kind = first is not None and first.mark and not _NUMBER.match(first.mark)
    return bool(is_another_kind) and _NUMBER.match(row.mark) is not None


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
