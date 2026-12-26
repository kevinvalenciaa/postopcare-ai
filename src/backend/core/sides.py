"""Tell what a table or a list is for by its heading and its marks: what to do, or what not to do."""

from __future__ import annotations

import re
from enum import StrEnum, auto
from typing import Optional

from core.introductions import CROSSES, TICKS, introduces_donts
from core.wording import straight_quotes


class Side(StrEnum):
    do = auto()
    dont = auto()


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
_ALLOWS_ITEMS = re.compile(
    r"\b(?:you (?:may|can|should|must)|(?<!not )(?:ok(?:ay)?|safe|allowed) to)(?: do)?\s*:$",
    re.IGNORECASE,
)
_BETWEEN = r"(?:\s*[/|]\s*|\s+)"
_BOTH_HEADINGS = [
    re.compile(rf"({one}){_BETWEEN}({other})", re.IGNORECASE)
    for one, other in ((_DO_HEADING, _DONT_HEADING), (_DONT_HEADING, _DO_HEADING))
]

_ALLOWED = r"ok(?:ay)?|allowed|permitted|safe|recommended"
# A table in one row: "DO DON'T Rest Lift". Only a heading and its opposite, so that
# "You can avoid this by resting" is not a table.
_BOTH_IN_FRONT = re.compile(
    rf"(?:^|: )(?:do'?s?{_BETWEEN}don'?t'?s?|yes{_BETWEEN}no"
    rf"|({_ALLOWED}){_BETWEEN}not \1|not ({_ALLOWED}){_BETWEEN}\2"
    rf"|what to do{_BETWEEN}what (?:to avoid|not to do)"
    rf"|you (?:may|can){_BETWEEN}you (?:may not|cannot|can't))\s",
    re.IGNORECASE | re.MULTILINE,
)


def side_of_heading(text: str) -> Optional[Side]:
    """ "✓ OK to do" and "Not allowed", by their words. A mark only counts where there are none."""
    plain = " ".join(straight_quotes(text).split())
    return next((side for side, heading in _HEADING_OF.items() if heading.fullmatch(plain)), None)


def side_of_items_below(heading: str) -> Optional[Side]:
    """Do or don't, if the heading says so itself: "First 2 weeks: Do not:", "Today you may:"."""
    nearest = straight_quotes(heading).rpartition(": ")[2]
    if introduces_donts(nearest):
        return Side.dont
    return side_of_heading(nearest) or (Side.do if _ALLOWS_ITEMS.search(nearest) else None)


def side_of_mark(text: str) -> Optional[Side]:
    """The side of an item by the tick or the cross in front of it."""
    mark = text.strip()[:1]
    if not mark or mark not in TICKS + CROSSES:
        return None
    return Side.do if mark in TICKS else Side.dont


def has_a_cross(text: str) -> bool:
    return any(mark in text for mark in CROSSES)


def without_marks(heading: str) -> str:
    """ "OK to do" from "✓ OK to do". "✓ YES" and "✓" say nothing without their mark."""
    words = heading.strip(f" {TICKS}{CROSSES}")
    return words if side_of_heading(words) else heading.strip()


def both_headings_in(row: str) -> Optional[tuple[str, str]]:
    """ "DO" and "DON'T" in "DO DON'T". With one space, "DON'T DO" is one heading."""
    plain = " ".join(row.split())
    is_one_cell = "  " not in row.strip()
    if is_one_cell and side_of_heading(plain):
        return None
    matches = (both.fullmatch(straight_quotes(plain)) for both in _BOTH_HEADINGS)
    match = next(filter(None, matches), None)
    return match and (plain[slice(*match.span(1))], plain[slice(*match.span(2))])


def is_below_both_headings(text: str) -> bool:
    """Whether a line holds a table with one heading for each side, as "DO DON'T" above "Walk"."""
    rows = [row.rpartition(": ")[2] for row in text.split("\n")]  # "First 2 weeks: DO DON'T"
    has_a_row_for_each = {side_of_heading(row) for row in rows} >= set(Side)
    has_a_row_with_both = any(map(both_headings_in, rows))
    is_one_row = bool(_BOTH_IN_FRONT.search(straight_quotes(text)))
    return has_a_row_for_each or has_a_row_with_both or is_one_row


def has_both_marks(text: str) -> bool:
    return has_a_cross(text) and any(mark in text for mark in TICKS)
