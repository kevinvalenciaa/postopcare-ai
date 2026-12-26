"""Read a pasted table that has what to do in one column and what not to do in the other.

Only two things surely show the column of an item: the tabs between cells, and a tick or a cross
on the item itself. All other rows stay whole below both headings. A clinician can split a line by
hand, but nobody notices a "don't" that turned into a "do".
"""

from __future__ import annotations

import re
from enum import StrEnum, auto
from itertools import groupby
from operator import itemgetter
from typing import Iterable, Iterator, NamedTuple, Optional

from core.introductions import CROSSES, TICKS
from core.sheets.wording import (
    ends_sentence,
    is_a_sentence_of_advice,
    is_section_name,
    is_unfinished,
    opens_a_list,
    sends_for_help,
)
from core.warning_headings import names_warnings
from core.wording import straight_quotes


class Side(StrEnum):
    do = auto()
    dont = auto()


class Cell(NamedTuple):
    text: str
    column: Optional[int]  # None for rows kept whole. Their text starts with all the headings


class Table(NamedTuple):
    headings: tuple[str, ...]
    cells: tuple[Cell, ...]
    length: int  # in lines of the sheet


_DO = (
    r"(?:do'?s?|(?:ok(?:ay)?|allowed|permitted|safe|recommended)(?: to do)?"
    r"|(?:(?:what|things|activities) )?you (?:may|can)(?: do)?"
    r"|(?:what|things|activities) to do|(?:safe|allowed) activities)"
)
_DONT = (
    r"(?:don'?t'?s?(?: do)?|dont's|do not(?: do)?|never|avoid"
    r"|not (?:ok(?:ay)?|allowed|permitted|safe|recommended)(?: to do)?|not yet|off limits|forbidden"
    r"|(?:(?:what|things|activities) )?you (?:may not|cannot|can not|can't|should not|shouldn't)"
    r"(?: do)?|(?:what|things|activities) (?:to avoid|not to do))"
)
_MARK = rf"[{TICKS}{CROSSES}]"


def _heading(words: str, words_with_a_mark: str, mark: str) -> str:
    """ "DO", "✓ DO", "DO ✓", or only "✓". Forms use "Yes" and "No", so those need their mark."""
    any_mark = f"[{TICKS}{mark}]"  # ticks can be bullets, but "✗ DO" is unclear
    return (
        rf"(?:(?:{any_mark}\s*)?{words}\s*:?(?:\s*{any_mark})?"
        rf"|[{mark}]\s*{words_with_a_mark}\s*:?|{words_with_a_mark}\s*[{mark}]|[{mark}])"
    )


_DO_HEADING = _heading(_DO, "yes", TICKS)
_DONT_HEADING = _heading(_DONT, "no", CROSSES)
_HEADING_OF = {
    Side.do: re.compile(_DO_HEADING, re.IGNORECASE),
    Side.dont: re.compile(_DONT_HEADING, re.IGNORECASE),
}
_BETWEEN = r"(?:\s*[/|]\s*|\s+)"
_BOTH_HEADINGS = [
    re.compile(rf"({one}){_BETWEEN}({other})", re.IGNORECASE)
    for one, other in ((_DO_HEADING, _DONT_HEADING), (_DONT_HEADING, _DO_HEADING))
]


def side_of_heading(text: str) -> Optional[Side]:
    """ "✓ OK to do" and "Not allowed", by their words. A mark only counts where there are none."""
    plain = _plain(straight_quotes(text))
    return next((side for side, heading in _HEADING_OF.items() if heading.fullmatch(plain)), None)


def side_of_mark(text: str) -> Optional[Side]:
    """The side of an item by the tick or the cross in front of it."""
    mark = text.strip()[:1]
    if not mark or mark not in TICKS + CROSSES:
        return None
    return Side.do if mark in TICKS else Side.dont


def has_a_cross(text: str) -> bool:
    return any(mark in text for mark in CROSSES)


def without_marks(heading: str) -> str:
    """ "OK to do" from "✓ OK to do". A heading that is only a mark stays."""
    return heading.strip(f" {TICKS}{CROSSES}") or heading.strip()


_BEFORE_A_MARK = re.compile(rf"(?<=\S)\s*(?={_MARK})")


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
        headings = ("\n" if self.is_stacked else " ").join(filter(None, map(_plain, self.cells)))
        return "\n".join([headings, *map(_plain, filter(str.strip, rows))])


def _tabbed_header(lines: list[str]) -> Optional[_Header]:
    """ "DO<tab>DON'T", or two others that open a list: "Call us if:<tab>Call 911 if:"."""
    cells = tuple(lines[0].split("\t"))
    tabs = len(cells) - 1
    if tabs and all(side_of_heading(cell) or opens_a_list(cell) for cell in cells):
        header = _Header(cells, length=1, tabs=tabs)
        goes_on_like_this = len(lines) > 1 and lines[1].count("\t") == tabs
        return header if header.has_both_sides or goes_on_like_this else None
    header = _Header(cells, length=1)  # "Activity<tab>OK<tab>Not OK"
    return header if set(Side) <= set(header.sides) else None


def _header_on_one_line(line: str) -> Optional[_Header]:
    plain = _plain(line)
    is_one_cell = "  " not in line.strip()
    if is_one_cell and side_of_heading(plain):  # "DON'T DO"
        return None
    matches = (both.fullmatch(straight_quotes(plain)) for both in _BOTH_HEADINGS)
    match = next(filter(None, matches), None)
    return match and _Header(tuple(plain[slice(*match.span(n))] for n in (1, 2)), length=1)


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
        if is_gap and not _goes_on(header, rows, _next_row(below[index:])):
            break
        if _is_next_heading(line, header, rows):
            break
        rows.append(line)
    while rows and _is_empty(rows[-1]):
        rows.pop()
    return rows


def _goes_on(header: _Header, rows: list[str], row: str) -> bool:
    """Whether a row after an empty line has the same tabs, or all rows have such a line between."""
    if header.tabs:
        return row.count("\t") == header.tabs
    is_spaced = _is_empty(rows[0]) and not any(map(_are_close, rows, rows[1:]))
    is_like_the_first = ends_sentence(_next_row(rows))
    is_paragraph = sends_for_help(row) or (is_a_sentence_of_advice(row) and not is_like_the_first)
    return is_spaced and (side_of_mark(row) is not None or not is_paragraph)


def _are_close(row: str, following: str) -> bool:
    return not (_is_empty(row) or _is_empty(following))


def _next_row(lines: list[str]) -> str:
    return next((line for line in lines if not _is_empty(line)), "")


def _is_next_heading(line: str, header: _Header, rows: list[str]) -> bool:
    text = _plain(line)
    if _header_on_one_line(line):
        return True
    if "\t" in line:
        return False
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
    for shows_columns, group in groupby(_with_columns_checked(header, rows), itemgetter(0)):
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


def _with_columns_checked(header: _Header, rows: list[str]) -> Iterator[tuple[bool, str]]:
    """Each row, and whether its tabs show the columns. A row broken in two doesn't."""
    rows = [row for row in rows if row.strip()]
    empty_row = "\t" * header.tabs
    for above, row, below in zip([empty_row, *rows], rows, [*rows[1:], empty_row]):
        is_broken = _is_one_row(header, above, row) or _is_one_row(header, row, below)
        yield _fits(header, row) and not is_broken, row


def _is_one_row(header: _Header, above: str, row: str) -> bool:
    """Whether "14 days" may go on with a cell above it, "Take aspirin for"."""
    has_all_tabs = row.count("\t") == header.tabs
    if has_all_tabs and above.count("\t") == header.tabs:
        return False
    is_item = not row.strip()[:1].isalnum()
    is_paragraph = sends_for_help(row) or is_a_sentence_of_advice(row)
    starts_midway = _starts_small(row) or row.strip()[:1].isdigit()
    return starts_midway or not (has_all_tabs or is_item or is_paragraph)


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


def _has_words(item: str) -> bool:
    return any(map(str.isalnum, item))
