"""Keep a list with ticked and empty boxes in one line, so that nobody reads half of it."""

from __future__ import annotations

from itertools import groupby
from typing import Iterator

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
    for is_a_list, group in groupby(blocks, key=_is_an_item_with_a_box):
        rows = list(group)
        has_its_question_above = (
            whole and not whole[-1].table and is_an_answer_with_a_box(rows[0].text)
        )
        if is_a_list and has_its_question_above:
            rows.insert(0, whole.pop())
        if is_a_list and ticks_only_some(_text_of(rows)):
            whole.append(_in_one_line(rows))
        else:
            whole += _with_open_rows_whole(rows)
    return whole


def _with_open_rows_whole(rows: list[Block]) -> Iterator[Block]:
    for row in rows:
        yield _in_one_line([row]) if not row.table and leaves_its_boxes_open(row.text) else row


def _is_an_item_with_a_box(block: Block) -> bool:
    return not block.table and is_an_item_with_a_box(block.text)


def _text_of(rows: list[Block]) -> str:
    return "\n".join(row.text for row in rows)


def _in_one_line(rows: list[Block]) -> Block:
    cells = (Cell(_text_of(rows), None),)
    table = Table(headings=(), cells=cells, length=len(rows), is_row_by_row=True)
    return block_of(table, follows_gap=rows[0].follows_gap)
