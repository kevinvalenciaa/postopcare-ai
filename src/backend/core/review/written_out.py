"""Tell the lines of a guide apart in what a reviewer writes in place of a table.

Rows copied from the table don't say what is OK. They stay one line, so that the page asks about it
as it asked about the table.
"""

from __future__ import annotations

import re
from itertools import groupby
from typing import Iterable

from core.checks.mixed_sides import what_is_mixed
from core.columns import has_columns
from core.list_headings import is_surely_good, points_below, side_of_items_below
from core.often_banned import is_often_banned
from core.review.plain_items import only_names_something
from core.sides import is_a_lone_sign
from db.models import ActionLevel

_SAYS_NOTHING = re.compile(r"[\s.*_=~–—•●○◦▪·-]*")  # an empty row, "-----" or a bullet


def lines_written(text: str) -> list[str]:
    """Each row is a line. A heading, as "Do not:", keeps the rows below it up to an empty row."""
    rows = [_with_single_spaces(row) for row in text.split("\n")]
    in_one_line = "\n".join(rows).strip("\n")
    lines = _apart(" ".join(row.split()) for row in rows)
    has_table_rows = has_columns(in_one_line) or any(map(_is_only_a_sign, rows))
    return [in_one_line] if has_table_rows or _leaves_it_open(lines, in_one_line) else lines


def _with_single_spaces(row: str) -> str:
    """The tabs between the cells stay."""
    return "\t".join(" ".join(cell.split()) for cell in row.split("\t"))


def _is_only_a_sign(row: str) -> bool:
    """ "✗", "No" or "👎", which says something about the words above it or below it."""
    has_words = any(map(str.isalnum, row))
    return is_a_lone_sign(row) or (_says_something(row) and not has_words)


def _leaves_it_open(lines: Iterable[str], in_one_line: str) -> bool:
    """Whether "Swim" and "Lift a child" come from a column that a browser copied without a tab."""
    is_unclear = what_is_mixed(in_one_line, ActionLevel.none) is not None
    return is_unclear and any(map(_only_names_an_activity, lines))


def _only_names_an_activity(line: str) -> bool:
    names_one = only_names_something(line) or is_often_banned(line)
    return names_one and not is_surely_good(line)


def _apart(rows: Iterable[str]) -> list[str]:
    blocks = (list(block) for is_text, block in groupby(rows, key=_says_something) if is_text)
    return [line for block in blocks for line in _lines_in(block)]


def _lines_in(block: list[str]) -> list[str]:
    heading = next((index for index, row in enumerate(block) if _heads_a_list(row)), len(block))
    lines, a_list = block[:heading], block[heading:]
    return [*lines, "\n".join(a_list)] if a_list else lines


def _says_something(row: str) -> bool:
    return _SAYS_NOTHING.fullmatch(row) is None


def _heads_a_list(row: str) -> bool:
    return row.endswith(":") or points_below(row) or side_of_items_below(row) is not None
