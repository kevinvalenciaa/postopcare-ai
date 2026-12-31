"""Lists of symptoms below a heading that only looks like a ban.

"Some pain is expected. These are normal:" above "Bruising" and "Stop and rest if you:" above "Feel
dizzy" say what they mean. Any item that may be more than a harmless symptom leaves it open.
"""

from __future__ import annotations

import re
from typing import Sequence

from core.checks.warning_signs import names_a_sign
from core.harmless_words import has_only_harmless_words
from core.list_headings import is_surely_good, names_an_activity
from core.often_banned import is_often_banned
from core.wording import straight_quotes

_SAYS_THEY_ARE_NORMAL = re.compile(
    r"(?:.*\.\s+)?(?:(?:all\s+of\s+)?these|the\s+following)\s+(?:(?:symptoms|feelings|changes|things)"
    r"\s+)?are\s+(?:all\s+)?(?:normal|common|expected)\b",
    re.IGNORECASE,
)
_RESTS_WHEN_NEEDED = re.compile(  # unlike "Stop if you", which doesn't say what to stop
    r"(?:(?:stop|pause),?\s+(?:and\s+)?)?(?:rest|sit\s+down|lie\s+down|slow\s+down"
    r"|take\s+a\s+(?:break|rest))\s+(?:if|when)\s+you"
    r"(?:'re|\s+(?:are|feel|get|have|notice))?(?:\s+any\s+of\s+(?:these|the\s+following))?\W*",
    re.IGNORECASE,
)


def lists_only_symptoms(heading: str, items: Sequence[str]) -> bool:
    return _is_about_symptoms(straight_quotes(heading)) and not any(map(_may_be_more, items))


def _is_about_symptoms(heading: str) -> bool:
    says_they_are_normal = _SAYS_THEY_ARE_NORMAL.match(heading) is not None
    is_harmless = says_they_are_normal and has_only_harmless_words(heading)
    return is_harmless or _RESTS_WHEN_NEEDED.fullmatch(heading) is not None


def _may_be_more(item: str) -> bool:
    """ "Driving" is an activity, "Chest pain" a reason to get help, and "Rest often" advice."""
    is_about_what_to_do = names_an_activity(item) or is_often_banned(item) or is_surely_good(item)
    return is_about_what_to_do or names_a_sign(item)
