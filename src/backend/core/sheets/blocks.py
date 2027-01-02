"""Read pasted text as blocks: one paragraph, heading or list item each.

It takes off list marks and puts lines back together that a PDF or a narrow column had wrapped.
Joining too much is safe, because the words stay in order. Splitting too much isn't: "drink
alcohol" on its own says the opposite of "Do not drive or / drink alcohol".
"""

from __future__ import annotations

import re
from dataclasses import replace
from itertools import takewhile
from typing import Iterator

from core.allowed_rows import allows_one_thing
from core.answers import starts_with_an_answer
from core.introductions import CROSSES, TICKS, WORD_CROSSES, WORD_TICKS
from core.known_steps import asks_for_something
from core.list_headings import (
    may_head_donts,
    names_an_activity,
    says_what_follows,
    side_of_items_below,
)
from core.often_banned import is_often_banned
from core.sheets.block import Block
from core.sheets.cut_rows import Seam
from core.sheets.lone_signs import read_lone_signs
from core.sheets.other_tables import read_other_table
from core.sheets.tables import Table, read_table, split_at_marks
from core.sheets.tables_by_time import read_table_by_time
from core.sheets.wording import (
    ends_sentence,
    is_heading,
    is_unfinished,
    opens_a_list,
    says_what_to_do,
    splits_an_amount,
    starts_mid_sentence,
)
from core.sides import Side, side_of_heading, side_of_mark, without_marks
from core.tick_boxes import ticks_only_some
from core.wording import split_dont

_WORD_MARK = re.compile(
    rf"(?P<start>^[ ]*|\t[ ]*|[ ]{{2,}})(?P<mark>[{WORD_TICKS}{WORD_CROSSES}])(?=[ \t]|$)",
    re.MULTILINE,
)
_BULLET = r"[•●○◦▪■▸►▶➢➤·∙⁃*✓✔✅\uf0a7\uf0b7\uf0d8]"
_MARK = re.compile(
    rf"(?!\([xX]\))(?P<mark>{_BULLET}+|(?:[-–—+o§]|#+|\(?\d{{1,2}}[.)]|\(?[a-zA-Z][.)])(?=\s))\s*"
)
_TAB_BEHIND_A_MARK = re.compile(
    rf"(?P<mark>(?:^|\t)[ ]*(?:{_BULLET}|[-–—+o§Ø{CROSSES}]|\d{{1,2}}[.)]))\t(?=\w)", re.MULTILINE
)
# Word's arrow "➢" is pasted as "Ø" and a tab. A "no" has a space behind it, unless the sheet
# has a column of signs: "✓", a tab and "Walk" above "Ø", a tab and "Drive".
_ROW_WITH_AN_ARROW = re.compile(r"^[ \t]*Ø[ ]*\t[ ]*(?=\S).*", re.MULTILINE)
_ARROW = re.compile(r"(?P<start>^[ \t]*|\t[ ]*)Ø[ ]*\t[ ]*(?=\S)")
_COLUMN_OF_SIGNS = re.compile(rf"^[ \t]*[{TICKS}{CROSSES}][ ]*\t", re.MULTILINE)
# "Do not: • drive • swim", unlike "Driving: • Yes ■ No"
_BULLET_IN_A_ROW = re.compile(r"(?<=\S)[ ]+(?=[•●▪■][ ](?!(?:yes|no)\b(?!\s+\w)))", re.IGNORECASE)
# These say something, so they stay in the text: "☐ No lifting", "✗ Driving", "Ø driving".
_KEPT_MARK = re.compile(rf"(?P<mark>[☐☑☒□❏❑❒∅{CROSSES}]|\[[ xX]?\]|\([ xX]\)|[Øø](?=\s))\s*(?=\S)")
_DIVIDER = re.compile(r"\s*(?P<sign>[*•·∙-])(?: ?(?P=sign)){2,}\s*")  # "* * *" between two lists
_ENDS_WITH_A_TIME = re.compile(r"\b(?:hours?|days?|weeks?|months?|today|tomorrow)$", re.IGNORECASE)
_NOT_SHOWN = dict.fromkeys(map(ord, "\u00ad\u200b\u200c\u200d\u2060\ufe0f\ufeff"))
_MAX_WORDS_OF_AN_ITEM = 6
_NEARLY_FULL = 0.75  # of the longest row. Letters differ in width, so a full row can be shorter


def read_blocks(text: str) -> list[Block]:
    rows = _with_bare_items_marked(_rows(text))
    full_length = _NEARLY_FULL * max((row.last_row_length for row in rows), default=0)
    blocks: list[Block] = []
    for index, row in enumerate(rows):
        if blocks and _continues(blocks, rows[index:], full_length):
            blocks[-1] = _joined(blocks[-1], row)
        elif blocks and Seam(blocks[-1], rows[index:], full_length).may_join_a_dont():
            blocks[-1] = _kept_together(blocks[-1], row)
        else:
            blocks.append(row)
    return _with_openings_marked(blocks)


def _with_openings_marked(blocks: list[Block]) -> list[Block]:
    """ "Avoid the following." opens the list right below it, as "Avoid the following:" does."""
    marked = list(blocks)
    for index, (block, first) in enumerate(zip(blocks, blocks[1:])):
        follows_a_list = index > 0 and blocks[index - 1].is_item and not block.follows_gap
        can_open = not (block.table or block.is_item or follows_a_list)
        if can_open and says_what_follows(block.text) and _is_opened_by(block, first):
            marked[index] = replace(block, text=_opening(block))
    return marked


def _opening(sentence: Block) -> str:
    return sentence.text.rstrip(" .!") + ":"


def _is_opened_by(sentence: Block, first: Block) -> bool:
    if first.table or first.is_item:
        return True
    is_bare = len(first.text.split()) <= _MAX_WORDS_OF_AN_ITEM and not ends_sentence(first.text)
    is_a_ban = side_of_items_below(_opening(sentence)) is Side.dont
    return is_bare and (is_a_ban or not first.follows_gap)


def _with_bare_items_marked(rows: list[Block]) -> list[Block]:
    """ "Drive" and "swim" below "Too soon for" are no rest of a sentence that was wrapped."""
    items: set[int] = set()
    for index, row in enumerate(rows):
        if row.table or row.is_item or not may_head_donts(row.text):
            continue
        first = index + 1
        items.update(range(first, first + len(_bare_items(rows[first:]))))
    return [
        replace(row, starts_an_item=True) if index in items else row
        for index, row in enumerate(rows)
    ]


def _bare_items(below: list[Block]) -> list[Block]:
    items = list(takewhile(_is_a_bare_activity, below))
    has_capitals = bool(items) and items[0].text[0].isupper()
    return items if has_capitals or len(items) > 1 else []


def _is_a_bare_activity(row: Block) -> bool:
    is_bare = not (row.table or row.is_item or row.follows_gap)
    is_short = len(row.text.split()) <= _MAX_WORDS_OF_AN_ITEM
    text = row.text.rstrip(".")
    return is_bare and is_short and (names_an_activity(text) or is_often_banned(text))


def _rows(text: str) -> list[Block]:
    rows: list[Block] = []
    empty_rows = 0
    lone_mark = ""
    for line in _lines_and_tables(_clean(text).split("\n")):
        if isinstance(line, Table):
            rows.append(_table_block(line, follows_gap=empty_rows > 0))
            empty_rows, lone_mark = 0, ""
            continue
        if not line.strip() or _DIVIDER.fullmatch(line):
            empty_rows += 1
            continue
        row = read_row(line, follows_gap=empty_rows > 0)
        if row.is_item and not row.text:  # the bullet was copied as a line of its own
            lone_mark = row.mark
            continue
        if row.is_item and side_of_mark(lone_mark):  # "✓" above "• Walk" is a heading
            rows.append(Block(lone_mark, follows_gap=empty_rows > 0))
            empty_rows = 0
        rows.append(replace(row, mark=row.mark or lone_mark, empty_rows_above=empty_rows))
        empty_rows, lone_mark = 0, ""
    return rows


def _lines_and_tables(lines: list[str]) -> Iterator[str | Table]:
    index = 0
    read_for_signs = 0
    while index < len(lines):
        if by_time := read_table_by_time(lines[index:]):
            yield from by_time.parts
            index += by_time.length
            continue
        if table := read_table(lines[index:]) or read_other_table(lines[index:]):
            yield table
            index += table.length
            continue
        is_first = index == 0 or not lines[index - 1].strip()
        if is_first and index >= read_for_signs and (block := read_lone_signs(lines[index:])):
            read_for_signs = index + block.length
            if block.rows:
                yield from block.rows
                index += block.length
                continue
        for item in split_at_marks(lines[index].expandtabs(4)):
            yield from _items_in_a_row(item)
        index += 1


def _items_in_a_row(row: str) -> list[str]:
    """ "Do not:", "• drive" and "• swim" from "Do not: drive • swim", unlike "□ Drive ■ Swim"."""
    if ticks_only_some(row):
        return [row]
    first, *others = _BULLET_IN_A_ROW.split(row)
    opening, _, item = first.partition(": ")
    if others and item and says_what_to_do(opening):
        return [f"{opening}:", f"• {item}", *others]
    return [first, *others]


def _table_block(table: Table, follows_gap: bool) -> Block:
    cells = tuple(
        cell if cell.column is None else cell._replace(text=read_row(cell.text).text)
        for cell in table.cells
    )
    return block_of(table._replace(cells=cells), follows_gap)


def block_of(table: Table, follows_gap: bool) -> Block:
    words = "\n".join([*table.headings, *(cell.text for cell in table.cells)])
    return Block(words, follows_gap=follows_gap, table=table)


def with_plain_row_ends(text: str) -> str:
    """Word's soft line break and a "\\r" alone start a new row too."""
    return re.sub(r"\r\n?|[\v\f\u2028\u2029]", "\n", text)


def _clean(text: str) -> str:
    text = with_plain_row_ends(text)
    text = text.translate(_NOT_SHOWN).replace("\u00a0", " ")
    if not _COLUMN_OF_SIGNS.search(text):
        text = _ROW_WITH_AN_ARROW.sub(_with_plain_arrows, text)
    text = _WORD_MARK.sub(_plain_mark, text)
    return _TAB_BEHIND_A_MARK.sub(r"\g<mark> ", text)


def _with_plain_arrows(row: re.Match[str]) -> str:
    return _ARROW.sub(r"\g<start>➢ ", row[0])


def _plain_mark(word_mark: re.Match[str]) -> str:
    return f"{word_mark['start']}{'✓' if word_mark['mark'] in WORD_TICKS else '✗'}"


def read_row(line: str, follows_gap: bool = False) -> Block:
    content = line.strip()
    mark = _MARK.match(content + " ")
    kept_mark = _KEPT_MARK.match(content)
    row = Block(
        text=" ".join(content[mark.end() :].split()) if mark else " ".join(content.split()),
        mark=(mark or kept_mark)["mark"] if mark or kept_mark else "",
        indent=len(line) - len(line.lstrip()),
        follows_gap=follows_gap,
        last_row_length=len(line.rstrip()),
    )
    is_marked_heading = row.text and side_of_heading(content)  # "✓ OK to do" is no item
    return replace(row, text=without_marks(content), mark="") if is_marked_heading else row


def _continues(blocks: list[Block], below: list[Block], full_length: float) -> bool:
    """Whether the first row below carries on the block above it."""
    above, row = blocks[-1], below[0]
    if row.table or above.table:
        return False
    is_full = above.last_row_length >= full_length
    if above.is_cut or row.is_item or starts_with_an_answer(row.text):
        return False
    if splits_an_amount(above.text, row.text):
        return True
    joins_a_dont = Seam(above, below, full_length).joins_a_dont()
    if joins_a_dont is not None:
        return joins_a_dont
    if _starts_a_list(above, is_full) or row.starts_an_item:
        return False
    if is_unfinished(above.text):
        return True
    if row.follows_gap or (is_heading(above.text) and not above.is_item):
        return False
    if above.is_item and row.indent > above.indent:
        return True
    goes_on = starts_mid_sentence(row.text) and not _is_a_dont_of_its_own(above, row)
    return goes_on and (is_full or not _is_in_a_list_without_marks(blocks))


def _is_a_dont_of_its_own(above: Block, row: Block) -> bool:
    """ "no lifting for 6 weeks" below "You may shower after 2 days", unlike below "You can eat"."""
    if split_dont(row.text) is None or _ENDS_WITH_A_TIME.search(above.text) is None:
        return False
    return allows_one_thing(above.text) or asks_for_something(above.text)


def _kept_together(above: Block, row: Block) -> Block:
    return replace(
        above,
        text=f"{above.text}\n{row.text}",
        last_row_length=row.last_row_length,
        is_cut=True,
    )


def _starts_a_list(block: Block, is_full: bool) -> bool:
    is_heading_of_a_side = side_of_heading(block.text) is not None
    ends_early = not is_full or block.text.endswith(":")
    return is_heading_of_a_side or (ends_early and opens_a_list(block.text))


def _is_in_a_list_without_marks(blocks: list[Block]) -> bool:
    """Whether the rows above, up to the last gap, follow words such as "Do not:"."""
    for index in range(len(blocks) - 1, 0, -1):
        if blocks[index].is_item or blocks[index - 1].table:
            return False
        if opens_a_list(blocks[index - 1].text):
            return True
        if blocks[index].follows_gap:
            return False
    return False


def _joined(block: Block, row: Block) -> Block:
    is_cut_word = block.text.endswith("-") and not block.text.endswith(" -")
    space = "" if is_cut_word else " "
    return replace(
        block, text=f"{block.text}{space}{row.text}", last_row_length=row.last_row_length
    )
