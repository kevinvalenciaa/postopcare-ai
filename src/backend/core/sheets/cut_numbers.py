"""Put a number back into the sentence above it: "You may drive after week" and "6. Shower daily."

At the start of a row, "6." looks like the mark of a list, and would be taken off.
"""

from __future__ import annotations

import re
from typing import Optional

from core.list_numbers import list_goes_on, list_number
from core.page_details import waits_for_a_number
from core.sheets.wording import splits_an_amount

_ONLY_A_NUMBER = re.compile(r"\s*\d{1,3}\s*")


def with_numbers_in_their_sentences(rows: list[str]) -> list[str]:
    whole: list[str] = []
    for index, row in enumerate(rows):
        above = _last_with_words(whole)
        if above is None or not _is_missing_from(whole[above], rows, index):
            whole.append(row)
            continue
        number, *others = row.split(maxsplit=1)
        rest = "".join(others)
        below = rest or next(filter(str.strip, rows[index + 1 :]), "")
        if splits_an_amount(number.rstrip(".)"), below):
            number = number.rstrip(".)")
        whole[above] = f"{whole[above].rstrip()} {number}"
        if rest:
            whole.append(rest)
    return whole


def _last_with_words(rows: list[str]) -> Optional[int]:
    return next((index for index in reversed(range(len(rows))) if rows[index].strip()), None)


def _is_missing_from(sentence: str, rows: list[str], index: int) -> bool:
    is_a_number = list_number(rows[index]) or _ONLY_A_NUMBER.fullmatch(rows[index])
    return bool(is_a_number) and waits_for_a_number(sentence) and not list_goes_on(rows, index)
