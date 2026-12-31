"""The items of a table or a list that a reviewer rewrites, and which of them no line has any more.

"You may walk." settles a table with four activities, and nothing in it says that three are gone.
"""

from __future__ import annotations

import re
from typing import Iterable, NamedTuple, Optional, Sequence

from core.answers import has_an_answer
from core.checks.mixed_sides import is_a_table
from core.columns import EMPTY_CELL, cells_in
from core.dont_lists import read_dont_list
from core.headings import TIME_WORDS
from core.introductions import CROSSES, TICKS
from core.list_headings import side_of_items_below, unclear_heading_of
from core.quantities import quantities
from core.sides import both_headings_in, is_a_lone_sign, is_below_both_headings, side_of_heading
from core.wording import content_words, straight_quotes
from db.models import Option, Statement

_MARKS = re.compile(rf"[{TICKS}{CROSSES}]\ufe0f?")
# "Rest often Lift a child", where a table without its columns had two cells
_NEXT_CELL = re.compile(r"(?<=[a-z.,)])\s+(?=[A-Z][a-z])")
_HEADS_A_COLUMN = re.compile(
    r"(?:activit(?:y|ies)|items?|when|what|time|how\s+long|instructions?|notes?|comments?"
    r"|(?:is\s+it\s+)?(?:ok|okay|allowed)\??)\W*",
    re.IGNORECASE,
)
_STARTS_NOW = re.compile(r"(?:today|now|right\s+away|any\s*time)\W*", re.IGNORECASE)
_SAYS_WHEN = re.compile(
    rf"(?:{TIME_WORDS}|(?:after|before|until|once|when|from|for|not\s+(?:until|before))\b.*)\W*",
    re.IGNORECASE,
)
_ANSWERS_BEHIND_IT = re.compile(r"(?:\s+(?:yes|no|ok))+\W*$", re.IGNORECASE)  # "Driving No Yes"
_ANSWERS = content_words("yes okay allowed permitted")
_NEXT_IN_A_ROW = re.compile(r"[;,]\s+(?:(?:and|or)\s+)?|\s+(?:and|or)\s+", re.IGNORECASE)


class ItemsInNoLine(Exception):
    """A change would leave items of the old text in no line, and nobody has said that's right."""

    def __init__(self, items: tuple[str, ...]) -> None:
        super().__init__("Some items are in no line")
        self.items = items


class ListedItem(NamedTuple):
    text: str
    option: Optional[Option]  # the patients who read it. Empty: everyone


class _Said(NamedTuple):
    """What has to be in a line, however it is put: "driving" and "2 weeks"."""

    words: frozenset[str]
    amounts: frozenset[tuple]


def items_of(text: str) -> tuple[str, ...]:
    """ "Walk" and "Drive: 2 weeks" from a table's cells, without headings and answers.

    None if the text names a single thing and isn't a table. It is a sentence to reword then.
    """
    items: list[str] = []
    for cell in filter(_says_something, _cells_of(straight_quotes(text))):
        if not _SAYS_WHEN.fullmatch(cell):
            items.append(cell)
        elif items:
            items[-1] = f"{items[-1]}: {cell}"
    return tuple(dict.fromkeys(items)) if len(items) > 1 or is_a_table(text) else ()


def in_no_line(items: Iterable[ListedItem], lines: Sequence[Statement]) -> tuple[str, ...]:
    """The items that some of their patients would find in no single line."""
    lost = [item.text for item in items if not _is_in_one(item, _read_by_all_of(item, lines))]
    return tuple(dict.fromkeys(lost))


def _read_by_all_of(item: ListedItem, lines: Iterable[Statement]) -> list[Statement]:
    """The lines that nobody misses who read the item."""
    return [line for line in lines if line.option in (None, item.option)]


def _is_in_one(item: ListedItem, lines: Iterable[Statement]) -> bool:
    """Whether a line has all the words and amounts of the item."""
    wanted = _said_in(item.text)
    said = (_said_in(line.text) for line in lines)
    return any(wanted.words <= each.words and wanted.amounts <= each.amounts for each in said)


def _said_in(text: str) -> _Said:
    amounts = frozenset((each.measure, each.low, each.high) for each in quantities(text))
    return _Said(content_words(text) - _ANSWERS, amounts)


def _cells_of(text: str) -> list[str]:
    rows = _rows_with_items(text)
    cells = [cell for row in rows for part in _MARKS.split(row) for cell in cells_in(part)]
    if is_below_both_headings(text):
        cells = [each for cell in cells if not _is_a_heading(cell) for each in _NEXT_CELL.split(cell)]
    return [_ANSWERS_BEHIND_IT.sub("", cell).strip(" .:;,") for cell in cells]


def _rows_with_items(text: str) -> Sequence[str]:
    heading, *rows = text.split("\n")
    if is_a_table(text) or _MARKS.search(text):
        return [heading, *rows]
    unclear = unclear_heading_of(text)
    if unclear is not None:
        items = rows or [text.partition(f"{unclear}: ")[2]]
        return items if len(items) > 1 else _NEXT_IN_A_ROW.split(items[0])
    if rows:
        return [heading, *rows]
    in_a_row = read_dont_list(text)
    return in_a_row.items if in_a_row else [heading]


def _says_something(cell: str) -> bool:
    names_no_item = _HEADS_A_COLUMN.fullmatch(cell) or _STARTS_NOW.fullmatch(cell)
    is_empty = cell in ("", EMPTY_CELL)
    return not (is_empty or is_a_lone_sign(cell) or names_no_item or _is_a_heading(cell))


def _is_a_heading(cell: str) -> bool:
    if has_an_answer(cell):  # "Pets in bed: No"
        return False
    nearest = cell.rpartition(": ")[2]
    is_for_one_side = side_of_heading(nearest) or side_of_items_below(cell)
    return is_for_one_side is not None or both_headings_in(nearest) is not None
