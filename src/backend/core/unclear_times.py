"""Find an activity with only a length of time, such as "Driving: 2 weeks" in a list.

It can mean from then on or until then, like the same words in a table with columns.
"""

from __future__ import annotations

import re

from core.headings import ACTIVITIES
from core.list_headings import is_clear_about_it
from core.often_banned import is_often_banned

_NUMBER = r"(?:\d+|an?|one|two|three|four|five|six|eight|ten|twelve)"
_LENGTH = (
    r"(?:(?:about|around|at\s+least|up\s+to)\s+)?"
    rf"{_NUMBER}(?:\s*(?:-|–|to|or)\s*{_NUMBER})?\s*(?:hours?|hrs?|days?|weeks?|wks?|months?|mos?)"
)
_ACTIVITY_AND_LENGTH = re.compile(
    rf"(?:(?P<heading>.+):\s+)??(?P<activity>[^:;?!(]*?[^\W\d])"
    rf"(?:\s*(?::|[-–—]|\()\s*{_LENGTH}(?:\s+after\s+(?:your\s+)?(?:surgery|operation))?|\s+{_LENGTH})"
    r"[\s.)]*",
    re.IGNORECASE,
)
_ENDS_WITH_AN_ACTIVITY = re.compile(rf"\b{ACTIVITIES}$", re.IGNORECASE)
# "Off work: 2 weeks", "Stay home from school: 3 days" and what is good to do from the start
_IS_CLEAR = re.compile(
    r"\b(?:off|out|from|miss(?:ed)?|walking|eating|drinking|food|exercises)\b", re.IGNORECASE
)


def leaves_the_time_open(sentence: str) -> bool:
    """ "Driving: 2 weeks", unlike "When you can go back to: Driving: 2 weeks"."""
    parts = _ACTIVITY_AND_LENGTH.fullmatch(sentence)
    if parts is None or is_clear_about_it(parts["heading"] or ""):
        return False
    return may_have_to_wait(parts["activity"])


def may_have_to_wait(activity: str) -> bool:
    """ "Driving" and "Return to work", unlike "Off work" and "Walking"."""
    is_one = is_often_banned(activity) or _ENDS_WITH_AN_ACTIVITY.search(activity) is not None
    return is_one and _IS_CLEAR.search(activity) is None
