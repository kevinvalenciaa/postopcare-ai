"""Refuse a text that would keep the server busy for seconds, before any rule reads it.

The rules compare the rows of a sheet with each other, and look back over the words of a row, so
twice as many take four times as long. Ordinary sheets stay far below these limits: one of 12,000
characters has about 400 rows if each is a bullet of 30 characters. One that lost its line breaks
has up to 420 words and signs between two breaks, if no full stop has a space after it either.
"""

from __future__ import annotations

import re
from typing import Optional

from core.sheets.blocks import with_plain_row_ends

MAX_ROWS = 800
MAX_WORDS_AND_SIGNS_WITHOUT_A_BREAK = 1_000  # an empty space is a sign too

_BREAK = re.compile(r"(?<=[.!?:;•])\s|\n(?=[^\S\n]*\S)")
_WORD_OR_SIGN = re.compile(r"[a-z]+|[^\W\d_a-z]+[a-z]*|[\W\d_]")  # "aAaA" counts as three words


def why_it_is_not_read(text: str) -> Optional[str]:
    """In words for the person who pasted it. None for a text that can be read."""
    text = with_plain_row_ends(text)
    rows = sum(1 for row in text.splitlines() if row.strip())
    if rows > MAX_ROWS:
        return f"This text has {rows:,} rows, and a sheet can have up to {MAX_ROWS}."
    longest = max(len(_WORD_OR_SIGN.findall(stretch)) for stretch in _BREAK.split(text))
    if longest > MAX_WORDS_AND_SIGNS_WITHOUT_A_BREAK:
        return (
            "This text goes on too long without a full stop or a new row. "
            "Start each instruction on a new row."
        )
    return None
