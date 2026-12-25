"""Tell a line that only says what not to do from every other line.

Nothing stored says which one a line is, so this reads the wording. What counts as a "don't" is
decided in core/wording.py, for this and for the checks before approval. A line it is unsure
about is not an "avoid" line: "Don't drive" is still clear under Do, but "Take your medicine"
under Avoid would tell the patient the opposite.
"""

from __future__ import annotations

import re

from core.wording import instructions, opens_with_a_dont

# Even before a small letter, as in "No driving. take your medicine".
_SENTENCE_END = re.compile(r"(?<=[.!?])(?<!\bDr\.)\s+", re.IGNORECASE)


def is_avoid_line(text: str) -> bool:
    """True when every sentence in the line is a "don't"."""
    parts = [part for sentence in _SENTENCE_END.split(text) for part in instructions(sentence)]
    return bool(parts) and all(map(opens_with_a_dont, parts))
