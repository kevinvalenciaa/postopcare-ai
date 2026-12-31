"""Tell the cells of a pasted table by the tabs between them.

A tab isn't always one: it also comes behind a bullet or a number, and behind a label, as in
"Phone:<tab>555-0100".
"""

from __future__ import annotations

import re
from typing import Optional

from core.introductions import CROSSES, TICKS

_BULLET = r"(?:[•●○◦▪■▸►▶➢➤·∙⁃*–—\uf0a7\uf0b7\uf0d8-]|[o§Ø]|\(?(?:\d{1,2}|[a-zA-Z])[.)])"
_MARK_IN_FRONT = r"(?:[^\w\s\"'“‘(\[]{1,3}|[Oüþûý]|\d{1,2})"  # in the first column, also "✓" or "1"
_SIGN = rf"(?:[{TICKS}{CROSSES}]\ufe0f?[ ]+)"  # "o<tab>✗ Drive"
_TAB_BEHIND_A_MARK = re.compile(
    rf"(?P<mark>^[ ]*{_MARK_IN_FRONT}|(?:^|\t)[ ]*{_BULLET})[ ]*\t(?=[ ]*{_SIGN}?[^\W_])"
)
_TAB_BEHIND_A_LABEL = re.compile(r"(?<=\w:)[ ]*\t(?=[ ]*\S)")
_BLANK_LINE = re.compile(r"_{3,}")
EMPTY_CELL = "(empty)"


def cells_in(row: str, columns: Optional[int] = None) -> list[str]:
    """ "Lifting", "" and "✓" from "Lifting<tab><tab>✓". A row without columns is one cell.

    In a row with a tab for each of the columns, "1<tab>Clear liquids" isn't an item of a list.
    """
    if row.count("\t") + 1 == columns:
        return [" ".join(cell.split()) for cell in row.split("\t")]
    row = _TAB_BEHIND_A_LABEL.sub(" ", _TAB_BEHIND_A_MARK.sub(r"\g<mark> ", row.strip()))
    return [" ".join(cell.split()) for cell in row.split("\t")]


def with_marks_joined(row: str) -> str:
    """The row with a space for each tab behind a mark, so that every character keeps its place."""
    return _TAB_BEHIND_A_MARK.sub(lambda match: f"{match[0][:-1]} ", row)


def is_in_columns(row: str) -> bool:
    cells = cells_in(row)
    is_a_form = all(":" in cell for cell in cells) or _BLANK_LINE.search(row) is not None
    return len(cells) > 1 and not is_a_form


def has_columns(text: str) -> bool:
    return any(map(is_in_columns, text.split("\n")))


def with_empty_ends_named(row: str) -> str:
    """ "(empty)<tab>Swim" from "<tab>Swim", so that everyone can see that it is a table's row."""
    in_front = EMPTY_CELL if row.startswith("\t") else ""
    behind = EMPTY_CELL if row.endswith("\t") else ""
    return f"{in_front}{row}{behind}"
