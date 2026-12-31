"""Refuse a text that would keep the server busy for seconds, before any rule reads it.

The rules compare the rows of a sheet with each other, and look back over the words of a row, so
twice as many take four times as long. No sheet in our tests reaches these limits: the longest
has 236 rows, and with 11,600 characters it is almost as long as a sheet can be.
"""

from __future__ import annotations

import re
from typing import Optional

MAX_ROWS = 300
MAX_WORDS_AND_SIGNS_WITHOUT_A_BREAK = 500  # an empty space is a sign too

_BREAK = re.compile(r"(?<=[.!?:;•])\s|\n(?=[^\S\n]*\S)")
_WORD_OR_SIGN = re.compile(r"[a-z]+|[^\W\d_a-z]+[a-z]*|[\W\d_]")  # "aAaA" counts as three words


def why_it_is_not_read(text: str) -> Optional[str]:
    """In words for the person who pasted it. None for a text that can be read."""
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
