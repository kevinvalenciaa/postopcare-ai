"""Read the amounts in a line: times, weights, temperatures, doses and counts.

Times are compared in hours, so "48 hours" and "2 days" are the same amount.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum, auto
from functools import lru_cache
from typing import Optional

HOURS_IN_DAY = 24
HOURS_IN_WEEK = 7 * HOURS_IN_DAY
# Calendar months differ, so "1 month" overlaps with "4 weeks" but isn't equal to it.
DAYS_IN_MONTH = (28, 31)
FEVER_RANGE = (95, 110)  # a bare number in this range, beside "fever", is in °F


class Measure(StrEnum):
    time = auto()
    weight = auto()  # pounds
    temperature = auto()  # °F
    dose = auto()  # milligrams, tablets
    count = auto()


class Bound(StrEnum):
    """Which way a limit runs. "At least 6 weeks" and "up to 6 weeks" are opposites."""

    at_least = auto()
    at_most = auto()


@dataclass(frozen=True)
class Quantity:
    measure: Measure
    low: float
    high: float  # the same as low, unless the text gives a range
    words: str  # as written
    start: int
    end: int
    bound: Optional[Bound] = None
    is_rate: bool = False  # "3 times a day", "every 4 hours", "6 caplets in 24 hours"

    def same_amount(self, other: Quantity) -> bool:
        return (self.measure, self.low, self.high) == (other.measure, other.low, other.high)

    def overlaps(self, other: Quantity) -> bool:
        return self.low <= other.high and other.low <= self.high

    def contradicts_bound(self, other: Quantity) -> bool:
        return None not in (self.bound, other.bound) and self.bound != other.bound

    @property
    def is_time_limit(self) -> bool:
        """Long enough to be a limit on recovery, unlike "20 minutes" or "every 4 hours"."""
        return self.measure is Measure.time and not self.is_rate and self.high >= 12


_NUMBER_WORDS = {
    word: value
    for value, word in enumerate(
        "one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
        "fifteen sixteen seventeen eighteen nineteen twenty".split(),
        start=1,
    )
} | {
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "twenty-four": 24,
    "forty-eight": 48,
    "seventy-two": 72,
}
_ORDINALS = {
    word: value
    for value, word in enumerate(
        "first second third fourth fifth sixth seventh eighth ninth tenth".split(), start=1
    )
}

WORD_NUMBER = "|".join(sorted(_NUMBER_WORDS, key=len, reverse=True))
ORDINAL_WORD = "|".join(_ORDINALS)
NUMBER = rf"(?:\d[\d,]*(?:\.\d+)?|\b(?:{WORD_NUMBER})\b)"
# Word and PDFs have more of them than a keyboard, and some people type two hyphens.
LONG_DASH = r"(?:--|[‒–—―])"
DASH = rf"(?:{LONG_DASH}|[-‐‑−])"
_RANGE = rf"(?P<low>{NUMBER})(?:\s*(?:{DASH}|to|or|and)\s*(?P<high>{NUMBER}))?"
_TIME_UNIT = r"(?:minutes?|mins?|hours?|hrs?|days?|nights?|weeks?|wks?|months?|years?)"
_POUNDS = r"(?:pounds?|lbs?)"
_KILOS = r"(?:kilograms?|kilos?|kgs?)"
DOSE_UNIT = (
    r"(?:mg|milligrams?|mcg|micrograms?|grams?|ml|milliliters?"
    r"|tablets?|tabs?|pills?|caplets?|capsules?|drops?)"
)
_UNITS = rf"""
    (?P<time>{_TIME_UNIT})\b
    |(?P<pounds>{_POUNDS})\b
    |(?P<kilos>{_KILOS})\b
    |(?P<celsius>(?:degrees?\s*|°\s*)(?:celsius|c)\b|c\b)
    |(?P<fahrenheit>(?:degrees?|°)(?:\s*(?:fahrenheit|f)\b)?|f\b)
    |(?P<dose>{DOSE_UNIT})\b
"""
_AMOUNT = re.compile(
    rf"(?<![\w.]){_RANGE}(?:[\s-]*(?:more\s+)?(?:{_UNITS}))?", re.IGNORECASE | re.VERBOSE
)

_BEFORE_A_UNIT = (
    r"(?:for|after|in|within|about|around|least|than|over|wait|nearly|almost|up\ to|first|until|x)"
)
_ONE_UNIT = re.compile(
    rf"\b{_BEFORE_A_UNIT}\s+(?P<amount>(?:(?:an?|the\ first)\s+)?(?P<unit>{_TIME_UNIT})"
    rf"(?P<or_two>\s+or\s+(?:two|so))?)\b",
    re.IGNORECASE | re.VERBOSE,
)
_ONE_UNIT_AFTER = re.compile(
    rf"\b(?P<amount>an?\s+(?P<unit>{_TIME_UNIT}))\s+(?:after|following)\b", re.IGNORECASE
)
_DAY_NUMBER = re.compile(
    rf"\b(?P<unit>day|week|month)s?\s+{_RANGE}\b"
    rf"(?!\s*(?:{_TIME_UNIT}|times|(?:{_POUNDS}|{_KILOS})\b))",
    re.IGNORECASE,
)
_ORDINAL_DAY = re.compile(
    rf"\b(?P<ordinal>{ORDINAL_WORD}|\d+(?:st|nd|rd|th))\s+(?P<unit>day|week|month)\b",
    re.IGNORECASE,
)
_DAY_AFTER = re.compile(
    r"\bthe\s+(?P<when>day\s+after|day\s+of|same\s+day\s+as)\s+(?:your\s+|the\s+)?"
    r"(?:surgery|operation|procedure)\b",
    re.IGNORECASE,
)

_NOT_AMOUNTS = re.compile(
    r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b"  # phone numbers
    r"|\b\d{3}[-.]\d{4}\b"
    r"|\b(?:911|999|111|988)\b"
    r"|\b24/7\b"
    r"|\b\d{1,2}(?::\d{2})?\s*(?:a\.?m\.?|p\.?m\.?)(?!\w)"  # clock times
    r"|\b\d{1,2}:\d{2}\b"
    r"|(?:^|(?<=\n))\s*\d{1,2}[.)]\s",  # list numbers
    re.IGNORECASE,
)

# "No more than" and "per day" are beside their amount. A whole page for each amount takes seconds.
_NEARBY_CHARACTERS = 200
_AT_LEAST = r"at least|no less than|not less than|minimum of|more than|over|above|longer than"
_AT_MOST = (
    r"at most|up to|no more than|not more than|never more than|maximum of|less than|under|below"
    r"|within|no longer than|no later than"
)
_BOUND_BEFORE = re.compile(
    rf"\b(?:(?P<at_most>{_AT_MOST})|(?P<at_least>{_AT_LEAST}))\s+(?:about\s+|around\s+)?$",
    re.IGNORECASE,
)
_BOUND_AFTER = re.compile(
    r"^\s*(?:°\s*f?\s*)?(?:(?P<at_most>or (?:less|under|sooner|below)|at (?:the )?most)"
    r"|(?P<at_least>or (?:more|longer|higher|above|over|later)|at least|minimum))\b",
    re.IGNORECASE,
)
_RATE_BEFORE = re.compile(r"\b(?:every|each|per)\s+(?:about\s+)?$", re.IGNORECASE)
_RATE_AFTER = re.compile(
    r"^\s*(?:more\s+)?(?:times?\b|(?:\w+\s+){0,2}(?:a|per|each|every)\s+(?:day|night|hour|week)\b)",
    re.IGNORECASE,
)
_AMOUNT_IN = re.compile(
    rf"(?:{NUMBER}\s+(?:[\w-]+\s+){{1,3}}|\b(?:once|twice|pad|bandage|dressing)\s+)"
    r"in\s+(?:an?\s+)?$",
    re.IGNORECASE,
)


_VAGUE_LENGTH = re.compile(
    r"(?<!every )(?<!each )(?<!per )"
    r"\b(?:(?:an? |the (?:first|next|last) )?(?:few|several|couple(?: of)?|number of)(?: more)?"
    r" (?:hours|days|nights|weeks|months)"
    r"|(?:for|in|after|over|within) (?:the (?:coming|following) )?(?:days|weeks|months)\b"
    r"(?! (?:and|to) )"
    r"|for a (?:little )?bit|a (?:little |good |short |long )?while"
    r"|(?<!as )(?:(?:fairly|very|pretty) )?(?:soon|shortly) after (?:your )?(?:surgery|operation)"
    r"|some time|a (?:short|long) (?:time|period))\b"
    r"(?! (?:early|ahead|in advance|before (?:you|it|they) runs?)\b)",
    re.IGNORECASE,
)


def vague_lengths(text: str) -> list[str]:
    """Lengths of time without a number, such as "a few days"."""
    return [match[0] for match in _VAGUE_LENGTH.finditer(text)]


def sets_a_limit(text: str) -> bool:
    """Whether a text gives a weight or a length of time, even a vague one."""
    has_amount = any(
        quantity.is_time_limit or quantity.measure is Measure.weight
        for quantity in quantities(text)
    )
    return has_amount or bool(vague_lengths(text))


@lru_cache(maxsize=4096)
def quantities(text: str) -> tuple[Quantity, ...]:
    """Every amount in a text, in order."""
    text = _blank_out_non_amounts(text)
    found = _read_days(text)
    text_without_days = _without(found, text)
    for read in (_read_single_units, _read_amounts):
        found += [
            quantity
            for quantity in read(text, text_without_days)
            if not any(quantity.start < other.end and other.start < quantity.end for other in found)
        ]
    return tuple(sorted(found, key=lambda quantity: quantity.start))


def _without(found: list[Quantity], text: str) -> str:
    """ "###### – 10 pounds" for "Week 2 – 10 pounds", which is no range from 2 to 10."""
    for quantity in found:
        text = text[: quantity.start] + "#" * (quantity.end - quantity.start) + text[quantity.end :]
    return text


def _blank_out_non_amounts(text: str) -> str:
    return _NOT_AMOUNTS.sub(lambda match: " " * len(match[0]), text)


def _read_days(text: str) -> list[Quantity]:
    """ "day 3", "weeks 1 to 2", "the third day" and "the day after surgery"."""
    found = []
    for match in _DAY_NUMBER.finditer(text):
        low, high = _range(match)
        found.append(_time(text, match.span(), low, high, match["unit"]))
    for match in _ORDINAL_DAY.finditer(text):
        ordinal = match["ordinal"].lower()
        number = _ORDINALS.get(ordinal) or int(re.sub(r"\D", "", ordinal))
        found.append(_time(text, match.span(), number, number, match["unit"]))
    for match in _DAY_AFTER.finditer(text):
        days = 1 if "after" in match["when"].lower() else 0
        found.append(_time(text, match.span(), days, days, "day"))
    return found


def _read_amounts(text: str, text_without_days: str) -> list[Quantity]:
    found = []
    for match in _AMOUNT.finditer(text_without_days):
        low, high = _range(match)
        span = match.span()
        if match["time"]:
            found.append(_time(text, span, low, high, match["time"]))
        elif match["pounds"]:
            found.append(_quantity(text, span, Measure.weight, low, high))
        elif match["kilos"]:
            found.append(_quantity(text, span, Measure.weight, low * 2.2, high * 2.2))
        elif match["celsius"]:
            found.append(
                _quantity(text, span, Measure.temperature, low * 1.8 + 32, high * 1.8 + 32)
            )
        elif match["fahrenheit"] or _is_bare_temperature(text, match, low):
            found.append(_quantity(text, span, Measure.temperature, low, high))
        elif match["dose"]:
            found.append(_quantity(text, span, Measure.dose, low, high))
        elif match["low"].lower() != "one":  # "one of your legs" is not an amount
            found.append(_quantity(text, span, Measure.count, low, high))
    return found


def _read_single_units(text: str, text_without_days: str) -> list[Quantity]:
    """ "a week", "the first day" and "a day or two"."""
    found = []
    for match in _ONE_UNIT.finditer(text_without_days):
        high = 2 if (match["or_two"] or "").lower().endswith("two") else 1
        if match["unit"].lower().endswith("s"):  # "for weeks" gives no number
            continue
        found.append(_time(text, match.span("amount"), 1, high, match["unit"]))
    for match in _ONE_UNIT_AFTER.finditer(text_without_days):
        found.append(_time(text, match.span("amount"), 1, 1, match["unit"]))
    return found


def _is_bare_temperature(text: str, match: re.Match, value: float) -> bool:
    """ "fever over 101" has no unit, but only a temperature fits."""
    before = text[max(0, match.start() - 60) : match.start()]
    is_beside_fever = re.search(r"\b(?:fever|temp(?:erature)?)\b", before, re.IGNORECASE)
    return bool(is_beside_fever) and FEVER_RANGE[0] <= value <= FEVER_RANGE[1]


def _range(match: re.Match) -> tuple[float, float]:
    low = number_value(match["low"])
    high = number_value(match["high"]) if match["high"] else low
    return low, high


def number_value(number: str) -> float:
    """3 for "3" and for "three"."""
    return _NUMBER_WORDS.get(number.lower()) or float(number.replace(",", ""))


def _time(text: str, span: tuple[int, int], low: float, high: float, unit: str) -> Quantity:
    unit = unit.lower()
    if unit.startswith("min"):
        hours = (1 / 60, 1 / 60)
    elif unit.startswith(("hour", "hr")):
        hours = (1, 1)
    elif unit.startswith(("day", "night")):
        hours = (HOURS_IN_DAY, HOURS_IN_DAY)
    elif unit.startswith(("week", "wk")):
        hours = (HOURS_IN_WEEK, HOURS_IN_WEEK)
    elif unit.startswith("month"):
        hours = (DAYS_IN_MONTH[0] * HOURS_IN_DAY, DAYS_IN_MONTH[1] * HOURS_IN_DAY)
    else:
        hours = (365 * HOURS_IN_DAY, 365 * HOURS_IN_DAY)
    return _quantity(text, span, Measure.time, low * hours[0], high * hours[1])


def _quantity(
    text: str, span: tuple[int, int], measure: Measure, low: float, high: float
) -> Quantity:
    start, end = span
    before = text[max(0, start - _NEARBY_CHARACTERS) : start]
    after = text[end : end + _NEARBY_CHARACTERS]
    return Quantity(
        measure=measure,
        low=round(low, 3),
        high=round(high, 3),
        words=text[start:end].strip(),
        start=start,
        end=end,
        bound=_bound(before, after),
        is_rate=bool(
            _RATE_BEFORE.search(before) or _RATE_AFTER.search(after) or _AMOUNT_IN.search(before)
        ),
    )


def _bound(before: str, after: str) -> Optional[Bound]:
    match = _BOUND_BEFORE.search(before) or _BOUND_AFTER.search(after)
    if match is None:
        return None
    return Bound.at_most if match["at_most"] else Bound.at_least
