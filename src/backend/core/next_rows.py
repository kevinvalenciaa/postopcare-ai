"""Whether a text may run on into the next row of a sheet, where a paste lost the line break.

What stands in the next row can say something else entirely, so it must not count as a part of
the first one.
"""

from __future__ import annotations

import re

# "101°F", "101 ° or higher" and "over 101° for 2 days", unlike "at 8 ° No tub baths"
_DEGREES = re.compile(
    r"(?<=\d)(?:°| °(?=\s?(?:[fc]|fahrenheit|celsius|or|and)\b|\W*$))", re.IGNORECASE
)
_BETWEEN_NUMBERS = re.compile(r"(?<=\d)(?:\s?[-–]\s?|/)(?=\d)")
# "►", "|" and any other sign may be the bullet of a next row. So may "2)" and the "o" that a round
# bullet turns into.
_MAY_START_A_ROW = re.compile(
    r"[^\w\s,.!?:'\"()%&-]|_|\s-|-\s|\b\w{1,2}\)\s|(?-i:\s(?:[b-z]|[^\W\d_A-Za-z])\s)"
)


def has_a_sign_of_a_next_row(text: str) -> bool:
    """For a text with straight quotes, without the bullet in front of it."""
    return _MAY_START_A_ROW.search(_without_signs_in_amounts(text)) is not None


def _without_signs_in_amounts(text: str) -> str:
    """ "2 to 3 times" and "101 degrees F", where a sign doesn't start a row."""
    return _DEGREES.sub(" degrees ", _BETWEEN_NUMBERS.sub(" to ", text))
