"""Keep a list of don'ts whole where a page's footer stands between two of its items.

"Do not:", "• Drive", "Questions? Call 402-555-0136" and "• Swim": nothing bans "Swim" once the
list has ended. So such a row goes to the end, and leaves an empty row between the items.
"""

from __future__ import annotations

import re
from itertools import dropwhile

from core.cases import names_a_case
from core.list_headings import may_head_donts, names_an_activity
from core.sheets.blocks import read_row
from core.sheets.wording import opens_a_list, sends_for_help, starts_mid_sentence

_MAX_ROWS_OF_A_LIST = 30
_MAX_WORDS_OF_A_FOOTER = 12
_ASKS_FOR_QUESTIONS = re.compile(r"\bquestions?\b", re.IGNORECASE)


def with_lists_of_donts_whole(rows: list[str]) -> list[str]:
    whole: list[str] = []
    set_aside: list[str] = []
    for index, row in enumerate(rows):
        below = rows[index + 1 : index + 1 + _MAX_ROWS_OF_A_LIST]
        if not (_asks_for_questions(row) and _is_between_donts(whole, below)):
            whole.append(row)
            continue
        set_aside.append(row)
        if _is_an_item(whole[-1]):
            whole.append("")
    return [*whole, "", *set_aside] if set_aside else whole


def is_in_a_list_of_donts(above: list[str], below: list[str]) -> bool:
    """Whether "Do not:" or its first items are above, and "• Drive" is below."""
    if not (below and _is_an_item(below[0])):
        return False
    rows_above = filter(str.strip, reversed(above[-_MAX_ROWS_OF_A_LIST:]))
    heading = next(dropwhile(_is_an_item, rows_above), "")
    return may_head_donts(read_row(heading).text)


def is_in_a_list_for_some(above: list[str]) -> bool:
    """Whether "If you have a drain:" and its first items are above."""
    for row in map(read_row, filter(str.strip, reversed(above[-_MAX_ROWS_OF_A_LIST:]))):
        if names_a_case(row.text):
            return True
        if row.text.endswith(":") and not row.is_item:
            return False
    return False


def _is_between_donts(above: list[str], below: list[str]) -> bool:
    items = list(dropwhile(_is_empty, below))
    if not items or _cuts_a_sentence(above, items[0]):
        return False
    return is_in_a_list_of_donts(above, items)


def _cuts_a_sentence(above: list[str], below: str) -> bool:
    """ "Avoid the hot" and "tub for 6 weeks.", unlike "Things to avoid" and "drive"."""
    row_above = next(filter(str.strip, reversed(above)), "")
    return starts_mid_sentence(below) and not opens_a_list(row_above)


def _asks_for_questions(row: str) -> bool:
    """ "Questions? Call 402-555-0136" and "Call us with questions."."""
    is_short = len(row.split()) <= _MAX_WORDS_OF_A_FOOTER and not row.rstrip().endswith(":")
    asks = is_short and _ASKS_FOR_QUESTIONS.search(row) is not None and sends_for_help(row)
    return asks and not read_row(row).is_item


def _is_an_item(row: str) -> bool:
    return read_row(row).is_item or names_an_activity(row.strip(" ."))


def _is_empty(row: str) -> bool:
    return not row.strip()
