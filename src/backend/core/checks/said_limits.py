"""What a text forbids or gives a time, and whether a guide's lines say the same.

"No alcohol for 48 hours" doesn't say "no alcohol while you take pain medicine". So a line has to
be about the same thing, and it has to have the same time and condition.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cached_property, lru_cache
from typing import Collection

from core.blanks import blanks
from core.checks.guide import Line
from core.checks.subjects import Subject, subjects_in
from core.checks.surgeons_limits import (
    PAIN_PILLS,
    RUNNING,
    SURGEONS_LIMITS,
    SWIMMING,
    WHILE_ON_PAIN_PILLS,
    covers,
    has_a_rule_on,
    said_apart,
)
from core.drafting.same_meaning import share_of_words, words_of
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

# What a guide has one rule for, however the rule is worded.
_HAS_ONE_RULE = SURGEONS_LIMITS.keys() | {
    Subject.alcohol,
    Subject.smoking,
    Subject.flying,
    Subject.sex,
    Subject.crossing_legs,
    Subject.kneeling,
    Subject.stitches,
    Subject.stockings,
    Subject.company,
    Subject.dental_work,
}
# What a line has to name too, if the limit does. "Don't play sports" says nothing about running,
# and "Don't drive for 2 weeks" nothing about driving yourself to the emergency room, or on pain
# pills in week 3.
_ONLY_IF_NAMED = tuple(
    re.compile(words, re.IGNORECASE)
    for words in (RUNNING, SWIMMING, PAIN_PILLS, r"\bemergency room\b")
)
_PAIN_PILLS = re.compile(PAIN_PILLS, re.IGNORECASE)
_ALCOHOL = r"(?:alcohol|beer|wine|liquor)"
_MEDICINE = r"(?:\w+ ){0,3}(?:medicines?|medications?|pills?|drugs?|opioids?|painkillers?)"
# "Do not drink alcohol and drive" allows each of the two on its own.
_ALCOHOL_WITH_SOMETHING = re.compile(
    rf"\b(?:drink(?:ing)?|have) (?:\w+ )?{_ALCOHOL} (?:and|with|before) (?:(?:then|you) )?"
    rf"(?:driv\w+|(?:tak(?:e|ing) )?{_MEDICINE}|(?:us|operat)(?:e|ing) (?:\w+ )?(?:machine\w*|tools))\b"
    rf"|\bdriv(?:e|ing) and (?:then )?drink(?:ing)? {_ALCOHOL}\b"
    rf"|\b(?:mix|combine)\b[^.;]*\b{_ALCOHOL}\b(?:[^.;]*{_MEDICINE}\b)?"
    rf"|\btak(?:e|ing) {_MEDICINE} with {_ALCOHOL}\b",
    re.IGNORECASE,
)
# "Do not sit for long periods" is about how long, and "Do not sit in a bathtub" isn't.
_FOR_LONG = re.compile(r"\b(?:(?<!as )long|at a time|at once)\b", re.IGNORECASE)


@dataclass(frozen=True)
class SaidLimit:
    """One thing that a text forbids or gives a time."""

    text: str

    @property
    def forbids(self) -> bool:
        return bool(_FORBIDS.search(self.text) or donts(self.text))

    @cached_property
    def named(self) -> frozenset[Subject]:
        return subjects_in(self.text) & _HAS_ONE_RULE

    @cached_property
    def subjects(self) -> frozenset[Subject]:
        """What it is about. "Do not drive to the emergency room" only names driving."""
        return frozenset(each for each in self.named if has_a_rule_on(each, self.text))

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
    def is_only_on_both_at_once(self) -> bool:
        rest = _ALCOHOL_WITH_SOMETHING.sub("", self.text)
        names_it_apart = Subject.alcohol in subjects_in(rest)
        return rest != self.text and not (names_it_apart or self.times)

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
        if gives_a_time or limit.forbids and words_of(instruction):  # not "It's not safe"
            found.append(limit)
        before = limit.text
    return tuple(found)


def is_said_in(limit: SaidLimit, lines: Collection[Line]) -> bool:
    texts = [line.text for line in lines if _is_for_its_readers(limit, line)]
    parts = [_part_about(limit.subjects, words_of(limit.text), text) for text in texts]
    if any(_says_the_same(limit, part) and _has_its_terms(limit, part) for part in parts):
        return True
    return bool(limit.subjects) and all(
        any(_limits(subject, limit, text) for text in texts) for subject in limit.subjects
    )


def _is_for_its_readers(limit: SaidLimit, line: Line) -> bool:
    """A line for patients with stitches says nothing to the others, unless it is about stitches."""
    option = line.statement.option
    return option is None or names_what_it_is_about(limit.text, option)


@lru_cache(maxsize=16384)
def _part_about(subjects: frozenset[Subject], words: frozenset[str], text: str) -> SaidLimit:
    """The sentences of a line on the same thing. Another one's "not" or time isn't about it.

    "This is for 48 hours" goes with the sentence before it, and "For 48 hours:" with every one.
    """
    kept: list[str] = []
    is_on_it = True
    for sentence in said_apart(text):
        if words_of(sentence):
            own = SaidLimit(sentence).subjects
            is_on_it = bool(own & subjects if own and subjects else words_of(sentence) & words)
        if is_on_it:
            kept.append(sentence)
    return SaidLimit(" ".join(kept))


def _says_the_same(limit: SaidLimit, part: SaidLimit) -> bool:
    if not limit.named <= part.named or _leaves_unnamed(limit, part):
        return False
    if not all(_covers(subject, limit, part) for subject in limit.subjects):
        return False
    if _FOR_LONG.search(limit.text) and not _FOR_LONG.search(part.text):
        return False
    return share_of_words(_IN_BRACKETS.sub("", limit.text), part.text) >= _ENOUGH


def _covers(subject: Subject, limit: SaidLimit, part: SaidLimit) -> bool:
    is_a_surgeons = subject in SURGEONS_LIMITS
    return covers(subject, part.text, limit.text) if is_a_surgeons else subject in part.subjects


def _limits(subject: Subject, limit: SaidLimit, text: str) -> bool:
    """Whether a line has the guide's rule on a subject, for what the limit is about."""
    part = _part_about(frozenset({subject}), frozenset(), text)
    if not _covers(subject, limit, part) or _leaves_unnamed(limit, part):
        return False
    is_a_rule = bool(blanks(part.text) or limits_in(part.text))
    if not is_a_rule:
        return False
    if subject in SURGEONS_LIMITS:  # the surgeon sets the time, so no page's has to be in the line
        return not (limit.is_for_good and _ends(part))
    return _has_its_terms(limit, part)


def _leaves_unnamed(limit: SaidLimit, part: SaidLimit) -> bool:
    return any(name.search(limit.text) and not name.search(part.text) for name in _ONLY_IF_NAMED)


def _ends(part: SaidLimit) -> bool:
    return part.has_an_end or bool(blanks(part.text))


def _has_its_terms(limit: SaidLimit, said: SaidLimit) -> bool:
    """Whether a line holds for as long as the limit, and in the same case."""
    if _is_the_opposite(limit, said) or _allows_each_alone(limit, said):
        return False
    if limit.is_for_good:
        return not _ends(said)
    if limit.forbids and said.forbids and not (_ends(said) or said.is_only_on_both_at_once):
        return True  # "Don't smoke" is stricter than "Don't smoke for 4 weeks"
    if not limit.forbids and not sets_a_limit(said.text):
        return False
    is_long_enough = all(any(own.high >= time.low for own in said.times) for time in limit.times)
    # "Don't drink alcohol while you take pain medicine", but not "Walk without a cane after 6
    # weeks if you feel ready".
    return is_long_enough and (_has_the_condition(limit, said) or not limit.forbids)


def _has_the_condition(limit: SaidLimit, said: SaidLimit) -> bool:
    """ "With your pain pills" is the same as "while you still take any pain medication"."""
    are_on_pain_pills = _PAIN_PILLS.search(limit.condition) is not None and any(
        _is_on_pain_pills(rule, limit.named) for rule in said_apart(said.text)
    )
    return are_on_pain_pills or share_of_words(limit.condition, said.text) >= _ENOUGH


def _is_on_pain_pills(rule: str, subjects: frozenset[Subject]) -> bool:
    """Unlike "No alcohol until your visit, and take your pain pills": each holds on its own."""
    own = SaidLimit(rule)
    is_on_both = WHILE_ON_PAIN_PILLS.search(rule) or own.is_only_on_both_at_once
    is_about_them = own.named & subjects and _PAIN_PILLS.search(rule)
    return bool(own.forbids and is_on_both and is_about_them and not own.times)


def _is_the_opposite(limit: SaidLimit, said: SaidLimit) -> bool:
    """ "Drink alcohol for 48 hours". "You may drink alcohol after 48 hours" is the same rule."""
    if limit.forbids == said.forbids:
        return False
    allows = said if limit.forbids else limit
    return not _starts_later(allows.text)


def _allows_each_alone(limit: SaidLimit, said: SaidLimit) -> bool:
    """ "Do not drink alcohol". "Do not drink alcohol and drive" is only about both at once."""
    is_on_both = limit.is_only_on_both_at_once or limit.condition
    return said.is_only_on_both_at_once and not is_on_both


def _starts_later(text: str) -> bool:
    return bool(_WAIT.search(text)) or bool(days_in(text, Topic.other).first)
