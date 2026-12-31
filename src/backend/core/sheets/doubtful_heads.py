"""Rows that are taken for a page's header or footer, and that may be advice after all."""

from __future__ import annotations

import re
from functools import lru_cache

from core.list_headings import hints_at_a_limit
from core.sheets.page_breaks import on_one_page
from core.sheets.page_rows import (
    is_a_contact,
    is_in_a_list,
    is_letterhead,
    names_the_clinic,
    without_page_number,
)
from core.sheets.wording import is_set_like_a_heading, reads_like_advice
from core.symptoms import names_a_symptom

_LIMITS = re.compile(
    r"\b(?:weight[- ]?bearing|only|until|allerg\w+|caution|danger\w*|warnings?)\b", re.IGNORECASE
)


@lru_cache(maxsize=32)  # the checks run again after each edit, and the sheet stays the same
def doubtful_heads(text: str) -> tuple[str, ...]:
    """ "Racing Heart" below "Call us if:", unlike "Rivertown Ortho" above it."""
    rows = text.splitlines()
    taken = set(on_one_page(text).page_furniture)
    doubtful = [
        without_page_number(row)
        for index, row in enumerate(rows)
        if " ".join(row.split()) in taken and _may_be_advice(rows, index)
    ]
    return tuple(dict.fromkeys(doubtful))


def _may_be_advice(rows: list[str], index: int) -> bool:
    row = without_page_number(rows[index])
    if not any(map(str.isalpha, row)) or names_the_clinic(row):
        return False
    if _may_warn_or_limit(row):
        return True
    is_the_title = row == without_page_number(next(filter(str.strip, rows)))
    is_a_name = is_set_like_a_heading(row) and not is_in_a_list(rows, index)
    return not (is_the_title or is_a_name or is_letterhead(row) or is_a_contact(row))


def _may_warn_or_limit(row: str) -> bool:
    names_a_limit = hints_at_a_limit(row) or _LIMITS.search(row) is not None
    return names_a_symptom(row) or names_a_limit or reads_like_advice(row)
