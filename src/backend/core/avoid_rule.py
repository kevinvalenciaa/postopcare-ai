"""Tell a line that only says what not to do from every other line.

Nothing stored says which one a line is, so this reads the wording. What counts as a "don't" is
decided in core/wording.py, for this and for the checks before approval. A line it is unsure
about is not an "avoid" line: "Don't drive" is still clear under Do, but "Take your medicine"
under Avoid would tell the patient the opposite.
"""

from __future__ import annotations

import re

from core.dont_lists import read_dont_list
from core.headings import is_heading
from core.introductions import NOT_A_LAST_MARK
from core.wording import instructions, is_only_a_dont

# Even before a small letter, as in "No driving. take your medicine". "3." numbers a line.
_SENTENCE_END = re.compile(
    rf"(?<=[.!])(?<!\bDr\.)(?<!^\d\.)(?<!^\d\d\.)\s+{NOT_A_LAST_MARK}",
    re.IGNORECASE | re.MULTILINE,
)


def is_avoid_line(text: str) -> bool:
    """True when every sentence in the line is a "don't", whatever its heading."""
    dont_list = read_dont_list(text)
    if dont_list and dont_list.is_clear:
        return all(map(_only_says_donts, dont_list.single_donts))
    return _only_says_donts(text)


def _only_says_donts(text: str) -> bool:
    parts = [
        part
        for sentence in _SENTENCE_END.split(text)
        for part in instructions(sentence)
    ]
    advice = [part for part in parts if not is_heading(part)]
    return bool(advice) and all(map(is_only_a_dont, advice))
