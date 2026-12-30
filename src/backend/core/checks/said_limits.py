"""What a text forbids or gives a time, and whether a guide's lines say the same.

"No alcohol for 48 hours" doesn't say "no alcohol while you take pain medicine". So a line has to
be about the same thing, and it has to have the same time and condition.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Collection

from core.checks.guide import Line
from core.checks.subjects import Subject, subjects_in
from core.drafting.same_meaning import share_of_words
from core.guide_days import days_in
from core.own_conditions import names_what_it_is_about
from core.quantities import Quantity, quantities, sets_a_limit
from core.wording import donts, instructions, straight_quotes
from db.models import Topic

# More than core/wording.py calls a "don't": "you need no", "only a little" and "quit smoking" too.
_FORBIDS = re.compile(r"\b(?:not|never|no|avoid|cannot|only|stop|quit)\b|n't\b", re.IGNORECASE)
_WAITS = re.compile(r"\b(?:until|unless|without)\b", re.IGNORECASE)
_WAIT = re.compile(r"\bwait\b", re.IGNORECASE)
_CONDITION = re.compile(r"\b(?:while|until|unless|if|when|as long as)\b(.*)", re.IGNORECASE)
_FOR_GOOD = re.compile(r"\b(?:permanently|for good)\b", re.IGNORECASE)
# "Do not sleep with a pillow under your knee (you do not need to sleep in a special position)"
_IN_BRACKETS = re.compile(r"\([^)]*\)")
# How many of its words a line has to have, to be about the same thing.
_ENOUGH = 0.6

# Every draft has a line with a blank for each of these, and only the surgeon can fill it in
# (core/drafting/fixed_lines.py). So no time from a page has to be in the line.
_SET_BY_THE_SURGEON = frozenset(
    {
        Subject.lifting,
        Subject.driving,
        Subject.getting_wet,
        Subject.bathing,
        Subject.work,
        Subject.strenuous,
        Subject.visit,
    }
)
# What a guide has one rule for, however the rule is worded.
_HAS_ONE_RULE = _SET_BY_THE_SURGEON | {
    Subject.alcohol,
    Subject.smoking,
    Subject.flying,
    Subject.sex,
    Subject.crossing_legs,
    Subject.kneeling,
    Subject.stitches,
    Subject.stockings,
    Subject.company,
}
# "Don't play sports" says nothing about running, and "Don't drive for 2 weeks" nothing about
# driving yourself to the emergency room, or on pain pills in week 3.
_ONLY_IF_NAMED = (
    re.compile(r"\b(?:run|jog)(?:n?ing|ging)?\b", re.IGNORECASE),
    re.compile(r"\bemergency room\b", re.IGNORECASE),
    re.compile(
        r"\b(?:opioids?|narcotics?|pain (?:medicines?|medications?|pills?|killers?)|painkillers?)\b",
        re.IGNORECASE,
    ),
)


@dataclass(frozen=True)
class SaidLimit:
    """One thing that a text forbids or gives a time."""

    text: str

    @property
    def forbids(self) -> bool:
        return bool(_FORBIDS.search(self.text) or donts(self.text))

    @property
    def subjects(self) -> frozenset[Subject]:
        return subjects_in(self.text) & _HAS_ONE_RULE

    @property
    def times(self) -> tuple[Quantity, ...]:
        return tuple(quantity for quantity in quantities(self.text) if quantity.is_time_limit)

    @property
    def condition(self) -> str:
        """ "you still take any pain medication", after "while"."""
        found = _CONDITION.search(self.text)
        return found[1] if found else ""

    @property
    def is_for_good(self) -> bool:
        return _FOR_GOOD.search(self.text) is not None

    @property
    def has_an_end(self) -> bool:
        return bool(self.times or self.condition) and not self.is_for_good


@lru_cache(maxsize=4096)
def limits_in(text: str, said_before: str = "") -> tuple[SaidLimit, ...]:
    found: list[SaidLimit] = []
    before = straight_quotes(said_before)
    for instruction in instructions(straight_quotes(text)):
        limit = SaidLimit(instruction)
        gives_a_time = bool(sets_a_limit(instruction) or _WAITS.search(instruction))
        if before and gives_a_time and not (limit.forbids or limit.subjects):
            # "Most people need to wait 4 to 6 months" says what for in the sentence before it.
            limit = SaidLimit(f"{before} {instruction}")
            found = [each for each in found if each.text != before]
        if limit.forbids or gives_a_time:
            found.append(limit)
        before = limit.text
    return tuple(found)


def is_said_in(limit: SaidLimit, lines: Collection[Line]) -> bool:
    lines = [line for line in lines if _is_for_its_readers(limit, line)]
    if any(_shares_words(limit, line) and _has_its_terms(limit, line) for line in lines):
        return True
    return bool(limit.subjects) and all(
        any(_limits(subject, limit, line) for line in lines) for subject in limit.subjects
    )


def _is_for_its_readers(limit: SaidLimit, line: Line) -> bool:
    """A line for patients with stitches says nothing to the others, unless it is about stitches."""
    option = line.statement.option
    return option is None or names_what_it_is_about(limit.text, option)


def _shares_words(limit: SaidLimit, line: Line) -> bool:
    text = _IN_BRACKETS.sub("", limit.text)
    return limit.subjects <= line.subjects and share_of_words(text, line.text) >= _ENOUGH


def _limits(subject: Subject, limit: SaidLimit, line: Line) -> bool:
    """Whether a line has the guide's rule on a subject, for what the limit is about."""
    if subject not in line.subjects or _leaves_unnamed(limit, line):
        return False
    is_a_rule = line.has_blank or bool(limits_in(line.text))
    if not is_a_rule:
        return False
    if subject in _SET_BY_THE_SURGEON:
        return not (limit.is_for_good and _ends(line))
    return _has_its_terms(limit, line)


def _leaves_unnamed(limit: SaidLimit, line: Line) -> bool:
    return any(name.search(limit.text) and not name.search(line.text) for name in _ONLY_IF_NAMED)


def _ends(line: Line) -> bool:
    return line.has_blank or SaidLimit(line.text).has_an_end


def _has_its_terms(limit: SaidLimit, line: Line) -> bool:
    """Whether a line holds for as long as the limit, and in the same case."""
    said = SaidLimit(line.text)
    if _is_the_opposite(limit, said):
        return False
    if limit.is_for_good:
        return not _ends(line)
    if limit.forbids and said.forbids and not _ends(line):
        return True  # "Don't smoke" is stricter than "Don't smoke for 4 weeks"
    if not limit.forbids and not sets_a_limit(line.text):
        return False
    is_long_enough = all(any(own.high >= time.low for own in said.times) for time in limit.times)
    # "Don't drink alcohol while you take pain medicine", but not "Walk without a cane after 6
    # weeks if you feel ready".
    has_the_condition = share_of_words(limit.condition, line.text) >= _ENOUGH
    return is_long_enough and (has_the_condition or not limit.forbids)


def _is_the_opposite(limit: SaidLimit, said: SaidLimit) -> bool:
    """ "Drink alcohol for 48 hours". "You may drink alcohol after 48 hours" is the same rule."""
    if limit.forbids == said.forbids:
        return False
    allows = said if limit.forbids else limit
    return not _starts_later(allows.text)


def _starts_later(text: str) -> bool:
    return bool(_WAIT.search(text)) or bool(days_in(text, Topic.other).first)
