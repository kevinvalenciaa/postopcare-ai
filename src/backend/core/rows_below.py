"""Decide whether a row of a sheet may belong to the row above it. Every reader of sheets asks here.

In one line, the row above limits the row below it. "Call 911 if you have chest pain." below
"OK after 2 weeks:" would wait for two weeks, and "Swimming: after 4 weeks" below "Shower: after
2 days" would have two times.
"""

from __future__ import annotations

import re
from enum import Enum, auto
from functools import lru_cache

from core.allowed_rows import (
    allows_one_thing,
    belongs_below,
    goes_on_below,
    is_surely_apart_from,
    may_allow_something,
    names_what_can_be_allowed,
)
from core.action_words import gives_a_reason_to_get_help
from core.answers import is_an_answer
from core.avoid_rule import is_avoid_line
from core.cases import names_a_case
from core.checks.warning_signs import names_a_sign
from core.commands import starts_with_a_command
from core.headings import ACTIVITIES, names_a_topic
from core.known_steps import asks_for_something
from core.limiting_headings import (
    asks_for_help,
    names_a_limit,
    names_a_time,
    names_what_is_below,
    says_only_when,
    starts_with_a_limit,
)
from core.list_headings import could_be_an_item, is_surely_good, is_unclear, names_an_activity
from core.quantities import Measure, quantities
from core.sheets.wording import (
    allows_a_list,
    ends_sentence,
    is_a_ban,
    is_title,
    needs_its_heading,
    only_gives_a_dose,
    only_gives_a_time,
    only_names_a_subject,
    points_back,
)

_LABEL_AND_ADVICE = re.compile(
    r"(?P<label>[^:.;?!\n]{1,40}?)(?::\s*|\s+[-–—]\s+)(?P<advice>\w.*)", re.DOTALL
)
_ONE_ACTIVITY = re.compile(  # unlike "Activity" and "Diet"
    rf"\b(?!activit|exercis|food|eating){ACTIVITIES}\b", re.IGNORECASE
)
_FROM_OR_UNTIL = re.compile(r"(?:after|for|from|in|starting|until)\b", re.IGNORECASE)
_A_VISIT = re.compile(r"\b(?:follow[- ]?up|visit|appointment|check-?up)\b", re.IGNORECASE)


class _Takes(Enum):
    """Which rows may belong to the row above them."""

    only_its_rest = auto()  # "Pain: take Tylenol for 3 days", also "Every 6 hours"
    its_own_activities = auto()  # "Activity: OK after 2 weeks"
    what_is_ok = auto()  # "OK after 2 weeks:"
    all_but_help = auto()  # "Week 1:"
    all_about_it = auto()  # "Drain:", also "Call us if it falls out."
    everything = auto()  # "Do not:", "Call us if:" and "If you have a drain:"


def may_belong_below(above: str, row: str) -> bool:
    takes = _takes(above)
    if has_words_of_its_own(above) and (_sends_for_help(row) or is_avoid_line(row)):
        return False
    if takes is _Takes.everything:
        return True
    if _sends_for_help(row):
        return takes is _Takes.all_about_it and needs_its_heading(row)
    if takes is _Takes.only_its_rest:
        return _is_the_rest(row)
    if takes in (_Takes.all_but_help, _Takes.all_about_it):
        return True
    if is_avoid_line(row) or has_its_own_advice(row):
        return False
    return takes is _Takes.what_is_ok or belongs_below(above, row)


def may_be_nested_below(above: str, row: str) -> bool:
    """For a row set further in than the bullet above it, such as "Golf" below "Activity: light"."""
    if _takes(above) is not _Takes.only_its_rest:
        return may_belong_below(above, row)
    return not (_sends_for_help(row) or is_avoid_line(row) or has_its_own_advice(row))


def surely_needs_nothing_from(above: str, row: str) -> bool:
    """Whether a row can stand alone without a question to the clinician."""
    takes = _takes(above)
    if _sends_for_help(row) and takes is not _Takes.everything:
        return True
    if has_words_of_its_own(above) and is_avoid_line(row):
        return not points_back(row)
    if takes not in (_Takes.only_its_rest, _Takes.its_own_activities):
        return False
    if has_its_own_advice(row) or is_surely_apart_from(above, row):
        return True
    if takes is _Takes.only_its_rest and _has_its_own_label(row):
        return True
    limits_them = names_a_limit(above) or takes is _Takes.its_own_activities
    could_be_a_heading = limits_them and not ends_sentence(above)
    return not (could_be_a_heading or is_a_bare_activity(row))


@lru_cache(maxsize=4096)
def _is_the_rest(row: str) -> bool:
    """ "2 pills a day", "With food" and "It can make you sleepy.", which say nothing alone."""
    if _has_its_own_label(row):
        return False
    if only_gives_a_dose(row):
        return True
    says_when_or_how = starts_with_a_limit(row) and needs_its_heading(row)
    return points_back(row) or (says_when_or_how and not names_an_activity(row))


def is_a_bare_activity(row: str) -> bool:
    """ "Golf" and "Light housework", which don't say whether they are OK, unlike "Walk daily."."""
    if could_be_an_item(row):
        return not asks_for_something(row)
    return names_what_can_be_allowed(row) and not starts_with_a_command(row)


@lru_cache(maxsize=4096)
def has_its_own_advice(row: str) -> bool:
    """ "Diet: soft foods for 2 days" and "Shower: after 2 days", unlike "Activity: Week 1"."""
    parts = _LABEL_AND_ADVICE.fullmatch(row)
    if parts is None or not _names_a_subject(parts["label"]):
        return False
    if is_title(row) or is_an_answer(row) or may_allow_something(row):
        return False
    if row.endswith((":", "?")) or goes_on_below(row):
        return False
    gives_an_amount = any(each.measure is not Measure.time for each in quantities(row))
    is_advice = not is_a_ban(row) and _is_advice(parts["advice"], parts["label"])
    return gives_an_amount or is_advice


@lru_cache(maxsize=4096)
def has_words_of_its_own(above: str) -> bool:
    """ "Sex: wait 6 weeks", even if no rule can read it, unlike "Activity: Week 1" and "Do not:"."""
    if has_its_own_advice(above):
        return True
    parts = _LABEL_AND_ADVICE.fullmatch(above)
    if parts is None or above.endswith((":", "?")) or goes_on_below(above):
        return False
    only_heads_a_list = only_gives_a_time(parts["advice"]) or names_what_is_below(parts["advice"])
    return _names_a_subject(parts["label"]) and not only_heads_a_list


def _has_its_own_label(row: str) -> bool:
    parts = _LABEL_AND_ADVICE.fullmatch(row)
    return parts is not None and _names_a_subject(parts["label"])


def _names_a_subject(label: str) -> bool:
    return only_names_a_subject(label) or names_a_topic(label)


def _is_advice(words: str, label: str) -> bool:
    if only_gives_a_time(words):
        says_when = _ONE_ACTIVITY.search(label) and _FROM_OR_UNTIL.match(words)
        return bool(says_when or _A_VISIT.search(label))
    return is_surely_good(words) or not (is_unclear(words) or names_what_is_below(words))


@lru_cache(maxsize=4096)
def _sends_for_help(row: str) -> bool:
    """ "Call us if you have a fever.", unlike "Call us to make an appointment."."""
    return gives_a_reason_to_get_help(row)


@lru_cache(maxsize=4096)
def _takes(above: str) -> _Takes:
    if has_its_own_advice(above):
        return _Takes.only_its_rest
    if allows_one_thing(above):
        return _Takes.its_own_activities
    if may_allow_something(above):
        return _Takes.what_is_ok
    if only_names_a_subject(above):
        return _Takes.all_about_it
    return _Takes.all_but_help if _limits_what_is_below(above) else _Takes.everything


def _limits_what_is_below(above: str) -> bool:
    """ "Week 1:" and "You may:", unlike "If you have a drain:" and "Fever for 2 days:"."""
    is_about_trouble = asks_for_help(above) or names_a_case(above) or names_a_sign(above)
    if is_about_trouble or is_a_ban(above):
        return False
    has_a_label = _LABEL_AND_ADVICE.fullmatch(above) is not None
    return has_a_label or allows_a_list(above) or names_a_time(above) or says_only_when(above)
