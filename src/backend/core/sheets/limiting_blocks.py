"""Find the headings that say when the rows below them count, in which case or for whom.

"Take a bath" below "Goals for your third month" is wrong without it, so each row keeps the heading.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Optional

from core.limiting_headings import (
    is_advice,
    is_only_right_today,
    names_a_limit,
    names_the_operation,
    starts_with_a_limit,
)
from core.list_headings import could_be_a_heading
from core.sheets.block import Block
from core.sheets.wording import is_heading, opens_a_list


def with_limiting_headings_marked(blocks: list[Block]) -> list[Block]:
    return [
        replace(block, limits_its_rows=True)
        if below and _is_a_heading(block, above, below) and _limits_its_rows(block, above)
        else block
        for above, block, below in zip([None, *blocks], blocks, [*blocks[1:], None])
    ]


def _is_a_heading(block: Block, above: Optional[Block], below: Block) -> bool:
    if block.table or block.is_item or block.may_be_page_header or below.table:
        return False
    is_right_above = below.is_item or not below.follows_gap or is_heading(block.text)
    starts_a_part = above is None or block.follows_gap or starts_with_a_limit(block.text)
    has_other_capitals = block.text.isupper() and not below.text.isupper()
    is_no_item = starts_a_part or below.is_item or has_other_capitals
    is_one = block.text[:1].isupper() and could_be_a_heading(block.text)
    return is_right_above and is_no_item and is_one and not opens_a_list(block.text)


def _limits_its_rows(block: Block, above: Optional[Block]) -> bool:
    is_the_title = above is None and names_the_operation(block.text)
    is_wrong_in_a_line = is_only_right_today(block.text) or is_advice(block.text)
    return names_a_limit(block.text) and not (is_the_title or is_wrong_in_a_line)
