"""Tell a line that only says what not to do from every other line.

Nothing stored says which one a line is, so this reads the wording. A line it is
unsure about is not an "avoid" line: "Don't drive" is still clear under Do, but
"Take your medicine" under Avoid would tell the patient the opposite.
"""

from __future__ import annotations

import re

_PART_BREAK = re.compile(r"(?<=[.!?])\s+|\n+|[;:]|\s[-–—]\s|,?\s+(?:but|instead)\b", re.IGNORECASE)
_LEAD_IN = (
    r"(?:and\s+)?"
    r"(?:(?:for|until|while|when|if|after|before|during)\b[^,]*,\s*)?"
    r"(?:please\s+)?"
)
_REASSURANCE = r"(?:worry|forget|hesitate|be afraid)\b"
_STATES_A_FACT = r"\b(?:is|are|was|were|need|needs|needed)\b"
_DONT = re.compile(
    rf"{_LEAD_IN}(?:"
    rf"(?:don't|do not|never)\s+(?!{_REASSURANCE})"
    r"|avoid\s"
    rf"|no\s(?!.*{_STATES_A_FACT})"
    r")",
    re.IGNORECASE,
)


def is_avoid_line(text: str) -> bool:
    """True when every sentence in the line is a "don't"."""
    parts = [part for part in map(_plain, _PART_BREAK.split(text)) if part]
    return bool(parts) and all(_DONT.match(part) for part in parts)


def _plain(part: str) -> str:
    """Straight apostrophes, and no bullet or quotation mark in front."""
    return re.sub(r"^\W+", "", part.replace("’", "'"))
