"""Find the headings of a sheet that may limit the rows below them, and those rows.

"Second week" says when, "If you have a drain" in which case, and "For your family" for whom.
"""

from __future__ import annotations

import re
from typing import Iterator, NamedTuple, Optional

from core.allowed_rows import allows_one_thing
from core.checks.flat_items import is_surely_an_item
from core.checks.harmless_numbers import is_of_a_page
from core.checks.laid_lines import LaidLines, words_in
from core.checks.page_ends import is_at_a_page_break, is_part_of_the_page
from core.checks.sentence_ends import ENDS_A_SENTENCE
from core.checks.sheet_rows import (
    MAX_ROWS_BELOW,
    Row,
    cells_of,
    is_the_next_section,
    row_below,
    stands_in_between,
    starts_something_new,
)
from core.commands import starts_with_a_command
from core.headings import is_heading
from core.limiting_headings import (
    asks_for_help,
    may_limit_its_rows,
    names_a_limit,
    names_a_time,
    names_only_some,
    names_the_operation,
    names_what_is_below,
    reads_as_a_heading,
    says_only_when,
    starts_with_a_limit,
)
from core.list_headings import could_be_a_heading, names_an_activity
from core.page_details import is_a_name, waits_for_a_number
from core.permissions import allows_an_activity
from core.rows_below import has_its_own_advice

# A booklet's first section is about everyone, and advice that loses this heading stays true.
_FROM_THE_FIRST_DAY_ON = re.compile(r"\bfirst\s+(?:few\s+)?days\b", re.IGNORECASE)
_A_FEW_WORDS = re.compile(r"[\w'’-]+(?:\s+[\w'’-]+){0,2}")


class Part(NamedTuple):
    """A sentence of a row, with its words in the sheet."""

    row: int
    text: str
    words: list[int]


class LimitedList(NamedTuple):
    heading: Row
    parts: list[Part]


def limited_lists(sheet: LaidLines) -> Iterator[LimitedList]:
    for heading in _limiting_headings(sheet):
        rows = (
            _column_below(heading, sheet) if heading.is_in_a_table else _rows_below(heading, sheet)
        )
        parts = [part for row in rows for part in _parts(row, sheet)]
        if not is_surely_an_item(heading, sheet.rows, [part.text for part in parts]):
            yield LimitedList(heading, parts)


# Headings


def _limiting_headings(sheet: LaidLines) -> Iterator[Row]:
    end_of_the_top = _end_of_the_top(sheet.rows)
    for index in range(len(sheet.rows) - 1):
        for cell in cells_of(sheet.rows, index):
            may_limit_them = may_limit_its_rows(cell.text) or _allows_a_list(cell, sheet)
            limits_them = _is_a_whole_heading(cell.text) and may_limit_them
            if not (limits_them or has_its_own_advice(cell.text)):
                continue
            is_of_the_page = is_of_a_page(sheet.rows, index) or _is_the_title(cell, end_of_the_top)
            if not is_of_the_page and _stands_above_a_list(cell, sheet):
                yield cell


def _allows_a_list(row: Row, sheet: LaidLines) -> bool:
    """ "You may shower" above "• Golf", unlike "YOU MAY DRIVE" above the name of a clinic."""
    has_a_list = row.text.endswith(":") or bool(row_below(row, sheet.rows, row.index + 1).mark)
    return has_a_list and allows_one_thing(row.text)


def _is_a_whole_heading(text: str) -> bool:
    """Whether it could be one, unlike "in the first week" and "You may drive after week"."""
    is_cut = waits_for_a_number(text) or (text[:1].islower() and not text.endswith(":"))
    return (reads_as_a_heading(text) or allows_one_thing(text)) and not is_cut


def _end_of_the_top(rows: list[str]) -> int:
    """The first row that has a mark or ends a sentence. Only titles stand above it."""
    first_cells = (cells_of(rows, index)[0] for index in range(len(rows)))
    below_the_titles = (
        cell.index for cell in first_cells if cell.mark or ENDS_A_SENTENCE.search(cell.text)
    )
    return next(below_the_titles, len(rows))


def _is_the_title(row: Row, end_of_the_top: int) -> bool:
    if has_its_own_advice(row.text) or allows_one_thing(row.text):
        return False
    if row.index == 0 and not names_a_limit(row.text):
        return True
    return row.index <= end_of_the_top and names_the_operation(row.text)


def _stands_above_a_list(row: Row, sheet: LaidLines) -> bool:
    """Whether a row is the heading of those below it, and not one of them."""
    below = row_below(row, sheet.rows, row.index + 1)
    if row.is_in_a_table:
        is_the_first = row.index == 0 or len(cells_of(sheet.rows, row.index - 1)) == 1
        return is_the_first and below.is_in_a_table
    if row.mark:
        first = next(_all_below(row, sheet), below)
        has_smaller_marks_below = bool(first.mark) and first.style != row.style
        return (
            has_smaller_marks_below
            or _is_a_numbered_section(row, first)
            or _is_above_its_items(row, first)
        )
    if not names_a_limit(row.text):
        is_decorated = not row.text[0].isalnum()  # "*** NEXT ***"
        is_of_a_page_end = is_decorated or _is_in_a_list(row, below, sheet)
        is_one = _is_set_apart(row, below) or _is_above_sentences(row, below, sheet)
        return (is_one or has_its_own_advice(row.text)) and not is_of_a_page_end
    starts_a_part = row.index == 0 or sheet.follows_gap(row.index)
    return starts_a_part or starts_with_a_limit(row.text) or _is_set_apart(row, below)


def _is_a_numbered_section(row: Row, below: Row) -> bool:
    """ "17. WHEN YOU HAVE A COLD" above rows without a number."""
    says_when = names_a_limit(row.text) and not _FROM_THE_FIRST_DAY_ON.search(row.text)
    return says_when and not below.mark and _is_set_apart(row, below)


def _is_above_its_items(row: Row, below: Row) -> bool:
    """ "• Second week" above "• Drive", unlike "• In the morning" above "• Before bed"."""
    if row.text.endswith(":"):
        return not below.text.endswith(":")
    if below.style != row.style or _is_only_a_limit(below.text):
        return False
    return _is_only_a_limit(row.text) or (_could_be_a_limit(row.text) and _is_advice(below.text))


def _is_only_a_limit(text: str) -> bool:
    return _is_a_whole_heading(text) and says_only_when(text)


def _could_be_a_limit(text: str) -> bool:
    """ "With a cast" and "Constipation", which could just as well be items of a list."""
    is_short = _A_FEW_WORDS.fullmatch(text) is not None
    is_one = names_only_some(text) or names_what_is_below(text)
    return is_one or (is_short and starts_with_a_limit(text))


def _is_advice(text: str) -> bool:
    return names_an_activity(text) or starts_with_a_command(text)


def _is_set_apart(row: Row, below: Row) -> bool:
    has_other_capitals = row.text.isupper() and not below.text.isupper()
    return row.text.endswith(":") or bool(below.mark) or has_other_capitals


def _is_above_sentences(row: Row, below: Row, sheet: LaidLines) -> bool:
    """ "Feeling faint" with a gap above it, and "Lie down at once." below it."""
    is_a_sentence = ENDS_A_SENTENCE.search(below.text) is not None and below.text[:1].isupper()
    return is_a_sentence and sheet.follows_gap(row.index)


def _is_in_a_list(row: Row, below: Row, sheet: LaidLines) -> bool:
    """ "Rivertown Ortho" between two bullets, where a page ends."""
    if row.index == 0 or sheet.follows_gap(row.index) or not is_a_name(row.text):
        return False
    return cells_of(sheet.rows, row.index - 1)[0].style == below.style


# The rows below them


def _column_below(heading: Row, sheet: LaidLines) -> Iterator[Row]:
    for row in _all_below(heading, sheet):
        if not row.is_in_a_table:
            return
        yield row


def _rows_below(heading: Row, sheet: LaidLines) -> Iterator[Row]:
    first: Optional[Row] = None
    above = heading
    for row in _all_below(heading, sheet):
        if _is_its_equal(row, heading, first) or is_the_next_section(row, first):
            return
        if _opens_a_list(row, sheet):
            if not _could_be_under(row, heading):
                return
        elif first is None or row.mark:
            first = first or row
            yield row
        elif _ends_with_a_gap(first, above, row, sheet):
            return
        elif not first.mark:
            yield row
        above = row


def _ends_with_a_gap(first: Row, above: Row, row: Row, sheet: LaidLines) -> bool:
    """Whether an empty line that is not a page's ends a list that had none."""
    is_new = sheet.follows_gap(row.index) and not sheet.follows_gap(first.index)
    return is_new and not (_ends_a_page(above, row, sheet) or _is_one_more(row, first))


def _ends_a_page(above: Row, below: Row, sheet: LaidLines) -> bool:
    return any(
        is_at_a_page_break(index, sheet) for index in range(above.index + 1, below.index + 1)
    )


def _is_one_more(row: Row, first: Row) -> bool:
    """ "Drive" after "Fly", unlike "Keep the bandage dry." and "Rivertown Ortho"."""
    ends = {ENDS_A_SENTENCE.search(each.text) is not None for each in (row, first)}
    return len(ends) == 1 and (_is_advice(row.text) or allows_an_activity(row.text))


def _is_its_equal(row: Row, heading: Row, first: Optional[Row]) -> bool:
    """ "2. Third week:" and "2. Rest" below "1. Second week:", unless all its items look so."""
    if not heading.mark or row.style != heading.style:
        return False
    has_items_like_it = (first or row).style == heading.style
    both_end_with_a_colon = heading.text.endswith(":") and row.text.endswith(":")
    return not has_items_like_it or both_end_with_a_colon or _is_only_a_limit(row.text)


def _all_below(heading: Row, sheet: LaidLines) -> Iterator[Row]:
    last = min(heading.index + 1 + MAX_ROWS_BELOW, len(sheet.rows))
    for index in range(heading.index + 1, last):
        row = row_below(heading, sheet.rows, index)
        if row.text and not (stands_in_between(row) or is_part_of_the_page(row, sheet)):
            yield row


def _opens_a_list(row: Row, sheet: LaidLines) -> bool:
    if row.mark or row.index + 1 == len(sheet.rows):
        return False
    below = row_below(row, sheet.rows, row.index + 1)
    is_a_topic = is_heading(row.text.upper()) or starts_something_new(row)
    could_be_one = could_be_a_heading(row.text) and _is_set_apart(row, below)
    return is_a_topic or (could_be_one and not _is_in_a_list(row, below, sheet))


def _could_be_under(row: Row, heading: Row) -> bool:
    """ "Bathing" right below "SECOND WEEK", or later on if it is set smaller."""
    if asks_for_help(row.text) or (names_a_time(row.text) and names_a_time(heading.text)):
        return False
    return row.index == heading.index + 1 or _size(row.text) < _size(heading.text)


def _size(heading: str) -> int:
    if heading.isupper():
        return 2
    return 0 if heading.endswith(":") else 1


def _parts(row: Row, sheet: LaidLines) -> Iterator[Part]:
    words = sheet.words_behind_mark(row)
    start, words_read = 0, 0
    ends = [match.end() for match in ENDS_A_SENTENCE.finditer(row.text)]
    for end in dict.fromkeys([*ends, len(row.text)]):
        text = row.text[start:end].strip()
        length = len(list(words_in(text)))
        if length:
            yield Part(row.index, text, words[words_read : words_read + length])
        start, words_read = end, words_read + length
