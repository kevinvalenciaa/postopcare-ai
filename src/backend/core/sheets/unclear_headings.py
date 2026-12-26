"""Find the headings that may say what not to do, for all that the code can tell.

"Drive" below "Common mistakes" is no advice. Such a heading stays above its items, so that the
clinician sees both and says which it is.
"""

from __future__ import annotations

import re
from dataclasses import replace
from itertools import takewhile

from core.list_headings import is_surely_good, is_unclear, may_be_banned, names_an_activity, says_no
from core.sheets.blocks import Block
from core.sheets.wording import (
    ends_sentence,
    is_a_command,
    is_heading,
    is_label,
    is_set_like_a_heading,
    is_title,
    opens_a_list,
)

_MAX_WORDS = 9
_NAMES_A_GROUP = re.compile(
    r"(?:activit(?:y|ies)|exercises?|movements?|sports)\s+\w", re.IGNORECASE
)


def with_unclear_headings_marked(blocks: list[Block]) -> list[Block]:
    return [
        replace(block, is_unclear_heading=_is_unclear_heading(block, blocks[index + 1 :]))
        for index, block in enumerate(blocks)
    ]


def _is_unclear_heading(block: Block, below: list[Block]) -> bool:
    if block.table or block.may_be_page_header or not below or not is_unclear(block.text):
        return False
    ends_open = block.text.endswith(":")
    if not (ends_open or _could_be_a_heading(block, below[0])):
        return False
    items = _items(below)
    are_marked = ends_open or any(item.is_item for item in items)
    is_banned = may_be_banned if are_marked else _is_an_activity_below
    return any(is_banned(item.text, block.text) for item in items)


def _could_be_a_heading(block: Block, first: Block) -> bool:
    text = block.text
    is_short = len(text.split()) <= _MAX_WORDS and not ends_sentence(text)
    is_an_item = block.is_item or (names_an_activity(text) and not _NAMES_A_GROUP.match(text))
    is_right_above = not first.follows_gap or first.is_item or is_heading(text)
    is_advice = is_a_command(text) or is_surely_good(text)
    is_the_sheets_own = is_title(text) and is_set_like_a_heading(text) and not says_no(text)
    return is_short and is_right_above and not (is_an_item or is_advice or is_the_sheets_own)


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


def _is_an_activity_below(item: str, heading: str) -> bool:
    return names_an_activity(item) and may_be_banned(item, heading)
