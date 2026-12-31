"""Lines that only name items of a table or an unclear list that they were written in place of.

"Chew gum" doesn't say whether that is OK. Patients would find it under "Do", whatever the table
said. Only the table shows that such a line is a row of it and not an instruction.
"""

from __future__ import annotations

import re
from itertools import chain
from typing import Iterable, Iterator, Sequence

from core.checks.mixed_sides import is_a_table
from core.introductions import CROSSES, TICKS
from core.quantities import NUMBER, Measure, quantities
from core.review.listed_items import all_items_of, split_into_cells
from core.review.plain_items import only_names_something
from core.review.written_out import (
    allows,
    goes_on_from,
    says_ok,
    says_whether_it_is_ok,
    sends_for_help,
)
from core.wording import straight_quotes, word_stems

Words = frozenset[str]

_MARKS = re.compile(rf"[{TICKS}{CROSSES}]")
_LIST_MARK = re.compile(r"\W*(?:\d{1,2}[.)]\s+)?")
# Unlike "Driving: ask your surgeon" and "Driving (with help)", which say something about an item
_BETWEEN_ITEMS = r"(?:[,;/&+•|]|\.(?=\s|$)|\b(?:and|or)\b)"
_NEXT_ITEM = re.compile(_BETWEEN_ITEMS, re.IGNORECASE)
_FILLERS = word_stems("a an the your go going use using do doing have having")
_TIME_OF_DAY = re.compile(
    r"(?:(?:in|at|the)\s+)*(?:mornings?|noon|afternoons?|evenings?|nights?|bedtime)", re.IGNORECASE
)
_WOUND = r"(?:cuts?|incisions?|wounds?|stitches|staples|bandages?|dressings?|splint|cast|skin)"
_OFTEN = r"(?:\s+(?:often|daily|(?:every|each|all)\s+day|a\s+lot|at\s+home))*"
# Unlike "Keep a pillow under your knee" and "Take short walks", which some patients must not do
_NEVER_A_DONT = re.compile(
    rf"(?:rest|relax|drink\s+(?:(?:plenty|lots)\s+of\s+)?(?:water|fluids)){_OFTEN}"
    r"|get\s+(?:enough|(?:plenty|lots)\s+of)\s+(?:rest|sleep)"
    rf"|wash\s+your\s+hands{_OFTEN}"
    rf"(?:\s+(?:before\s+and\s+after|before|after)\s(?:(?!{_BETWEEN_ITEMS}).)+)?"
    r"|keep\s+(?:all\s+)?your\s+(?:follow-up\s+)?(?:visits?|appointments?)"
    rf"|keep\s+(?:your|the)\s+{_WOUND}\s+(?:clean|dry|clean\s+and\s+dry|dry\s+and\s+clean)"
    rf"(?:\s+for\s+(?:the\s+(?:first|next)\s+)?{NUMBER}\s+(?:hours?|days?|weeks?))?",
    re.IGNORECASE,
)


def bare_items_in(text: str, replaced: Iterable[str]) -> tuple[str, ...]:
    """What a line names, if it says nothing else. Empty if any part of it says more.

    `replaced` has the tables and lists that lines were written in place of.
    """
    if _MARKS.search(text) or is_a_table(text) or says_whether_it_is_ok(text):
        return ()
    items = _names_of_items(replaced)
    names = tuple(name for part in _parts_of(text) for name in _names_in(part, items))
    unclear = [name for name in names if not _NEVER_A_DONT.fullmatch(name)]
    is_bare = all(_is_one_of(items, name) and _says_nothing_else(name) for name in unclear)
    return names if unclear and is_bare else ()


def leaves_a_row_open(text: str, replaced: Iterable[str]) -> bool:
    """ "Walk: OK" above "Drive", which may come from below "No"."""
    rows = [row for row in text.split("\n") if row and not row.endswith(":")]
    if not any(map(says_ok, rows)) or all(map(allows, rows)):
        return False
    first, *below = rows
    if not says_ok(first):
        return True
    items = _names_of_items(replaced)
    if _is_one_of(items, _name_of(first)) or only_names_something(_name_of(first)):
        return not all(_only_limits(row, first, items) for row in below)
    # "At home: OK" is a heading, unless a row below it speaks for itself
    return any(says_whether_it_is_ok(row) and not goes_on_from(first, row) for row in below)


def _only_limits(row: str, first: str, items: Sequence[Words]) -> bool:
    """ "- no soap on the cut" below "Showering: OK", unlike "- Drive" and "- Do not drive"."""
    others = [item for item in items if not item <= _words_of(_name_of(first))]
    names_another = only_names_something(_LIST_MARK.sub("", row, count=1)) or any(
        item <= _words_of(row) for item in others
    )
    return goes_on_from(first, row) and not names_another


def rows_without_marks(text: str) -> list[str]:
    """ "Chew gum" from "1. Chew gum." and "• Chew gum"."""
    rows = (_LIST_MARK.sub("", row, count=1).rstrip(" .:;,") for row in text.split("\n"))
    return list(filter(None, rows))


def _parts_of(text: str) -> Iterator[str]:
    rows = rows_without_marks(straight_quotes(text))
    parts = chain.from_iterable(map(_split_at_items, rows))
    return (part.strip() for part in parts if _words_of(part))


def _split_at_items(row: str) -> list[str]:
    """ "Keep the bandage clean and dry" is one."""
    return [row] if _NEVER_A_DONT.fullmatch(row) else _NEXT_ITEM.split(row)


def _names_in(part: str, items: Sequence[Words]) -> list[str]:
    return [part] if _is_one_of(items, part) else split_into_cells(part)


def _is_one_of(items: Sequence[Words], name: str) -> bool:
    return any(_words_of(name) <= item for item in items)


def _says_nothing_else(name: str) -> bool:
    """Unlike "Ibuprofen 600 mg" and "Ask your surgeon". "Sit for 3 hours" may be a don't."""
    says_how_much = any(
        amount.measure is Measure.dose or amount.is_rate for amount in quantities(name)
    )
    says_when = _TIME_OF_DAY.fullmatch(name) is not None
    return not (says_how_much or says_when or sends_for_help(name))


def _names_of_items(replaced: Iterable[str]) -> list[Words]:
    return [_words_of(_name_of(item)) for each in replaced for item in all_items_of(each)]


def _name_of(item: str) -> str:
    """ "Drive" from "Drive: 2 weeks"."""
    return item.partition(": ")[0]


def _words_of(name: str) -> Words:
    words = word_stems(name) - _FILLERS
    return words - {"car"} or words  # "Driving a car", but also "Using a car"
