"""Keep a list with ticked and empty boxes in one line, so that nobody reads half of it."""

from __future__ import annotations

from typing import Iterator, Optional

from core.sheets.block import Block
from core.sheets.blocks import block_of
from core.sheets.tables import Cell, Table
from core.tick_boxes import (
    is_an_answer_with_a_box,
    is_an_item_with_a_box,
    leaves_its_boxes_open,
    ticks_only_some,
)


def with_open_boxes_whole(blocks: list[Block]) -> list[Block]:
    """ "☑ Driving" and "☐ Walking" as one line. Each of them needs the other to be understood."""
    whole: list[Block] = []
    groups = list(_lists_and_other_rows(blocks))
    for rows, below in zip(groups, [*groups[1:], []]):
        is_a_list = _is_an_item_with_a_box(rows[0])
        needs_its_question = is_a_list and is_an_answer_with_a_box(rows[0].text)
        if needs_its_question and whole and not whole[-1].table:
            rows.insert(0, whole.pop())
        if is_a_list and ticks_only_some(_text_of(rows)):
            whole.append(_in_one_line(rows))
        else:
            whole += _with_open_rows_whole(rows, below)
    return whole


def _lists_and_other_rows(blocks: list[Block]) -> Iterator[list[Block]]:
    """Each list with boxes, and with the items right below it that have none. Other rows alone."""
    boxes: list[Block] = []
    for block in blocks:
        if _is_an_item_with_a_box(block) or _is_one_more_item(block, boxes):
            boxes.append(block)
            continue
        if boxes:
            yield boxes
        yield [block]
        boxes = []
    if boxes:
        yield boxes


def _is_one_more_item(block: Block, boxes: list[Block]) -> bool:
    is_right_below = bool(boxes) and block.is_item and not (block.follows_gap or block.table)
    return is_right_below and ticks_only_some(_text_of(boxes))


def _with_open_rows_whole(rows: list[Block], below: list[Block]) -> Iterator[Block]:
    for row, following in zip(rows, [*rows[1:], *below[:1], None]):
        is_open = not row.table and leaves_its_boxes_open(row.text)
        yield _in_one_line([row]) if is_open and not _may_head(row, following) else row


def _may_head(row: Block, following: Optional[Block]) -> bool:
    """ "Exercise: ☐ Yes ☑ No" above "• Running", which could be what it bans."""
    return following is not None and following.is_item and not row.is_item


def _is_an_item_with_a_box(block: Block) -> bool:
    return not block.table and is_an_item_with_a_box(block.text)


def _text_of(rows: list[Block]) -> str:
    return "\n".join(row.text for row in rows)


def _in_one_line(rows: list[Block]) -> Block:
    cells = (Cell(_text_of(rows), None),)
    table = Table(headings=(), cells=cells, length=len(rows), is_row_by_row=True)
    return block_of(table, follows_gap=rows[0].follows_gap)
