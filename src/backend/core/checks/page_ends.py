"""The rows that a page of the pasted sheet has at its top or its end, and that say nothing."""

from __future__ import annotations

from core.checks.harmless_numbers import is_of_a_page
from core.checks.laid_lines import LaidLines
from core.checks.medicines import is_about_a_medicine
from core.checks.sheet_rows import Row, starts_something_new
from core.limiting_headings import names_a_clinic
from core.list_headings import names_an_activity
from core.page_details import is_a_name
from core.sheets.page_rows import is_letterhead
from core.sheets.wording import reads_like_advice


def is_at_a_page_break(index: int, sheet: LaidLines) -> bool:
    return sheet.starts_a_page(index) or is_of_a_page(sheet.rows, index)


def is_part_of_the_page(row: Row, sheet: LaidLines) -> bool:
    """ "Page 1 of 2", and "Rivertown Ortho" beside it, unlike "Ice Packs" and "FOR DIABETICS"."""
    if is_of_a_page(sheet.rows, row.index):
        return True
    is_a_clinic = is_letterhead(row.text) or (
        names_a_clinic(row.text) and is_a_name_at_a_page_break(row, sheet)
    )
    says_something = not could_be_a_clinic(row) or reads_like_advice(row.text)
    return is_a_clinic and not says_something and _stands_apart(row.index, sheet)


def is_a_name_at_a_page_break(row: Row, sheet: LaidLines) -> bool:
    is_beside_one = _ends_above(row.index, sheet) or _ends_below(row.index, sheet)
    return is_beside_one and could_be_a_clinic(row) and _stands_apart(row.index, sheet)


def could_be_a_clinic(row: Row) -> bool:
    says_something = row.mark or names_an_activity(row.text) or starts_something_new(row)
    return is_a_name(row.text) and not (says_something or is_about_a_medicine(row.text))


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
