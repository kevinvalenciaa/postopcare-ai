"""The rows that a page of the pasted sheet has at its top or its end, and that say nothing."""

from __future__ import annotations

from core.checks.harmless_numbers import is_of_a_page
from core.checks.laid_lines import LaidLines
from core.checks.sheet_rows import Row, starts_something_new
from core.list_headings import names_an_activity
from core.page_details import is_a_name


def is_at_a_page_break(index: int, sheet: LaidLines) -> bool:
    return sheet.starts_a_page(index) or is_of_a_page(sheet.rows, index)


def is_part_of_the_page(row: Row, sheet: LaidLines) -> bool:
    """ "Page 1 of 2", and "Rivertown Ortho" beside it or with nothing around it."""
    return is_of_a_page(sheet.rows, row.index) or (
        _could_be_a_clinic(row) and _stands_apart(row.index, sheet)
    )


def is_a_name_at_a_page_break(row: Row, sheet: LaidLines) -> bool:
    is_beside_one = _ends_above(row.index, sheet) or _ends_below(row.index, sheet)
    return is_beside_one and _could_be_a_clinic(row) and _stands_apart(row.index, sheet)


def _could_be_a_clinic(row: Row) -> bool:
    says_something = row.mark or names_an_activity(row.text) or starts_something_new(row)
    return is_a_name(row.text) and not says_something


def _stands_apart(index: int, sheet: LaidLines) -> bool:
    """Whether an empty line or the page's own rows are on both sides of a row."""
    is_the_last = index + 1 == len(sheet.rows)
    is_apart_from_below = is_the_last or sheet.follows_gap(index + 1) or _ends_below(index, sheet)
    return is_apart_from_below and (sheet.follows_gap(index) or _ends_above(index, sheet))


def _ends_above(index: int, sheet: LaidLines) -> bool:
    is_below_a_page_number = index > 0 and is_of_a_page(sheet.rows, index - 1)
    return sheet.starts_a_page(index) or is_below_a_page_number


def _ends_below(index: int, sheet: LaidLines) -> bool:
    return index + 1 < len(sheet.rows) and is_at_a_page_break(index + 1, sheet)
