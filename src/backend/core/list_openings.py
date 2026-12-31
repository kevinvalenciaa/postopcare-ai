"""The first row of a line that opens the list in the rows below it, such as "Avoid these:".

Where a printed list goes on on the next page, its opening is printed there again. So it has to
hold for every row below it: "Do not:" must never stand above "Walk". In doubt a line has no
opening, and it stays on one page.
"""

from __future__ import annotations

import re
from typing import Optional

from core.dont_lists import read_dont_list
from core.headings import TIME_WORDS
from core.list_headings import side_of_items_below

_MAX_LENGTH = 300  # a browser prints a table's head again only if it is small beside the page
_LIST_MARK = re.compile(r"\s*[-–—•●○◦▪■‣·∙*]\s+")
_ONLY_A_TIME = re.compile(rf"{TIME_WORDS}\W*", re.IGNORECASE)
_ENDS_A_SENTENCE = re.compile(r"[.!?]\W*$")


def opening_of(text: str) -> Optional[str]:
    opening, *rows = text.split("\n")
    is_a_list = len(rows) > 1 and _mark_of(opening) == "" and len(opening) <= _MAX_LENGTH
    if not is_a_list or any(map(_may_open_another_list, rows)):
        return None
    return opening if _have_the_same_mark(rows) or _is_a_plain_list(text) else None


def _mark_of(row: str) -> str:
    mark = _LIST_MARK.match(row)
    return mark.group() if mark else ""


def _have_the_same_mark(rows: list[str]) -> bool:
    marks = set(map(_mark_of, rows))
    return len(marks) == 1 and marks != {""}


def _is_a_plain_list(text: str) -> bool:
    """ "Avoid these:" above "Driving" and "Swimming". Nothing in it reads like a rule of its own."""
    opening, *rows = text.split("\n")
    only_names_items = not any(
        _mark_of(row) or _ENDS_A_SENTENCE.search(row) or not row.strip() for row in rows
    )
    dont_list = read_dont_list(text)
    is_clear = dont_list is None or dont_list.is_clear
    return opening.rstrip().endswith(":") and only_names_items and is_clear


def _may_open_another_list(row: str) -> bool:
    """ "You may:", "You may" and "After 2 weeks", in the middle of a list."""
    words = row.removeprefix(_mark_of(row)).strip()
    names_a_side = side_of_items_below(words) is not None
    return words.endswith(":") or names_a_side or _ONLY_A_TIME.fullmatch(words) is not None
