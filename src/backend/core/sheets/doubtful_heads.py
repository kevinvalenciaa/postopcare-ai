"""Rows that are taken for a page's header or footer, and that may be advice after all."""

from __future__ import annotations

import re
from collections import Counter
from functools import lru_cache
from itertools import zip_longest
from typing import Optional

from core.checks.sure_advice import is_surely_advice
from core.list_headings import hints_at_a_limit
from core.possible_help import may_send_for_help
from core.sheets.page_breaks import on_one_page
from core.sheets.page_rows import (
    is_a_contact,
    is_in_a_list,
    is_letterhead,
    names_the_clinic,
    without_page_number,
)
from core.sheets.pieces import Kind, Piece, split_into_pieces
from core.sheets.wording import is_set_like_a_heading, reads_like_advice
from core.symptoms import names_a_symptom, names_an_operation, only_names_a_symptom

_LIMITS = re.compile(
    r"\b(?:weight[- ]?bearing|only|until|allerg\w+|caution|danger\w*|warnings?)\b", re.IGNORECASE
)


@lru_cache(maxsize=32)  # the checks run again after each edit, and the sheet stays the same
def doubtful_heads(text: str) -> tuple[str, ...]:
    """ "Metallic Taste" below "Call us if:", unlike "Rivertown Ortho" above it."""
    rows = text.splitlines()
    taken = set(on_one_page(text).page_furniture)
    doubtful = [
        without_page_number(row)
        for index, row in enumerate(rows)
        if " ".join(row.split()) in taken and _may_be_advice(rows, index)
    ]
    return tuple(dict.fromkeys(doubtful))


@lru_cache(maxsize=32)
def symptoms_taken_for_headings(text: str) -> tuple[str, ...]:
    """ "Blurry Vision" above "Call us right away.", which patients then read without it."""
    pieces = split_into_pieces(text)
    times_seen = Counter(each.text for each in pieces)
    at_the_end_of_a_list = _rows_above_a_gap(text)
    signs = [
        each.text
        for each, below in zip_longest(pieces, pieces[1:])
        if each.kind is Kind.heading
        and only_names_a_symptom(each.text)
        and (
            times_seen[each.text] > 1
            or each.text in at_the_end_of_a_list
            or not _says_what_helps(below)
        )
    ]
    return tuple(dict.fromkeys(signs))


def _rows_above_a_gap(text: str) -> set[str]:
    """ "Swelling" right below "Pus". A heading stands right above what it is about."""
    rows = [" ".join(row.split()) for row in text.splitlines()]
    return {
        row
        for above, row, below in zip_longest(["", *rows], rows, rows[1:], fillvalue="")
        if above and row and not below
    }


def _says_what_helps(below: Optional[Piece]) -> bool:
    """ "Put ice on it." below "Swelling", unlike "Call us." and unlike another heading."""
    is_advice = below is not None and below.kind is Kind.text and is_surely_advice(below.text)
    return is_advice and not may_send_for_help(below.text)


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
    may_be_a_symptom = names_a_symptom(row) or only_names_a_symptom(row)
    is_a_symptom = may_be_a_symptom and not names_an_operation(row)
    return is_a_symptom or names_a_limit or reads_like_advice(row)
