"""Find words that a model says are in a text."""

from __future__ import annotations

import re
from typing import Optional

from core.wording import straight_quotes

_AROUND_A_QUOTE = " \t\n\"'.,;:"


def find_words(words: Optional[str], text: str) -> Optional[str]:
    """The words as the text has them, or None if it doesn't.

    Spacing, capitals and curly quotes don't count, nor do marks around the words. Whole words
    only: "drive" isn't in "driver".
    """
    wanted = straight_quotes(words or "").strip(_AROUND_A_QUOTE).split()
    if not wanted:
        return None
    pattern = r"(?<!\w)" + r"\s+".join(map(re.escape, wanted)) + r"(?!\w)"
    found = re.search(pattern, straight_quotes(text), re.IGNORECASE)
    return text[found.start() : found.end()] if found else None
