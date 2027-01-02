"""Find the headings that may say what not to do, for all that the code can tell.

"Drive" below "Common mistakes" is no advice. Such a heading stays above its items, so that the
clinician sees both and says which it is.
"""

from __future__ import annotations

import re
from dataclasses import replace
from itertools import takewhile

from core.allowed_rows import allows_one_thing
from core.cases import is_surely_advice_for_a_case
from core.clear_questions import is_a_clear_answer
from core.list_headings import (
    could_be_a_heading,
    could_be_an_item,
    hints_at_a_limit,
    is_unclear,
    may_be_banned,
    names_an_activity,
    needs_a_clear_yes,
    points_below,
    says_no,
)
from core.rows_below import has_its_own_advice
from core.sheets.block import Block
from core.sheets.wording import (
    ends_sentence,
    is_a_command,
    is_heading,
    is_label,
    is_title,
    opens_a_list,
)

_MAX_WORDS_OF_AN_ITEM = 6
_NAME_OF_A_SHEET = re.compile(
    r"\b(?:instructions|discharge|center|clinic|hospital|medical group|associates)\b", re.IGNORECASE
)


def with_unclear_headings_marked(blocks: list[Block]) -> list[Block]:
    return [
        replace(block, is_unclear_heading=_is_unclear_heading(block, blocks[index + 1 :]))
        for index, block in enumerate(blocks)
    ]


def _is_unclear_heading(block: Block, below: list[Block]) -> bool:
    if block.table or block.may_be_page_header or not below:
        return False
    if has_its_own_advice(block.text):
        return False
    if allows_one_thing(block.text) and not ends_sentence(block.text):
        return False
    if is_surely_advice_for_a_case(block.text) or _is_a_whole_answer(block, below[0]):
        return False
    if below[0].table:
        is_above_it = not (block.is_item or _names_the_sheet(block.text))
        return is_unclear(block.text) and is_above_it and could_be_a_heading(block.text)
    items = _items(below)
    ends_open = block.text.endswith(":")
    is_a_heading = ends_open or _is_set_as_a_heading(block, below[0])
    if not (is_a_heading and is_unclear(block.text)):
        is_above_a_list = is_a_heading or _is_a_sentence_above_a_list(block, below[0])
        return is_above_a_list and any(needs_a_clear_yes(item.text, block.text) for item in items)
    is_banned = may_be_banned if ends_open or _surely_opens(block, items) else _is_an_activity
    return any(is_banned(item.text, block.text) for item in items)


def _is_a_whole_answer(block: Block, first: Block) -> bool:
    """ "Shoveling? Yes", unlike "Sports: too soon" above "• Soccer"."""
    return is_a_clear_answer(block.text) and not first.is_item


def _is_set_as_a_heading(block: Block, first: Block) -> bool:
    is_right_above = not first.follows_gap or first.is_item or is_heading(block.text)
    is_an_item = block.is_item or (could_be_an_item(block.text) and not first.is_item)
    return is_right_above and not is_an_item and could_be_a_heading(block.text)


def _is_a_sentence_above_a_list(block: Block, first: Block) -> bool:
    """ "Some things have to wait." above "• Driving"."""
    is_right_above = first.is_item and not first.follows_gap
    return is_right_above and not block.is_item and ends_sentence(block.text)


def _surely_opens(block: Block, items: list[Block]) -> bool:
    """Whether the rows below it are its items, unlike those below a title or "Shower daily"."""
    has_items = any(item.is_item for item in items) or hints_at_a_limit(block.text)
    is_a_step = is_a_command(block.text) and not points_below(block.text)
    return points_below(block.text) or has_items and not (is_a_step or _names_the_sheet(block.text))


def _names_the_sheet(text: str) -> bool:
    """ "LEE SURGICAL CENTER", unlike "What will hurt your repair"."""
    return is_title(text) and _NAME_OF_A_SHEET.search(text) is not None and not says_no(text)


def _items(below: list[Block]) -> list[Block]:
    """The rows up to the next gap, without the labels of what comes below them."""
    first, *others = below
    rows = [first, *takewhile(lambda row: not row.follows_gap, others)]
    rows = list(takewhile(lambda row: not (row.table or opens_a_list(row.text)), rows))
    return [
        row
        for row, following in zip(rows, [*rows[1:], None])
        if following is None or row.is_item or not _is_a_label_of(row, following)
    ]


def _is_a_label_of(row: Block, following: Block) -> bool:
    return following.is_item or is_label(row.text, following.text)


def _is_an_activity(item: str, heading: str) -> bool:
    is_bare = len(item.split()) <= _MAX_WORDS_OF_AN_ITEM and ": " not in item
    return is_bare and names_an_activity(item) and may_be_banned(item, heading)
