"""Tell Word's arrow bullet from a clinician's "no". A pasted sheet has "Ø" for both.

Below "Do not:" it doesn't matter which one it was. Below "You may:" a list of arrows has one in
front of every item. Anywhere else the sign stays in the text, for the clinician to settle.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Iterator

from core.introductions import starts_with_a_null_sign, without_null_sign
from core.list_headings import side_of_items_below
from core.sheets.block import Block
from core.sheets.blocks import block_of
from core.sheets.tables import Table
from core.sheets.wording import is_written_like, sends_for_help
from core.sides import Side


def without_arrows(blocks: list[Block]) -> list[Block]:
    lists = list(_lists(blocks))
    return [
        block_of(_without_arrows_in_cells(block.table), block.follows_gap)
        if block.table
        else block
        for blocks_of_list, below in zip(lists, [*lists[1:], []])
        for block in _without_arrows_in_list(blocks_of_list, below[:1])
    ]


def _lists(blocks: list[Block]) -> Iterator[list[Block]]:
    """Each heading with the items right below it. Any other block comes alone."""
    blocks_so_far: list[Block] = []
    for block in blocks:
        if blocks_so_far and not _is_one_more_item(blocks_so_far, block):
            yield blocks_so_far
            blocks_so_far = []
        blocks_so_far.append(block)
    if blocks_so_far:
        yield blocks_so_far


def _is_one_more_item(above: list[Block], block: Block) -> bool:
    has_the_same_sign = all(map(_has_a_sign, (above[-1], block)))
    is_apart = block.follows_gap and len(above) > 1 and not has_the_same_sign
    is_marked = block.is_item or _has_a_sign(block) or _is_only_a_sign(above[-1])
    return is_marked and not (is_apart or _is_a_heading(block))


def _is_a_heading(block: Block) -> bool:
    words = without_null_sign(block.text)
    return words.endswith(":") or side_of_items_below(words) is not None


def _without_arrows_in_list(blocks: list[Block], below: list[Block]) -> list[Block]:
    heading, *items = blocks
    plain_heading = replace(heading, text=without_null_sign(heading.text))
    if side_of_items_below(plain_heading.text) is Side.dont:  # "Ø Do not:"
        heading = plain_heading
    may_be_items = [
        *items,
        *(block for block in below if _may_be_an_item_too(block, blocks[-1])),
    ]
    if not _are_arrows(heading.text, [item.text for item in may_be_items]):
        return [heading, *items]
    plain_items = (replace(item, text=without_null_sign(item.text)) for item in items)
    return [heading, *(item for item in plain_items if item.text)]


def _may_be_an_item_too(block: Block, last_item: Block) -> bool:
    """ "✓ Walk" or "Walk daily" below "Ø drive", also after an empty line."""
    is_alike = is_written_like(block.text, last_item.text) and not sends_for_help(
        block.text
    )
    return (block.is_item or is_alike) and not _is_a_heading(block)


def _without_arrows_in_cells(table: Table) -> Table:
    columns_with_arrows = {
        column
        for column, heading in enumerate(table.headings)
        if _are_arrows(
            heading, [cell.text for cell in table.cells if cell.column == column]
        )
    }
    cells = tuple(
        cell._replace(text=without_null_sign(cell.text))
        if cell.column in columns_with_arrows
        else cell
        for cell in table.cells
    )
    return table._replace(cells=cells)


def _are_arrows(heading: str, items: list[str]) -> bool:
    """Whether each "Ø" only marks an item. In front of some of what is OK, it can mean "no"."""
    side = side_of_items_below(heading)
    return side is Side.dont or (
        side is Side.do and all(map(starts_with_a_null_sign, items))
    )


def _has_a_sign(block: Block) -> bool:
    return starts_with_a_null_sign(block.text)


def _is_only_a_sign(block: Block) -> bool:
    return _has_a_sign(block) and not without_null_sign(block.text)
