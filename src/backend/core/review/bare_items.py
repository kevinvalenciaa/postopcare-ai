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
from core.quantities import quantities
from core.review.listed_items import all_items_of, split_into_cells
from core.review.plain_items import limits_a_dont
from core.review.written_out import says_whether_it_is_ok, sends_for_help
from core.wording import straight_quotes, word_stems

Words = frozenset[str]

_MARKS = re.compile(rf"[{TICKS}{CROSSES}]")
_LIST_MARK = re.compile(r"\W*(?:\d{1,2}[.)]\s+)?")
# Unlike "Driving: ask your surgeon" and "Driving (with help)", which say something about an item
_NEXT_ITEM = re.compile(r"[,;/&+•|]|\.(?=\s|$)|\b(?:and|or)\b", re.IGNORECASE)
_FILLERS = word_stems("a an the your go going use using do doing have having")
_TIME_OF_DAY = re.compile(
    r"(?:(?:in|at|the)\s+)*(?:mornings?|noon|afternoons?|evenings?|nights?|bedtime)", re.IGNORECASE
)
_NEVER_A_DONT = re.compile(
    r"(?:rest|relax|drink\s+(?:(?:plenty|lots)\s+of\s+)?(?:water|fluids))"
    r"(?:\s+(?:often|daily|(?:every|each|all)\s+day|a\s+lot|at\s+home))*",
    re.IGNORECASE,
)


def bare_items_in(text: str, replaced: Iterable[str]) -> tuple[str, ...]:
    """What a line names, if it says nothing else. Empty if any part of it says more.

    `replaced` has the tables and lists that lines were written in place of.
    """
    if _MARKS.search(text) or is_a_table(text) or says_whether_it_is_ok(text):
        return ()
    items = [_words_of(_name_of(item)) for each in replaced for item in all_items_of(each)]
    names = tuple(name for part in _parts_of(text) for name in _names_in(part, items))
    is_bare = all(_is_one_of(items, name) and _says_nothing_else(name) for name in names)
    return names if is_bare and not all(map(_NEVER_A_DONT.fullmatch, names)) else ()


def rows_without_marks(text: str) -> list[str]:
    """ "Chew gum" from "1. Chew gum." and "• Chew gum"."""
    rows = (_LIST_MARK.sub("", row, count=1).rstrip(" .:;,") for row in text.split("\n"))
    return list(filter(None, rows))


def _parts_of(text: str) -> Iterator[str]:
    parts = chain.from_iterable(map(_NEXT_ITEM.split, rows_without_marks(straight_quotes(text))))
    return (part.strip() for part in parts if _words_of(part))


def _names_in(part: str, items: Sequence[Words]) -> list[str]:
    return [part] if _is_one_of(items, part) else split_into_cells(part)


def _is_one_of(items: Sequence[Words], name: str) -> bool:
    return any(_words_of(name) <= item for item in items)


def _says_nothing_else(name: str) -> bool:
    """Unlike "Ibuprofen 600 mg" and "Ask your surgeon". "Lifting more than 10 lb" is a don't."""
    says_how_much = bool(quantities(name)) and not limits_a_dont(name)
    says_when = _TIME_OF_DAY.fullmatch(name) is not None
    return not (says_how_much or says_when or sends_for_help(name))


def _name_of(item: str) -> str:
    """ "Drive" from "Drive: 2 weeks"."""
    return item.partition(": ")[0]


def _words_of(name: str) -> Words:
    return word_stems(name) - _FILLERS
