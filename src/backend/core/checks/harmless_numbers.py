"""Tell the numbers of a sheet that no patient needs: a page's, a form's and a list's.

Their place decides. "6." opens a list item, unless "You may drive after week" stands above it.
"""

from __future__ import annotations

import re
from typing import Iterable, Iterator, Optional

from core.checks.waiting_rows import row_waiting_for_a_number
from core.list_headings import could_be_a_heading
from core.page_details import ADDRESS, DATE, PHONE, asks_for, is_a_name

_BARE_NUMBER = re.compile(r"\W*\d{1,3}(?:\s*(?:of|/)\s*\d{1,3})?\W*", re.IGNORECASE)
_PAGE_NUMBER = r"\b(?:page|pg\.?|p\.)\s*\d{1,3}(?:\s*(?:of|/)\s*\d{1,3})?\b|\b\d{1,3}\s*\|\s*page\b"
_OF_A_PAGE = re.compile(
    rf"{PHONE}|{DATE}|{ADDRESS}|{_PAGE_NUMBER}"
    r"|\b(?:form|booklet|leaflet|handout|version|rev(?:ision|\.)?|no\.)[\s:#]*[a-z]*[-\d./]+|\b[a-z]{2,}-[\d-]+"
    r"|©(?:\s*\d{4})?|\b\d{1,2}:\d\d(?::\d\d)?(?:\s?[ap]\.?m\b\.?)?",
    re.IGNORECASE,
)
_LIST_NUMBER = re.compile(r"\s*\(?(?P<number>\d{1,2})[.)](?=\s|$)")
_HAS_AN_END = re.compile(r"[.!?:;][)\"'”’]*\s*$")
_STARTS_WITH_AN_AMOUNT = re.compile(r"\s*\d+(?![.)]\s|:?\d)")
_MAX_ROWS_OF_A_BREAK = 8


def is_of_a_page(rows: list[str], index: int) -> bool:
    """ "Page 2 of 3", "Harbor Joint Institute, Form 118" and "2", unless a row above needs it."""
    row = rows[index]
    if _BARE_NUMBER.fullmatch(row):
        return row_waiting_for_a_number(rows, index) is None or _comes_later(rows, index)
    rest = _OF_A_PAGE.sub(" ", row)
    has_nothing_else = rest != row and is_a_name(rest) and not re.search(r"\d", rest)
    above, below = "".join(rows[index - 1 : index]), "".join(rows[index + 1 : index + 2])
    return has_nothing_else and not asks_for(above.rstrip(), row, below.lstrip())


def is_in_a_page_number(row: str, start: int) -> bool:
    """Whether a number is part of "page 1 of 2", whatever else its row says."""
    pages = re.finditer(_PAGE_NUMBER, row, re.IGNORECASE)
    return any(page.start() <= start < page.end() for page in pages)


def is_of_a_list(rows: list[str], index: int) -> bool:
    """Whether the number in front of a row counts the items of a list."""
    number = _list_number(rows[index])
    if number is None or row_waiting_for_a_number(rows, index) is not None:
        return False
    above = "".join(rows[index - 1 : index])
    is_new = not above or _HAS_AN_END.search(above) is not None or could_be_a_heading(above.strip())
    return is_new or _goes_on(number, rows, index)


def _comes_later(rows: list[str], index: int) -> bool:
    """Whether the number that a sentence waits for is below the page's own."""
    below = rows[index + 1 : index + 1 + _MAX_ROWS_OF_A_BREAK]
    return any(_STARTS_WITH_AN_AMOUNT.match(row) for row in below)


def _goes_on(number: int, rows: list[str], index: int) -> bool:
    before = next(_list_numbers(reversed(rows[:index])), None)
    after = next(_list_numbers(rows[index + 1 :]), None)
    return before == number - 1 or after == number + 1


def _list_numbers(rows: Iterable[str]) -> Iterator[int]:
    return (number for number in map(_list_number, rows) if number is not None)


def _list_number(row: str) -> Optional[int]:
    match = _LIST_NUMBER.match(row)
    return int(match["number"]) if match else None
