"""The stage of recovery that a sentence names: "Week 1:", "Days 2 to 10:" or "for 2 weeks"."""

from __future__ import annotations

import math
import re
from typing import Iterable, NamedTuple, Optional

from core.headings import TIME_WORDS
from core.quantities import (
    DASH,
    DAYS_IN_MONTH,
    HOURS_IN_DAY,
    HOURS_IN_WEEK,
    LONG_DASH,
    NUMBER,
    Quantity,
    quantities,
)

_LEADS_IN = re.compile(
    r"\W*(?:(?:for|in|during|on|(?P<after>after))\s+)?(?:the\s+)?(?P<first>first\s+)?",
    re.IGNORECASE,
)
_NUMBERED = re.compile(rf"(?:day|week|month)s?\s+{NUMBER}", re.IGNORECASE)
_IS_A_LENGTH = re.compile(rf"{NUMBER}\s", re.IGNORECASE)  # "2 weeks", unlike "week 2"
_UNIT = re.compile(r"day|week|month", re.IGNORECASE)
_HOURS_IN = {
    "day": (HOURS_IN_DAY, HOURS_IN_DAY),
    "week": (HOURS_IN_WEEK, HOURS_IN_WEEK),
    "month": tuple(days * HOURS_IN_DAY for days in DAYS_IN_MONTH),
}
# Characters. Reading the rest of a long line behind each of its dashes takes seconds.
_MAX_LENGTH_OF_A_TIME = 100
_ONLY_A_TIME = re.compile(rf"\W*(?:(?:for|in|during|by)\s+)?{TIME_WORDS}\W*", re.IGNORECASE)
_AFTER_SURGERY = r"(?:\s*after\s+(?:your\s+|the\s+)?(?:surgery|operation|procedure))?\s*"
# "Week 1 – No driving", "Week 1—no driving" and "Week 1-No driving".
_DASH_BEHIND = rf"\s?{DASH}\s|\s?{LONG_DASH}(?=[^\W\d])|\s?{DASH}(?-i:(?=[A-Z]))"
# "Week 1:" and "In week 1, ...", unlike "Week 1 and later:" and "Weeks 1, 2 and 3:".
_ENDS_THE_LABEL = re.compile(
    rf"{_AFTER_SURGERY}"
    rf"(?P<joint>:|{_DASH_BEHIND}"
    rf"|,(?!\s*(?:(?:and|or|then|to|day|week|month)s?\b|{NUMBER}\s*(?:[,:&]|{DASH}|and|to)))"
    r"|(?=\byou\s+(?:may|can|should|must)\b))",
    re.IGNORECASE,
)
_ENDS_THE_SENTENCE = re.compile(rf"{_AFTER_SURGERY}\W*", re.IGNORECASE)
_LASTS = re.compile(r"\s+for\s+(?:the\s+)?(?:first\s+)?$", re.IGNORECASE)
_BEGINS_AFTER = re.compile(r"\s+after\s+(?:the\s+)?(?:first\s+)?$", re.IGNORECASE)
# "You may lift 5 pounds until 2 weeks after surgery" ends then.
_ENDS_THEN = re.compile(
    r"\b(?:until|till|before|by|for|within|during|through|throughout)\b|\b(?:than|to|the|first)\s*$",
    re.IGNORECASE,
)
_MAY_START_LATER = re.compile(
    r"\b(?:after|before|once|when|while|if|until|from|since|start\w*|then)\b", re.IGNORECASE
)


class Stage(NamedTuple):
    """ "Weeks 3 to 4" is 3 to 4, "first 2 weeks" 0 to 2, and "after 2 weeks" just past 2 to inf."""

    unit: str  # stages in different units are never compared: week 2 can start on day 7 or 8
    first: float
    last: float
    rule: str = ""  # what the sentence says about the stage
    joint: str = ""  # what stands between the time and the rule, as the colon in "Week 1:"
    is_numbered: bool = False  # "weeks 1 to 2", unlike "for 2 weeks"

    @property
    def start(self) -> int:
        """ "After 2 weeks" and "week 3" start together. So do "for 2 weeks" and "week 1"."""
        return max(math.ceil(self.first), 1)

    def ends_before(self, other: Stage) -> bool:
        return self.unit == other.unit and self.last < other.first

    def never_meets(self, other: Stage) -> bool:
        return self.ends_before(other) or other.ends_before(self)


def is_numbered(time: Quantity) -> bool:
    """ "Week 2" and "days 1 to 3" have their place after surgery. "2 weeks" is a length."""
    return _NUMBERED.match(time.words) is not None


def stage_in_front(sentence: str) -> Optional[Stage]:
    time = _only_time_in(sentence)
    if time is None:
        return None
    leads_in = _LEADS_IN.fullmatch(sentence[: time.start])
    label_ends = _ENDS_THE_LABEL.match(sentence[time.end :])
    if not (leads_in and label_ends):
        return None
    if not leads_in["after"] and _is_a_length(time) != bool(leads_in["first"]):
        return None
    unit, first, last = _in_units(time)
    if leads_in["after"]:
        first, last = math.nextafter(last, math.inf), math.inf
    elif leads_in["first"]:
        first = 0
    rule = sentence[time.end + label_ends.end() :].strip()
    return Stage(unit, first, last, rule, label_ends["joint"], is_numbered(time))


def is_only_a_time(text: str) -> bool:
    """ "Weeks 1 to 5", "for 48 hours" and "2 weeks after surgery", without a rule."""
    if len(text) > _MAX_LENGTH_OF_A_TIME or _ONLY_A_TIME.fullmatch(text) is None:
        return False
    return any(amount.is_time_limit for amount in quantities(text))


def stage_from_surgery(sentence: str) -> Optional[Stage]:
    """ "Do not drive for 5 weeks": weeks 1 to 5."""
    time = _only_time_in(sentence)
    if time is None or not _is_a_length(time):
        return None
    rule = _LASTS.sub("", sentence[: time.start])
    lasts = rule != sentence[: time.start] and _ENDS_THE_SENTENCE.fullmatch(sentence[time.end :])
    if not lasts or _MAY_START_LATER.search(rule):
        return None
    unit, _, last = _in_units(time)
    return Stage(unit, 0, last, rule.strip())


def stage_after(sentence: str) -> Optional[Stage]:
    """ "You may drive after 2 weeks"."""
    time = _only_time_in(sentence)
    if time is None:
        return None
    rule = _BEGINS_AFTER.sub("", sentence[: time.start])
    says_after = rule != sentence[: time.start]
    return _from_then_on(sentence, time, rule) if says_after else None


def stage_since_surgery(sentence: str) -> Optional[Stage]:
    """ "You may drive 2 weeks after surgery"."""
    time = _only_time_in(sentence)
    if time is None or "after" not in sentence[time.end :].lower():
        return None
    return _from_then_on(sentence, time, sentence[: time.start])


def _from_then_on(sentence: str, time: Quantity, rule: str) -> Optional[Stage]:
    if _ENDS_THEN.search(rule) or not _ENDS_THE_SENTENCE.fullmatch(sentence[time.end :]):
        return None
    unit, _, last = _in_units(time)
    return Stage(unit, math.nextafter(last, math.inf), math.inf, rule.strip())


class NamedStages:
    """The stages that a guide names for one thing. Each pair is compared, so answers are kept."""

    def __init__(self, stages: Iterable[Stage]) -> None:
        self._in_order = sorted(stages, key=lambda stage: stage.first)
        self._counted_from_zero = {
            stage.unit for stage in self._in_order if stage.is_numbered and stage.first == 0
        }
        self._reached: dict[tuple[str, float], float] = {}

    def share_a_time(self, earlier: Stage, later: Stage) -> bool:
        """Whether a week or a day is in both. "Weeks 1 to 2" and "weeks 2 to 6" share week 2."""
        if earlier.unit != later.unit or earlier.last < later.first:
            return False
        only_touch = earlier.first < later.first == earlier.last
        return not (only_touch and self._ends_where_the_next_begins(earlier))

    def _ends_where_the_next_begins(self, stage: Stage) -> bool:
        """After "for 3 days" comes day 3, and after "weeks 0 to 2" come "weeks 2 to 6"."""
        is_a_length_in_days = stage.unit == "day" and not stage.is_numbered
        return is_a_length_in_days or stage.unit in self._counted_from_zero

    def join_up(self, earlier: Stage, later: Stage) -> bool:
        """Whether no week is left open between two stages: other stages can fill the gap."""
        return later.first <= self._reached_from(earlier.last, later.unit) + 1

    def _reached_from(self, last: float, unit: str) -> float:
        """The end of the stages that follow a week or a day without a gap."""
        if (unit, last) not in self._reached:
            reached = last
            for stage in self._in_order:
                if stage.unit == unit and stage.first <= reached + 1:
                    reached = max(reached, stage.last)
            self._reached[unit, last] = reached
        return self._reached[unit, last]


def _only_time_in(sentence: str) -> Optional[Quantity]:
    """None if there is another: "Week 1: walk 4 times a day for 3 weeks"."""
    times = [amount for amount in quantities(sentence) if amount.is_time_limit]
    has_one_in_days = len(times) == 1 and _UNIT.search(times[0].words)
    return times[0] if has_one_in_days else None


def _is_a_length(time: Quantity) -> bool:
    return _IS_A_LENGTH.match(time.words) is not None


def _in_units(time: Quantity) -> tuple[str, float, float]:
    unit = _UNIT.search(time.words)[0].lower()
    shortest, longest = _HOURS_IN[unit]
    return unit, time.low / shortest, time.high / longest
