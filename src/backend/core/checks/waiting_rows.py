"""Find the row of a sheet whose sentence can't end there, such as "You may drive after week"."""

from __future__ import annotations

import re
from typing import Callable, Optional

from core.checks.sentence_ends import ends_what_is_above
from core.page_details import takes_a_number

_MAX_ROWS_IN_BETWEEN = 8  # a page's number, its header and the like
_TAKES_A_DAY = re.compile(
    r"\b(?:days|weeks|months?|until|before|within|only|in|is|are|of|and|or|jan(?:uary)?"
    r"|feb(?:ruary)?|march|april|may|june|july|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?"
    r"|nov(?:ember)?|dec(?:ember)?)\s*$",
    re.IGNORECASE,
)
_TAKES_A_NOT = re.compile(
    r"\b(?:do|does|should|must|may|can|will|try|careful|sure|best|important|is|are)\s*$",
    re.IGNORECASE,
)


def row_waiting_for_a_number(rows: list[str], below: int) -> Optional[int]:
    """The row that a number may complete, whatever stands in between."""
    return _nearest(rows, below, _lacks_a_number)


def row_waiting_for_a_not(rows: list[str], below: int) -> Optional[int]:
    """ "Please do" above "not remove the tape"."""
    return _nearest(rows, below, lambda row: _TAKES_A_NOT.search(row) is not None)


def _nearest(rows: list[str], below: int, is_waiting: Callable[[str], bool]) -> Optional[int]:
    for index in range(below - 1, max(below - 1 - _MAX_ROWS_IN_BETWEEN, -1), -1):
        if is_waiting(rows[index]):
            return index
        if ends_what_is_above(rows[index]):
            return None
    return None


def _lacks_a_number(row: str) -> bool:
    return takes_a_number(row) or _TAKES_A_DAY.search(row) is not None
