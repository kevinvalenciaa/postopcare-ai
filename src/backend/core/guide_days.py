"""The days a line applies to, read from its own words. The day of surgery is day 0.

Any doubt gives no days. The line then shows every day, which is never too short.
"""

from __future__ import annotations

import math
import re
from typing import NamedTuple, Optional

from core.action_words import says_to_call_the_clinic, sends_to_emergency_care
from core.checks.subjects import Subject, mentions
from core.quantities import HOURS_IN_DAY, Bound, Quantity, quantities, vague_lengths
from core.wording import sentences, straight_quotes


class Days(NamedTuple):
    first: Optional[int]
    last: Optional[int]  # None: no end


EVERY_DAY = Days(None, None)

_HOURS = re.compile(r"\b(?:hours?|hrs?)\b", re.IGNORECASE)
_DAYS_OR_WEEKS = re.compile(r"\b(?:days?|weeks?|wks?)\b", re.IGNORECASE)

# What comes before the time.
_AFTER = re.compile(r"\bafter (?:the first )?$", re.IGNORECASE)
_FOR = re.compile(
    r"\b(?:for|x) (?:up to )?$|(?:^|: |\b(?:for|in|during) )(?:the |your )?first $", re.IGNORECASE
)
_UNTIL = re.compile(r"\buntil $", re.IGNORECASE)

# What comes after it. "2 days after the drain comes out" doesn't count from the surgery.
_SURGERY = r"(?:after|following|from|of) (?:your |the )?(?:surgery|operation|procedure)\b"
_AFTER_SURGERY = re.compile(rf"^ {_SURGERY}", re.IGNORECASE)
_COUNTS_FROM_SOMETHING_ELSE = re.compile(
    rf"^ (?!{_SURGERY})(?:after|before|following|from|of|since)\b", re.IGNORECASE
)

_IN_DOUBT = re.compile(
    r"\b(?:if|when|whenever|unless|as long as|or longer|or more|at a time|at least|about|around)\b",
    re.IGNORECASE,
)
_BAN = r"(?:do not|don't|never|no|not|avoid)\b"
_COMMAND = (
    r"(?:you|only|call|change|check|clean|come|continue|cover|drink|eat|gently|keep|pat|put|remove"
    r"|replace|rest|shower|sleep|start|stay|stop|take|try|use|walk|wash|wear)\b"
)
_BAN_BESIDE_IT = re.compile(rf"(?:\b(?:and|but) |; ){_BAN}", re.IGNORECASE)
_RULE_AFTER_IT = re.compile(
    rf"(?:, |; |\(|[-–—] |\b(?:and|but|or|then) )(?:then )?(?:{_BAN}|{_COMMAND})", re.IGNORECASE
)
_OPENS_THE_SENTENCE = re.compile(
    r"(?:.*: )?(?:for |in |during |after )?(?:up to |the |your )?(?:first )?", re.IGNORECASE
)
_NEXT_STEP = re.compile(r"\b(?:but|then|after that)\b|;", re.IGNORECASE)
_HOLDS_FROM_THE_START = re.compile(rf"\b{_BAN}|\b(?:until|but|then)\b|;", re.IGNORECASE)
_JOINS_RULES = re.compile(r",|\b(?:and|or)\b", re.IGNORECASE)


def days_in(text: str) -> Days:
    """The one range of days that every sentence of a line gives, or else every day."""
    if _has_to_be_known_early(text):
        return EVERY_DAY
    return _the_only_one({_days_in_sentence(sentence) for sentence in sentences(text)})


def _has_to_be_known_early(text: str) -> bool:
    """A warning or a visit that first shows on its own day comes too late."""
    return (
        sends_to_emergency_care(text)
        or says_to_call_the_clinic(text)
        or mentions(Subject.visit, text)
    )


def _the_only_one(ranges: set[Days]) -> Days:
    return ranges.pop() if len(ranges) == 1 else EVERY_DAY


def _days_in_sentence(sentence: str) -> Days:
    sentence = straight_quotes(sentence)
    if vague_lengths(sentence) or _IN_DOUBT.search(sentence):
        return EVERY_DAY
    times = [amount for amount in quantities(sentence) if amount.is_time_limit]
    return _the_only_one({_days_of(time, sentence) for time in times})


def _days_of(time: Quantity, sentence: str) -> Days:
    before, after = sentence[: time.start], sentence[time.end :]
    if time.words.lower().startswith("first "):
        before += "first "
    is_until = _UNTIL.search(before) and _AFTER_SURGERY.search(after)
    if not _is_exact(time) or _COUNTS_FROM_SOMETHING_ELSE.search(after):
        return EVERY_DAY
    if _AFTER.search(before):
        has_earlier_rule = _has_an_earlier_rule(before, after)
        return EVERY_DAY if has_earlier_rule else Days(first=_first_day_after(time), last=None)
    if "until" in sentence.lower() and not is_until:
        return EVERY_DAY
    if (is_until or _FOR.search(before)) and not _gives_another_rule(before, after):
        return Days(first=0, last=_last_day_of(time))
    return EVERY_DAY


def _is_exact(time: Quantity) -> bool:
    """Months differ in length, and "at least 2 weeks" gives no last day."""
    is_counted_in_days = _HOURS.search(time.words) or _DAYS_OR_WEEKS.search(time.words)
    return bool(is_counted_in_days) and time.bound is not Bound.at_least


def _first_day_after(time: Quantity) -> int:
    return math.ceil(time.low / HOURS_IN_DAY)


def _last_day_of(time: Quantity) -> int:
    """24 hours run into the next day. 2 days are the day of surgery and the day after."""
    days = math.ceil(time.high / HOURS_IN_DAY)
    return days if _HOURS.search(time.words) else days - 1


def _has_an_earlier_rule(before: str, after: str) -> bool:
    """ "Shower after 2 days, but never scrub". Scrubbing isn't fine on the first day."""
    return bool(
        _HOLDS_FROM_THE_START.search(before + after)
        or _JOINS_RULES.search(before)
        or _gives_another_rule(before, after)
    )


def _gives_another_rule(before: str, after: str) -> bool:
    """ "Keep dry for 2 days and never scrub". The second rule doesn't end with the first."""
    if _OPENS_THE_SENTENCE.fullmatch(before):  # "For 2 days, rest and keep it dry"
        return _NEXT_STEP.search(after) is not None
    return bool(_BAN_BESIDE_IT.search(before) or _RULE_AFTER_IT.search(after))
