"""A list of don'ts that is one line of a guide: "Do not:" above "Drive" and "Swim".

A sheet's list stays in one line when its layout doesn't show where the list ends.
"""

from __future__ import annotations

import re
from typing import NamedTuple, Optional

from core.introductions import CROSSES, STEP, TICKS, speaks_for_itself
from core.list_headings import only_names_a_subject, side_of_items_below
from core.sides import Side, side_of_heading
from core.wording import straight_quotes

_ENDS_A_SENTENCE = re.compile(r"[.!?]\W*$")
_ITEM_BREAK = re.compile(rf"(?<=[.!?])\s+|[;:]\s+|\s+(?=[{TICKS}]\s*\w|[-–•·]\s)")
_STEP = re.compile(STEP, re.IGNORECASE)  # "Avoid: baths; take showers"
_NUMBERS_A_STEP = re.compile(r"\W*step\s+\d", re.IGNORECASE)  # nobody counts don'ts like this
# "Do not: drive for 6 weeks. We'll talk about it." and "... Check with your insurance."
_EXPLAINS = re.compile(
    r"\W*(?:check|and|or|but)\b|.*\b(?:you|we|it|this|that|these|they|is|are|will|can|may)\b",
    re.IGNORECASE,
)


class DontList(NamedTuple):
    heading: str
    items: tuple[str, ...]
    is_clear: bool  # nothing in it reads like a rule of its own

    @property
    def single_donts(self) -> list[str]:
        """ "Do not: Drive" and "Do not: Swim"."""
        heading = _without_its_subject(self.heading.rstrip(" :"))
        colon = "" if heading[-1] in CROSSES else ":"
        return [f"{heading}{colon} {item}" for item in self.items]


def read_dont_list(text: str) -> Optional[DontList]:
    rows = straight_quotes(text).split("\n")
    for index, row in enumerate(rows):
        below = tuple(rows[index + 1 :])
        if below and _is_a_heading(row):
            is_clear = index == 0 and not any(map(_reads_like_a_rule, below))
            return DontList(row, below, is_clear)
        if in_a_row := _list_in_a_row(row):
            is_clear = in_a_row.is_clear and rows == [row]
            return in_a_row._replace(is_clear=is_clear)
    return None


def _list_in_a_row(row: str) -> Optional[DontList]:
    """ "Do not: drive; swim." or "Do not: Lift: children", but not a don't with its reason."""
    words = row.split(": ")
    headings = (": ".join(words[:end]) for end in range(1, len(words)))
    heading = next(filter(_is_a_heading, headings), None)
    if heading is None:
        return None
    rest = row[len(heading) + len(": ") :]
    items = tuple(_ITEM_BREAK.split(rest.rstrip(".")))
    is_clear = not any(map(_reads_like_a_rule, items))
    if len(items) == 1:  # "Do not: drive, take a bath", or "Do not: soak the cut, pat it dry"
        items, is_clear = tuple(rest.split(", ")), False
    is_one_dont = all(_EXPLAINS.match(item) or speaks_for_itself(item) for item in items[1:])
    return None if is_one_dont else DontList(heading, items, is_clear)


def _without_its_subject(heading: str) -> str:
    """ "Avoid these" from "Common mistakes: Avoid these". A step in front of it stays."""
    subject, _, ban = heading.rpartition(": ")
    return ban if subject and only_names_a_subject(subject) and _is_a_heading(ban) else heading


def _is_a_heading(text: str) -> bool:
    return side_of_items_below(text) is Side.dont


def _reads_like_a_rule(item: str) -> bool:
    """ "Call us with questions.", and "Take your pills with food", which may be no don't."""
    return bool(
        _ENDS_A_SENTENCE.search(item)
        or _STEP.match(item)
        or _NUMBERS_A_STEP.match(item)
        or speaks_for_itself(item)
        or side_of_heading(item) is Side.do
    )
