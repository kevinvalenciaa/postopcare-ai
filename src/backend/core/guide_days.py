"""The days a line applies to, read from its own words. The day of surgery is day 0.

A line gets days only when it is surely one rule with one time, and a last day only when the rule is
surely about an activity we know. Any doubt gives none, and the line then shows every day: too long
is a nuisance, and too short can hurt someone.
"""

from __future__ import annotations

import math
import re
from typing import NamedTuple, Optional

from core.action_words import asks_for_help
from core.known_activities import is_about_a_known_activity, starts_again_with_a_new_one
from core.named_stages import Stage, stage_in_front
from core.one_rule import (
    is_a_ban,
    is_one_rule,
    is_plain_list,
    mentions_a_medicine,
    starts_something,
    without_labels,
    without_other_takes,
    without_permission,
)
from core.permissions import (
    allows_an_activity,
    is_surely_for_later,
    says_what_to_expect,
    without_alternatives,
)
from core.quantities import HOURS_IN_DAY, NUMBER, Bound, Quantity, quantities, vague_lengths
from core.visits import is_about_a_visit
from core.warning_headings import is_listed_as_a_warning
from core.wording import sentences, straight_quotes
from db.models import Topic


class Days(NamedTuple):
    first: Optional[int]
    last: Optional[int]  # None: no end


EVERY_DAY = Days(None, None)

_DAYS_IN_WEEK = 7
_HOURS = re.compile(r"\b(?:hours?|hrs?)\b", re.IGNORECASE)
_DAYS_OR_WEEKS = re.compile(r"\b(?:days?|weeks?|wks?)\b", re.IGNORECASE)
_NUMBERED_DAY = re.compile(rf"days?\s+{NUMBER}", re.IGNORECASE)
_NUMBERED_TIME = re.compile(rf"(?:day|week)s?\s+{NUMBER}", re.IGNORECASE)
# "4 more weeks" run from the day that the patient gets the sheet.
_ON_TOP = {"another", "additional", "extra", "further"}
_ON_TOP_AFTER = _ON_TOP | {"more", "longer"}

# What comes before the time.
_AFTER = re.compile(r"\bafter (?:the first |at least )?$", re.IGNORECASE)
_FOR = re.compile(
    r"\b(?:for|x) (?:up to )?$|(?:^|(?<=: )|\b(?:for|in|during) )(?:the |your )?first $",
    re.IGNORECASE,
)
_UNTIL = re.compile(r"\buntil $", re.IGNORECASE)
# "You may drive about 1 week after surgery" isn't exact, and "Rest the 2 days after surgery" lasts.
_CHANGES_THE_TIME = re.compile(
    r"\b(?:about|around|approximately|roughly|nearly|almost|as|early|soon|sometime|in|by|for|to|at"
    r"|from|on|until|the|first|next|last|past|starting|beginning) $",
    re.IGNORECASE,
)

# What can come after it. "2 days after the drain comes out" doesn't count from the surgery.
_AFTER_SURGERY = re.compile(
    r" (?:after|following|from|of) (?:your |the )?(?:surgery|operation|procedure)\b", re.IGNORECASE
)
_PURPOSE = re.compile(r"to (?:help|prevent|avoid|allow|let|protect|reduce)\b", re.IGNORECASE)
_LEADS_TO_THE_RULE = re.compile(r"\s*[:,]\s*|\s+")
_OPENS_A_LIST = re.compile(r"(?::(?!\d)|…)\s*\S")  # not "7:30"


class _Rule(NamedTuple):
    words: str  # without the time
    is_under_its_time: bool = False  # "First 24 hours: rest and drink fluids"
    has_its_own_heading: bool = False  # "First 6 weeks: DO NOT: smoke"


def days_in(text: str, topic: Topic) -> Days:
    """The one range of days that every sentence of a line gives, or else every day."""
    if _has_to_be_known_early(text):
        return EVERY_DAY
    ranges = {_days_in_sentence(sentence) for sentence in sentences(text)}
    days = ranges.pop() if len(ranges) == 1 else EVERY_DAY
    if topic is Topic.medicines and days.last is not None:
        return EVERY_DAY
    return days


def is_timed_in_hours(text: str) -> bool:
    """ "After 24 hours" is more exact than any day we could put beside it."""
    times = (amount for amount in quantities(text) if amount.is_time_limit)
    return any(_HOURS.search(time.words) for time in times)


def _has_to_be_known_early(text: str) -> bool:
    """A warning or a visit that first shows on its own day comes too late."""
    return asks_for_help(text) or is_listed_as_a_warning(text) or is_about_a_visit(text)


def _days_in_sentence(sentence: str) -> Days:
    sentence = straight_quotes(sentence)
    times = [amount for amount in quantities(sentence) if amount.is_time_limit]
    if len(times) != 1 or not _is_counted_in_days(times[0]):
        return EVERY_DAY
    is_vague = vague_lengths(sentence) or _comes_on_top(times[0], sentence)
    if is_vague:
        return EVERY_DAY
    days = _days_of(times[0], sentence)
    stage = stage_in_front(sentence)
    return _days_of_stage(stage) if stage and days == EVERY_DAY else days


def _days_of_stage(stage: Stage) -> Days:
    """ "DAYS 2 TO 10: No lifting." has both ends. "Week 6: You may drive." only begins then."""
    rule = _Rule(stage.rule.rstrip(" .!"), is_under_its_time=stage.is_a_heading)
    has_both_ends = 1 <= stage.first <= stage.last and _is_whole(stage)
    has_a_medicine = mentions_a_medicine(without_other_takes(rule.words))
    is_unsure = has_a_medicine or _has_a_heading_of_its_own(rule) or not _is_clear(rule)
    if not has_both_ends or is_unsure:
        return EVERY_DAY
    if is_surely_for_later(rule.words):
        return Days(_first_day_of(stage) or None, None)
    is_one_day = stage.unit == "day" and stage.first == stage.last  # "Day 2: No driving" may go on
    if is_one_day or _is_a_bare_activity(rule.words) or not _ends_for_good(rule.words):
        return EVERY_DAY
    # Under "Not yet", "No lifting" would read as if lifting were fine until then.
    first = _first_day_of(stage) if allows_an_activity(rule.words) else 0
    return Days(first, _last_day_in(stage))


def _has_a_heading_of_its_own(rule: _Rule) -> bool:
    """In "Weeks 1 to 6: DO NOT: smoke", the list under "DO NOT" may not end with the weeks."""
    return rule.is_under_its_time and ": " in rule.words


def _is_whole(stage: Stage) -> bool:
    """ "Week 2.5" starts and ends within a week, and "after 2 weeks" has no end."""
    return float(stage.first).is_integer() and float(stage.last).is_integer()


def _is_a_bare_activity(rule: str) -> bool:
    """ "Drive" may allow it from then on, so it has no last day. "Walk 10 minutes" has one."""
    return not quantities(rule) and is_surely_for_later(f"you may {rule}")


def _first_day_of(stage: Stage) -> int:
    """Week 1 is day 0 to 6. "Day 1" can be the day of surgery, or the day after it."""
    if stage.first == 1:
        return 0
    return int(stage.first) if stage.unit == "day" else int(stage.first - 1) * _DAYS_IN_WEEK


def _last_day_in(stage: Stage) -> int:
    return int(stage.last) if stage.unit == "day" else int(stage.last) * _DAYS_IN_WEEK - 1


def _is_counted_in_days(time: Quantity) -> bool:
    """Months differ in length."""
    return bool(_HOURS.search(time.words) or _DAYS_OR_WEEKS.search(time.words))


def _comes_on_top(time: Quantity, sentence: str) -> bool:
    before = _words_in(sentence[: time.start])[-1:]
    within_or_after = _words_in(time.words) + _words_in(sentence[time.end :])[:1]
    return bool(_ON_TOP.intersection(before) or _ON_TOP_AFTER.intersection(within_or_after))


def _words_in(text: str) -> list[str]:
    return [word.strip(".,:;!()").lower() for word in text.split()]


def _days_of(time: Quantity, sentence: str) -> Days:
    before, after = sentence[: time.start], sentence[time.end :]
    if time.words.lower().startswith("first "):
        before += "first "
    if starts := _AFTER.search(before):
        rule = _rule_around(before[: starts.start()], after)
        can_wait = rule is not None and _can_wait(rule, time)
        return Days(first=_first_day_after(time), last=None) if can_wait else EVERY_DAY
    if _can_wait_after_surgery(before, time, after):
        return Days(first=_first_day_past(time), last=None)
    if mentions_a_medicine(sentence) or time.bound is Bound.at_least:
        return EVERY_DAY
    lasts = None if _NUMBERED_TIME.match(time.words) else _FOR.search(before)
    ends = lasts or (_AFTER_SURGERY.match(after) and _UNTIL.search(before))
    rule = _rule_around(before[: ends.start()], after) if ends else None
    can_end = rule is not None and _is_clear(rule) and _ends_for_good(rule.words)
    is_sure = can_end and not rule.has_its_own_heading
    return Days(first=0, last=_last_day_of(time)) if is_sure else EVERY_DAY


def _ends_for_good(rule: str) -> bool:
    """ "Keep every new dressing on for 2 days" holds again after the next change."""
    return is_about_a_known_activity(rule) and not starts_again_with_a_new_one(rule)


def _rule_around(before: str, after: str) -> Optional[_Rule]:
    """The rule that a time belongs to. None if the time has more beside it than one rule."""
    counted_from = _AFTER_SURGERY.match(after)
    rest = after[counted_from.end() :] if counted_from else after
    if _adds_nothing(rest):
        return _Rule(before)
    leads = _LEADS_TO_THE_RULE.match(rest)
    if leads and not without_labels(before):
        words = rest[leads.end() :].rstrip(" .!")
        return _Rule(words, ":" in leads[0], _has_its_own_heading(words, leads[0]))
    return None


def _has_its_own_heading(words: str, joint: str) -> bool:
    """The list under "DO NOT" may go on after the "First 6 weeks" that stand above it.

    "For 6 weeks, do not: smoke" is one heading.
    """
    is_a_new_row = ":" in joint or (not joint.strip() and words[:1].isupper())
    return is_a_new_row and _OPENS_A_LIST.search(words) is not None


def _adds_nothing(rest: str) -> bool:
    rest = rest.strip(" .!)\"'")
    return not rest or (_PURPOSE.match(rest) is not None and is_one_rule(rest))


def _can_wait(rule: _Rule, time: Quantity) -> bool:
    """Whether a rule says nothing about the days before its time. Patients see it as "Not yet"."""
    if rule.has_its_own_heading and not is_surely_for_later(rule.words):
        return False
    words = without_permission(rule.words)
    if is_a_ban(rule.words) or is_a_ban(words) or says_what_to_expect(rule.words):
        return False
    is_a_start = starts_something(rule.words) and not _HOURS.search(time.words)
    if mentions_a_medicine(without_other_takes(rule.words)) and not is_a_start:
        return False
    if rule.words and not words:  # "Driving: after 1 week"
        return True
    if allows_an_activity(rule.words):
        words = without_alternatives(words)
    return _is_clear(rule._replace(words=words))


def _can_wait_after_surgery(before: str, time: Quantity, after: str) -> bool:
    """ "You may drive 1 week after surgery". "Rest 2 days after surgery" leaves out "for"."""
    if not _AFTER_SURGERY.match(after) or time.bound or _CHANGES_THE_TIME.search(before):
        return False
    rule = _rule_around(before, after)
    if rule is None or not is_surely_for_later(rule.words):
        return False
    return _can_wait(rule._replace(is_under_its_time=False), time)


def _is_clear(rule: _Rule) -> bool:
    return is_one_rule(rule.words) or (rule.is_under_its_time and is_plain_list(rule.words))


def _first_day_after(time: Quantity) -> int:
    """ "After day 2" is day 3, and "after 2 days" is day 2."""
    first = _first_day_past(time)
    return first + 1 if _NUMBERED_DAY.match(time.words) else first


def _first_day_past(time: Quantity) -> int:
    """The first day that is past the time for everyone, even after surgery late on day 0."""
    if _HOURS.search(time.words):
        return math.ceil(time.high / HOURS_IN_DAY) + 1
    return math.ceil(time.low / HOURS_IN_DAY)


def _last_day_of(time: Quantity) -> int:
    """24 hours run into the next day. 2 days are the day of surgery and the day after."""
    days = math.ceil(time.high / HOURS_IN_DAY)
    return days if _HOURS.search(time.words) else days - 1
