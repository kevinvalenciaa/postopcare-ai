"""Find the headings that may say what not to do, for all that the code can tell.

"Drive" below "Common mistakes" is no advice. Such a heading stays above its items, so that the
clinician sees both and says which it is.
"""

from __future__ import annotations

from dataclasses import replace
from itertools import takewhile

from core.list_headings import (
    could_be_a_heading,
    is_unclear,
    may_be_banned,
    names_an_activity,
    says_no,
)
from core.sheets.blocks import Block
from core.sheets.wording import (
    is_a_command,
    is_heading,
    is_label,
    is_title,
    opens_a_list,
)

_MAX_WORDS_OF_AN_ITEM = 6


def with_unclear_headings_marked(blocks: list[Block]) -> list[Block]:
    return [
        replace(block, is_unclear_heading=_is_unclear_heading(block, blocks[index + 1 :]))
        for index, block in enumerate(blocks)
    ]


def _is_unclear_heading(block: Block, below: list[Block]) -> bool:
    if block.table or block.may_be_page_header or not below or not is_unclear(block.text):
        return False
    ends_open = block.text.endswith(":")
    if not (ends_open or _is_set_as_a_heading(block, below[0])):
        return False
    items = _items(below)
    is_banned = may_be_banned if ends_open or _surely_opens(block, items) else _is_an_activity
    return any(is_banned(item.text, block.text) for item in items)


def _is_set_as_a_heading(block: Block, first: Block) -> bool:
    is_right_above = not first.follows_gap or first.is_item or is_heading(block.text)
    return is_right_above and not block.is_item and could_be_a_heading(block.text)


def _surely_opens(block: Block, items: list[Block]) -> bool:
    """Whether the rows below it are its items, unlike those below a title or "Shower daily"."""
    has_items = any(item.is_item for item in items)
    is_the_sheets_own = is_title(block.text) and not says_no(block.text)
    return has_items and not (is_a_command(block.text) or is_the_sheets_own)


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
