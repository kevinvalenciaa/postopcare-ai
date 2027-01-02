"""Read a pasted table that has what to do in one column and what not to do in the other.

Only two things surely show the column of an item: the tabs between cells, and a tick or a cross
on the item itself. All other rows stay whole below both headings. A clinician can split a line by
hand, but nobody notices a "don't" that turned into a "do".
"""

from __future__ import annotations

import re
from itertools import dropwhile, groupby, takewhile
from operator import itemgetter
from typing import Iterable, Iterator, NamedTuple, Optional

from core.introductions import CROSSES, TICKS
from core.sheets.table_rows import bans_nothing, says_it_all
from core.sheets.wording import (
    is_a_sentence_of_advice,
    is_section_name,
    is_unfinished,
    is_written_like,
    only_gives_a_time,
    opens_a_list,
    says_what_to_do,
    sends_for_help,
)
from core.sides import Side, both_headings_in, side_of_heading, side_of_mark, without_marks
from core.warning_headings import names_warnings


class Cell(NamedTuple):
    text: str
    column: Optional[int]  # None for rows kept whole. Their text starts with all the headings


class Table(NamedTuple):
    headings: tuple[str, ...]
    cells: tuple[Cell, ...]
    length: int  # in lines of the sheet
    is_row_by_row: bool = False  # every cell is a whole row that says it all


_CAPITAL_INSIDE = re.compile(r"[a-z] (?=[A-Z][a-z])")  # "Use a walker Climb ladders"
_NEEDS_A_NAME = re.compile(r"\b(?:see|call|ask|tell)$", re.IGNORECASE)  # "until you see / Dr. Lee"
_BEFORE_A_MARK = re.compile(rf"(?<=\S)\s*(?=[{TICKS}{CROSSES}])")


def split_at_marks(row: str) -> list[str]:
    """ "✓ Walk ✗ Drive" as two items. In "Walk ✓ Drive ✗", the marks may follow their items."""
    items = _BEFORE_A_MARK.split(row)
    has_both_sides = {side_of_mark(item) for item in items} == set(Side)
    return items if has_both_sides and all(map(_has_words, items)) else [row]


def read_table(lines: list[str]) -> Optional[Table]:
    """The table that starts on the first line, if one does."""
    header = _tabbed_header(lines) or _header_on_one_line(lines[0]) or _stacked_header(lines)
    if header is None:
        return None
    rows = _rows_below(header, lines)
    cells = _cells_by_marks(header, rows) or _cells_by_tabs(header, rows)
    headings = tuple(map(without_marks, header.cells))
    return Table(headings, tuple(cells), header.length + len(rows)) if cells else None


class _Header(NamedTuple):
    cells: tuple[str, ...]
    length: int
    tabs: int = 0  # between the headings, if they say what every column is for
    is_stacked: bool = False  # one heading per line, so every item has its own line too

    @property
    def sides(self) -> tuple[Optional[Side], ...]:
        return tuple(map(side_of_heading, self.cells))

    @property
    def has_both_sides(self) -> bool:
        return set(self.sides) == set(Side)

    def above(self, rows: Iterable[str]) -> str:
        return "\n".join(map(_plain, filter(str.strip, [*self.cells, *rows])))


def _tabbed_header(lines: list[str]) -> Optional[_Header]:
    """ "DO<tab>DON'T", or two others that surely open a list: "Call us if:<tab>Call 911 if:"."""
    cells = tuple(lines[0].split("\t"))
    tabs = len(cells) - 1
    if not (tabs and all(map(_says_what_is_below, cells))):
        return None
    header = _Header(cells, length=1, tabs=tabs)
    goes_on_like_this = len(lines) > 1 and lines[1].count("\t") == tabs
    says_when = {only_gives_a_time(heading) for heading in cells}
    is_like_the_others = goes_on_like_this and len(says_when) == 1
    return header if header.has_both_sides or is_like_the_others else None


def _says_what_is_below(heading: str) -> bool:
    opens_a_known_list = opens_a_list(heading) and (
        only_gives_a_time(heading) or says_what_to_do(heading) or names_warnings(heading)
    )
    return side_of_heading(heading) is not None or opens_a_known_list


def _header_on_one_line(line: str) -> Optional[_Header]:
    headings = both_headings_in(line)
    return headings and _Header(headings, length=1)


def _stacked_header(lines: list[str]) -> Optional[_Header]:
    second = next((index for index, line in enumerate(lines[1:], 1) if line.strip()), None)
    if second is None:
        return None
    header = _Header((lines[0], lines[second]), length=second + 1, is_stacked=True)
    return header if header.has_both_sides else None


def _rows_below(header: _Header, lines: list[str]) -> list[str]:
    """Up to an empty line, unless the table goes on after it, or up to the next heading."""
    below = lines[header.length :]
    rows: list[str] = []
    for index, line in enumerate(below):
        is_gap = _is_empty(line) and _next_row(rows) != ""
        if is_gap and not _goes_on(rows, _next_paragraph(below[index:])):
            break
        if _is_next_heading(line, header, rows) or _is_time_of_next_table(below[index:]):
            break
        rows.append(line)
    while rows and _is_empty(rows[-1]):
        rows.pop()
    return rows


def _goes_on(rows: list[str], paragraph: list[str]) -> bool:
    """Whether the rows after an empty line are more of the table, going by the rows before it."""
    if not paragraph or _is_a_table_of_its_own(paragraph):
        return False
    first = paragraph[0]
    tabbed = next((row for row in paragraph if "\t" in row), None)
    if tabbed and tabbed.partition("\t")[0].rstrip().endswith(":"):  # "Daytime phone:<tab>555-0100"
        return False
    may_have_lost_its_tab = tabbed or _CAPITAL_INSIDE.search(first)
    comparable = [row for row in rows if may_have_lost_its_tab or "\t" not in row]
    return first == tabbed or any(_is_one_more_like(row, first) for row in comparable)


def _is_a_table_of_its_own(paragraph: list[str]) -> bool:
    """ "Medicine<tab>How much" above "Tylenol<tab>500 mg every 6 hours"."""
    headings, *rows = ([_plain(cell) for cell in row.split("\t")] for row in paragraph)
    is_regular = len(headings) > 1 and all(len(row) == len(headings) for row in rows)
    return (
        is_regular
        and bool(rows)
        and bans_nothing(headings, rows)
        and all(says_it_all(row, headings) for row in rows)
    )


def _is_one_more_like(row: str, following: str) -> bool:
    is_marked = side_of_mark(following) is not None
    if _is_empty(row) or (side_of_mark(row) is not None) != is_marked:
        return False
    is_for_the_table = is_marked or not sends_for_help(following)
    return is_for_the_table and is_written_like(following, _plain(row))


def _next_paragraph(lines: list[str]) -> list[str]:
    from_its_start = dropwhile(_is_empty, lines)
    return list(takewhile(lambda line: not _is_empty(line), from_its_start))


def _next_row(lines: list[str]) -> str:
    return next((line for line in lines if not _is_empty(line)), "")


def _is_time_of_next_table(lines: list[str]) -> bool:
    """ "Weeks 2 to 4" above another "DO<tab>DON'T"."""
    return only_gives_a_time(_plain(lines[0])) and _tabbed_header(lines[1:] or [""]) is not None


def _is_next_heading(line: str, header: _Header, rows: list[str]) -> bool:
    text = _plain(line)
    if _header_on_one_line(line):
        return True
    if "\t" in line:  # "Do not<tab>Do" below "Do<tab>Do not"
        return set(map(side_of_heading, line.split("\t"))) == set(Side)
    is_new_style = text.isupper() and not any(map(str.isupper, rows))
    is_section = is_section_name(text) and (header.tabs > 0 or is_new_style)
    return text.endswith(":") or is_section or bool(side_of_heading(text)) or names_warnings(text)


def _cells_by_marks(header: _Header, rows: list[str]) -> list[Cell]:
    """The items, if each one has a tick or a cross and the table uses both."""
    whole_rows = _with_wrapped_rows_joined(rows) if header.is_stacked else rows
    items = [item for row in whole_rows if row.strip() for item in _items(row)]
    sides = [side_of_mark(item) for item in items]
    if not (header.has_both_sides and set(sides) == set(Side) and all(map(_has_words, items))):
        return []
    return [Cell(item, header.sides.index(side)) for item, side in zip(items, sides)]


def _with_wrapped_rows_joined(rows: list[str]) -> list[str]:
    """ "your surgeon" joins "✗ Drive until you see"."""
    joined: list[str] = []
    for row in filter(str.strip, rows):
        if joined and not side_of_mark(row) and (_starts_small(row) or is_unfinished(joined[-1])):
            joined[-1] += f" {row.strip()}"
        else:
            joined.append(row)
    return joined


def _cells_by_tabs(header: _Header, rows: list[str]) -> list[Cell]:
    cells: list[Cell] = []
    whole_rows = with_split_cells_joined(header.tabs, rows)
    for shows_columns, group in groupby(_with_columns_checked(header, whole_rows), itemgetter(0)):
        some_rows = [row for _, row in group]
        if shows_columns:
            cells += [
                Cell(item, column)
                for row in some_rows
                for column, item in enumerate(row.split("\t"))
                if item.strip()
            ]
        else:
            cells.append(Cell(header.above(some_rows), None))
    return cells


def with_split_cells_joined(tabs: int, rows: list[str]) -> list[str]:
    """ "<tab>see your surgeon" joins the cell above it, "Drive until you"."""
    joined: list[str] = []
    for above, row in zip(["", *rows], rows):
        can_go_on = not _is_empty(above) and _has_all_tabs(tabs, joined[-1], row)
        if can_go_on and all(_cells_that_go_on(joined[-1], row)):
            pairs = zip(joined[-1].split("\t"), row.split("\t"))
            joined[-1] = "\t".join(f"{cell} {rest.strip()}".strip() for cell, rest in pairs)
        else:
            joined.append(row)
    return joined


def _has_all_tabs(tabs: int, *rows: str) -> bool:
    return tabs > 0 and all(row.count("\t") == tabs for row in rows)


def _cells_that_go_on(above: str, row: str) -> list[Optional[bool]]:
    """Whether each cell goes on with the one above it. None if that can't be told."""
    pairs = zip(above.split("\t"), row.split("\t"))
    return [_goes_on_with(cell.strip(), rest.strip()) for cell, rest in pairs if rest.strip()]


def _goes_on_with(cell: str, rest: str) -> Optional[bool]:
    is_cut_off = bool(cell) and (is_unfinished(cell) or _NEEDS_A_NAME.search(cell) is not None)
    if is_cut_off or (_starts_small(rest) and cell[:1].isupper()):
        return True
    return None if _starts_midway(rest) else False


def _with_columns_checked(header: _Header, rows: list[str]) -> Iterator[tuple[bool, str]]:
    """Each row, and whether its tabs show the columns. A row broken in two doesn't."""
    rows = [row for row in rows if row.strip()]
    empty_row = "\t" * header.tabs
    for above, row, below in zip([empty_row, *rows], rows, [*rows[1:], empty_row]):
        is_broken = _is_one_row(header, above, row) or _is_one_row(header, row, below)
        yield _fits(header, row) and not is_broken, row


def _is_one_row(header: _Header, above: str, row: str) -> bool:
    """Whether "14 days" may go on with a cell above it, "Take aspirin for"."""
    if _has_all_tabs(header.tabs, above, row):
        is_full = all(map(str.strip, row.split("\t")))
        go_on = _cells_that_go_on(above, row)
        return True in go_on or (None in go_on and not is_full)
    is_item = not row.strip()[:1].isalnum()
    is_paragraph = sends_for_help(row) or is_a_sentence_of_advice(row)
    has_all_tabs = row.count("\t") == header.tabs
    return _starts_midway(row) or not (has_all_tabs or is_item or is_paragraph)


def _fits(header: _Header, row: str) -> bool:
    items = row.split("\t")
    return (
        header.tabs > 0
        and len(items) == len(header.cells)
        and all(
            not item.strip() or (_has_words(item) and {side_of_mark(item), side} != set(Side))
            for item, side in zip(items, header.sides)
        )
    )


def _items(row: str) -> list[str]:
    return _BEFORE_A_MARK.split(row.strip())


def _plain(text: str) -> str:
    return " ".join(text.split())


def _is_empty(line: str) -> bool:
    return not line.strip() and "\t" not in line  # an empty row of a table still has its tabs


def _starts_small(row: str) -> bool:
    return row.strip()[:1].islower()


def _starts_midway(row: str) -> bool:
    return _starts_small(row) or row.strip()[:1].isdigit()


def _has_words(item: str) -> bool:
    return any(map(str.isalnum, item))
