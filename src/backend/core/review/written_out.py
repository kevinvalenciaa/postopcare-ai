"""Tell the lines of a guide apart in what a reviewer writes in place of a table."""

from __future__ import annotations

from itertools import groupby

from core.list_headings import points_below, side_of_items_below


def lines_written(text: str) -> list[str]:
    """Each row is a line. A heading, as "Do not:", keeps the rows below it up to an empty row."""
    rows = [" ".join(row.split()) for row in text.split("\n")]
    blocks = (list(block) for is_text, block in groupby(rows, key=_says_something) if is_text)
    return [line for block in blocks for line in _lines_in(block)]


def _lines_in(block: list[str]) -> list[str]:
    heading = next((index for index, row in enumerate(block) if _heads_a_list(row)), len(block))
    lines, a_list = block[:heading], block[heading:]
    return [*lines, "\n".join(a_list)] if a_list else lines


def _says_something(row: str) -> bool:
    """Unlike an empty row, or "-----"."""
    return any(map(str.isalnum, row))


def _heads_a_list(row: str) -> bool:
    return row.endswith(":") or points_below(row) or side_of_items_below(row) is not None
