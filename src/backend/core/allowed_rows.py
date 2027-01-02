"""Tell what belongs below a row that allows something, such as "Activity: OK after 2 weeks".

Only an activity does. "Call us if you have a fever." counts from the first day on, and in one line
with the row above it, it would wait for two weeks. So any other row stands alone, and the clinician
is asked about it unless it surely has nothing to do with what is allowed.
"""

from __future__ import annotations

import re
from functools import lru_cache

from core.answers import has_an_answer, only_says_ok, says_ok, says_ok_to_its_own
from core.avoid_rule import is_avoid_line
from core.cut_donts import stops_in_a_dont
from core.headings import TIME_WORDS
from core.known_steps import asks_for_something
from core.limiting_headings import asks_for_help
from core.list_headings import (
    is_surely_good,
    may_head_donts,
    names_an_activity,
    points_below,
)
from core.often_banned import is_often_banned
from core.permissions import allows_an_activity, says_what_to_expect

# "(?>" keeps the words about time once they are read. Trying each way to divide them takes seconds.
_TIME_IN_FRONT = re.compile(
    rf"^\W*(?>(?:(?:in|starting|beginning)\s+|{TIME_WORDS})+)(?=you\b|it\b)", re.IGNORECASE
)
_ENDS_IN_THE_MIDDLE = re.compile(  # "You may shower if", "with" and "except for"
    r"\b(?:if|when|whenever|once|while|until|unless|after|before|as|that|provided|with|without"
    r"|wearing|using|by|from|to|for|of|and|or|but|only|except|than|include|includes|including"
    r"|you|your|the|an?|may|can|must|should|cannot|not|no|never|avoid|skip|about)\W*$",
    re.IGNORECASE,
)
_HAS_LIMITS = re.compile(  # "You may return to work with restrictions", not "without restrictions"
    r"(?<!\bno )(?<!\bwithout )(?<!\bany )"
    r"\b(?:restriction|limit|limitation|exception|precaution|condition|rule)s?\b",
    re.IGNORECASE,
)
_PART_BREAK = re.compile(r"[.,;(]\s*(?=\w)|\s[-–—]\s|\bbut\b", re.IGNORECASE)
_STOPS = re.compile(r"\W*(?:stop|discontinue|not)\b", re.IGNORECASE)
_WALK = re.compile(
    r"\W*(?:(?:take|an?|short|long|daily|regular|gentle|light|slow|brief)\s+)*walk(?:s|ing)?\b",
    re.IGNORECASE,
)
_HAS_MORE_SENTENCES = re.compile(r"[.!?]\s+\w")
_ENDS_A_SENTENCE = re.compile(r"[.!?]\W*$")
_IS_ABOUT_FOOD = re.compile(
    r"\b(?:diet|foods?|meals?|eat(?:ing)?|drink(?:s|ing)?|liquids?|fluids?)\b", re.IGNORECASE
)


def may_allow_something(row: str) -> bool:
    return says_ok(row) or allows_one_thing(row)


@lru_cache(maxsize=4096)
def allows_one_thing(row: str) -> bool:
    """ "Activity: OK after 2 weeks" and "You may shower after 2 days:", unlike "You may:"."""
    return _allows_it(row) and not goes_on_below(row)


def allows_it_with_limits(row: str) -> bool:
    """ "Work: OK with restrictions", which can be a line even if none of its rows are left."""
    return _HAS_LIMITS.search(row) is not None and _allows_it(row)


def _allows_it(row: str) -> bool:
    says_it = says_ok(row) and not only_says_ok(row)
    return says_it or allows_an_activity(_TIME_IN_FRONT.sub("", row))


def goes_on_below(row: str) -> bool:
    """ "You may shower if:" and "You may shower, but do not:", which need the rows below them."""
    if _ENDS_IN_THE_MIDDLE.search(row) or _HAS_LIMITS.search(row):
        return True
    if stops_in_a_dont(row) or points_below(row):
        return True
    *before, last_part = _PART_BREAK.split(row)
    return bool(before) and row.endswith(":") and may_head_donts(last_part)


def belongs_below(allowed: str, row: str) -> bool:
    """Whether "Lifting" or "Lifting: Yes" is part of what the row above it allows."""
    if _is_a_yes(row):
        return not says_ok_to_its_own(allowed)
    return names_what_can_be_allowed(row)


@lru_cache(maxsize=4096)
def _is_a_yes(row: str) -> bool:
    return has_an_answer(row) and not is_avoid_line(row)


@lru_cache(maxsize=4096)
def names_what_can_be_allowed(row: str) -> bool:
    """ "Lifting" and "Return to work", unlike "No lifting" and "Take Tylenol"."""
    if is_avoid_line(row) or allows_one_thing(row) or _HAS_MORE_SENTENCES.search(row):
        return False
    names_it = is_often_banned(row) or (names_an_activity(row) and not asks_for_something(row))
    return names_it or (_ENDS_A_SENTENCE.search(row) is None and _could_be_allowed(row))


def _could_be_allowed(row: str) -> bool:
    """ "Short walks" and "Return to work", unlike "Stop if it hurts" and "Not before week 6"."""
    is_an_activity = _WALK.match(row) is not None or allows_an_activity(f"you may {row}")
    return is_an_activity and _STOPS.match(row) is None


def is_surely_apart_from(allowed: str, row: str) -> bool:
    """ "Take your pills with food.", unlike "Walk every day." and "Soft foods" below "Diet: OK"."""
    if is_avoid_line(row) or asks_for_help(row) or _tells_what_to_expect(row):
        return True
    are_both_about_food = all(map(_IS_ABOUT_FOOD.search, (allowed, row)))
    return is_surely_good(row) and not (_could_be_allowed(row) or are_both_about_food)


def _tells_what_to_expect(row: str) -> bool:
    """ "You may have some swelling.", unlike "Chest pain", which may have lost its "Call us if"."""
    return says_what_to_expect(row) and _ENDS_A_SENTENCE.search(row) is not None
