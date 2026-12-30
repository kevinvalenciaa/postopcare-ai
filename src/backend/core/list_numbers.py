"""Tell whether the number in front of a row counts the items of a list."""

from __future__ import annotations

import re
from typing import Iterable, Iterator, Optional

_LIST_NUMBER = re.compile(r"\s*\(?(?P<number>\d{1,2})[.)](?=\s|$)")


def list_number(row: str) -> Optional[int]:
    match = _LIST_NUMBER.match(row)
    return int(match["number"]) if match else None


def list_goes_on(rows: list[str], index: int) -> bool:
    """Whether "5." is above "6.", or "7." below it."""
    number = list_number(rows[index])
    if number is None:
        return False
    before = next(_list_numbers(reversed(rows[:index])), None)
    after = next(_list_numbers(rows[index + 1 :]), None)
    return before == number - 1 or after == number + 1


def starts_a_list(rows: list[str], index: int) -> bool:
    """Whether a "1." has its "2." below it."""
    return list_number(rows[index]) == 1 and list_goes_on(rows, index)


def _list_numbers(rows: Iterable[str]) -> Iterator[int]:
    return (number for number in map(list_number, rows) if number is not None)
