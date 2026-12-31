"""Read a table whose rows are times: "DO" and "DON'T" above "Week 1", "Walk" and "Drive"."""

from __future__ import annotations

from typing import NamedTuple, Optional

from core.page_details import MAX_ROWS_OF_A_BREAK
from core.sheets.other_tables import lost_its_tabs
from core.sheets.table_rows import says_when
from core.sheets.tables import Table, read_table, with_split_cells_joined
from core.sheets.wording import may_go_on, only_gives_a_time
from core.sides import Side, side_of_heading


class TableByTime(NamedTuple):
    parts: list[str | Table]  # "Week 1:", a table for it and an empty line, then the next time
    length: int  # in lines of the sheet


def read_table_by_time(lines: list[str]) -> Optional[TableByTime]:
    """The table that starts on the first line, if every row surely has its time in front."""
    corner, _, headings = lines[0].partition("\t")
    if corner.strip() or set(map(side_of_heading, headings.split("\t"))) != set(Side):
        return None
    tabs = lines[0].count("\t")
    length = _length(lines, tabs)
    rows = with_split_cells_joined(tabs, list(filter(str.strip, lines[1:length])))
    is_clear = bool(rows) and all(_has_its_time(row, tabs) for row in rows)
    if not is_clear or _goes_on(lines, length):
        return None
    parts: list[str | Table] = []
    for row in rows:
        time, _, cells = row.partition("\t")
        parts += [f"{time.strip().rstrip(':')}:", read_table([headings, cells]), ""]
    return TableByTime(parts, length)


def _length(lines: list[str], tabs: int) -> int:
    """Up to the last row with tabs. Below an empty line, a row needs its time to be one."""
    length = 1
    for index, line in enumerate(lines[1:], 1):
        if not line.strip():
            continue
        follows_a_gap = index > length
        if "\t" not in line or (follows_a_gap and not _has_its_time(line, tabs)):
            break
        length = index + 1
    return length


def _goes_on(lines: list[str], length: int) -> bool:
    """Whether more of the table may come: "Swimming", or one more week below it."""
    tabs = lines[0].count("\t")
    below = lines[length : length + MAX_ROWS_OF_A_BREAK]
    is_cut_off = bool("".join(below[:1]).strip()) and lost_its_tabs(lines[length - 1], below[0])
    return is_cut_off or any(_has_its_time(row, tabs) for row in below)


def _has_its_time(row: str, tabs: int) -> bool:
    """ "Week 1", unlike "2 weeks", which can mean from then on or until then."""
    time, *cells = map(str.strip, row.split("\t"))
    filled = list(filter(None, cells))
    has_all_cells = len(cells) == tabs and bool(filled) and not any(map(may_go_on, filled))
    return has_all_cells and only_gives_a_time(time) and says_when(time)
