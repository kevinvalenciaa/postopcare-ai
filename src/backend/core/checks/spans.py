"""When a line applies, if that is clear: "Week 1:", "Weeks 2 to 3:", or the days it is shown on."""

from __future__ import annotations

import math
import re
from itertools import product
from typing import NamedTuple, Optional

from core.quantities import NUMBER, quantities
from db.models import Statement

_LEADS_IN = re.compile(r"\W*(?:(?:for|in|during|on)\s+)?(?:the\s+)?(?P<first>first\s+)?", re.I)
_IS_A_LENGTH = re.compile(rf"{NUMBER}\s", re.IGNORECASE)  # "2 weeks", unlike "week 2"
_UNIT = re.compile(r"day|week|month", re.IGNORECASE)
# "Week 1:" and "In week 1, ...", unlike "Week 1 and later:" and "Weeks 1, 2 and 3:".
_ENDS_THE_LABEL = re.compile(
    r"\s*(?:after\s+(?:your\s+|the\s+)?(?:surgery|operation|procedure)\s*)?"
    rf"(?::|\s?[-–—]\s|,(?!\s*(?:(?:and|or|then|to|day|week|month)s?\b|{NUMBER}\s*(?:[,:&–-]|and|to))))",
    re.IGNORECASE,
)


class Span(NamedTuple):
    counted_in: str  # weeks of the sheet and days of the app may start on different days
    first: float
    last: float

    def ends_before(self, other: Span) -> bool:
        return self.counted_in == other.counted_in and self.last < other.first


def spans_of(sentence: str, line: Statement) -> list[Span]:
    """None at all if a sentence of a line may apply at any time."""
    return [span for span in (_span_in_front(sentence), _days_shown(line)) if span]


def never_meet(one: list[Span], other: list[Span]) -> bool:
    return any(a.ends_before(b) or b.ends_before(a) for a, b in product(one, other))


def _span_in_front(sentence: str) -> Optional[Span]:
    times = [amount for amount in quantities(sentence) if amount.is_time_limit]
    if len(times) != 1:  # "Week 1: walk 4 times a day for 3 weeks"
        return None
    [time] = times
    leads_in = _LEADS_IN.fullmatch(sentence[: time.start])
    unit = _UNIT.search(time.words)
    if not (leads_in and unit and _ENDS_THE_LABEL.match(sentence[time.end :])):
        return None
    starts_at_once = leads_in["first"] is not None
    if starts_at_once != (_IS_A_LENGTH.match(time.words) is not None):
        return None
    return Span(unit[0].lower(), 0 if starts_at_once else time.low, time.high)


def _days_shown(line: Statement) -> Optional[Span]:
    if line.first_day is None and line.last_day is None:
        return None
    last = math.inf if line.last_day is None else line.last_day
    return Span("day shown", line.first_day or 0, last)
