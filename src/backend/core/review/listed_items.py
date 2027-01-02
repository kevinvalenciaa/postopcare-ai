"""The items of a table or a list that a reviewer rewrites, and which of them no line has any more.

"You may walk." settles a table with four activities, and nothing in it says that three are gone.
"""

from __future__ import annotations

import re
from itertools import chain
from typing import Iterable, Iterator, NamedTuple, Optional, Sequence

from core.answers import has_an_answer
from core.checks.mixed_sides import is_a_table
from core.columns import EMPTY_CELL, cells_in
from core.dont_lists import read_dont_list
from core.headings import TIME_WORDS
from core.introductions import CROSSES, TICKS
from core.list_headings import side_of_items_below, unclear_heading_of
from core.quantities import quantities
from core.sides import both_headings_in, is_a_lone_sign, is_below_both_headings, side_of_heading
from core.wording import content_words, straight_quotes, word_stems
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
_ALL_DAY = re.compile(r"all\s+(?:day|night)(?:\s+long)?\W*", re.IGNORECASE)
_ANSWERS_IN_FRONT = re.compile(
    r"(?:(?:yes|no|never|ok|okay|fine|sure|safe|allowed|permitted|avoid|wait"
    r"|not(?:\s+(?:ok|okay|allowed|permitted|safe|recommended))?"
    r"|do\s+not(?:\s+do)?(?:\s+(?:it|this))?)\b[\s,:;–—-]*)+",
    re.IGNORECASE,
)
_ASKS = re.compile(
    r"(?:how|when|what|which|who)\b.*|(?:can|may|should|do|does|is|are)\s+(?:i|we|it|this)\b.*|.*\?",
    re.IGNORECASE,
)
_THE_PATIENT = content_words("I me my")
_ANSWERS_BEHIND_IT = re.compile(r"(?:\s+(?:yes|no|ok))+\W*$", re.IGNORECASE)  # "Driving No Yes"
_ANSWERS = word_stems("yes no not ok okay allowed permitted")
_NEXT_IN_A_ROW = re.compile(r"[;,]\s+(?:(?:and|or)\s+)?|\s+(?:and|or)\s+", re.IGNORECASE)


class ItemsInNoLine(Exception):
    """A change would leave items of the old text in no line, and nobody has said that's right."""

    def __init__(self, items: tuple[str, ...]) -> None:
        super().__init__("Some items are in no line")
        self.items = items


class ListedItem(NamedTuple):
    text: str
    option: Optional[Option]  # the patients who read it. Empty: everyone


def items_of(text: str) -> tuple[str, ...]:
    """What a table or a list names. Empty if it is about one thing: a sentence to reword."""
    items = all_items_of(text)
    return items if len(items) > 1 or is_a_table(text) else ()


def all_items_of(text: str) -> tuple[str, ...]:
    """ "Walk" and "Drive: 2 weeks" from a table's cells, without headings and answers."""
    items: list[str] = []
    for cell in chain.from_iterable(map(_items_in, _rows_of_cells(straight_quotes(text)))):
        if not _SAYS_WHEN.fullmatch(cell):
            items.append(cell)
        elif items:
            items[-1] = f"{items[-1]}: {cell}"
    return tuple(dict.fromkeys(items))


def in_no_line(items: Iterable[ListedItem], lines: Sequence[Statement]) -> tuple[str, ...]:
    """The items that some of their patients would find in no single line."""
    lost = [item.text for item in items if not _is_in_one(item, _read_by_all_of(item, lines))]
    return tuple(dict.fromkeys(lost))


def _read_by_all_of(item: ListedItem, lines: Iterable[Statement]) -> list[Statement]:
    """The lines that nobody misses who read the item."""
    return [line for line in lines if line.option in (None, item.option)]


def _is_in_one(item: ListedItem, lines: Iterable[Statement]) -> bool:
    """Whether a line has all the words and amounts of the item."""
    name, *details = item.text.split(": ")
    details = [_without_answer(detail) if _says_when(detail) else detail for detail in details]
    words = frozenset().union(*map(_telling_words, [name, *details]))
    amounts = _amounts_in(item.text)
    return any(
        words <= word_stems(line.text) and amounts <= _amounts_in(line.text) for line in lines
    )


def _telling_words(part: str) -> frozenset[str]:
    """What a line has to say about it, however it is put. Common words only if it has no others."""
    if _is_only_a_question(part):
        return frozenset()
    needs_no_words = _amounts_in(part) or _is_a_heading(part)
    common_words = frozenset() if needs_no_words else word_stems(part)
    return (content_words(part) or common_words) - _ANSWERS


def _is_only_a_question(cell: str) -> bool:
    """ "Can I do it?" above a column, unlike "Can I drive?"."""
    return content_words(cell) <= _THE_PATIENT and _ASKS.fullmatch(cell) is not None


def _amounts_in(text: str) -> frozenset[tuple]:
    return frozenset((each.measure, each.low, each.high) for each in quantities(text))


def _items_in(cells: Iterable[str]) -> list[str]:
    """ "Walk" and "Drive: Not for 2 weeks" from the cells of a row."""
    items: list[str] = []
    for cell in cells:
        if items and _says_when(cell) and not _SAYS_WHEN.fullmatch(items[-1]):
            items[-1] = f"{items[-1]}: {cell}"
        elif _says_something(cell):
            items.append(cell)
    return items


def _rows_of_cells(text: str) -> Iterator[list[str]]:
    lost_its_columns = is_below_both_headings(text)
    for row in _rows_with_items(text):
        cells = [cell for part in _MARKS.split(row) for cell in cells_in(part)]
        if lost_its_columns:
            cells = [each for cell in cells for each in split_into_cells(cell)]
        yield [_ANSWERS_BEHIND_IT.sub("", cell).strip(" .:;,") for cell in cells]


def split_into_cells(cell: str) -> list[str]:
    """ "Rest often" and "Lift a child" from "Rest often Lift a child"."""
    return [cell] if _is_a_heading(cell) else _NEXT_CELL.split(cell)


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


def _says_when(cell: str) -> bool:
    """ "2 weeks" and "Not for 2 weeks", unlike "OK today", which leaves nothing to wait for."""
    when = _without_answer(cell)
    names_a_time = _SAYS_WHEN.fullmatch(when) or _ALL_DAY.fullmatch(when)
    return names_a_time is not None and not _names_no_item(when)


def _without_answer(cell: str) -> str:
    answer = _ANSWERS_IN_FRONT.match(cell)
    return cell[answer.end() :] if answer else cell


def _names_no_item(cell: str) -> bool:
    return bool(_HEADS_A_COLUMN.fullmatch(cell) or _STARTS_NOW.fullmatch(cell))


def _says_something(cell: str) -> bool:
    is_empty = cell in ("", EMPTY_CELL)
    return not (is_empty or is_a_lone_sign(cell) or _names_no_item(cell) or _is_a_heading(cell))


def _is_a_heading(cell: str) -> bool:
    if has_an_answer(cell):  # "Pets in bed: No"
        return False
    nearest = cell.rpartition(": ")[2]
    is_for_one_side = side_of_heading(nearest) or side_of_items_below(cell)
    return is_for_one_side is not None or both_headings_in(nearest) is not None
