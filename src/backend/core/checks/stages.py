"""Whether two rules for different stages of recovery can both be right.

"Weeks 1 to 5: Do not drive." and "Week 6: You may drive." can. "Week 2: You may drive." and
"Week 6: You may drive." give two answers.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import cached_property
from typing import Iterable, Optional

from core.checks.steps_up import allows_more_than, says_nothing_new
from core.checks.subjects import Subject, mentions
from core.named_stages import (
    Stage,
    join_up,
    share_a_time,
    stage_after,
    stage_from_surgery,
    stage_in_front,
    stage_since_surgery,
)
from core.permissions import allows_an_activity, is_surely_for_later
from core.quantities import Quantity
from core.wording import content_words, donts, straight_quotes

# "No lifting with the arm", then "nothing heavier than a coffee cup".
_BANS_ALL_LIFTING = re.compile(
    r"\b(?:no\s+lifting|(?:not|n't|never)\s+lift|avoid\s+(?:all\s+)?lifting)(?:\s+anything)?"
    r"(?=\W*$|[.,;:]|\s+(?:with|in|or)\b)",
    re.IGNORECASE,
)
_HEAVIER_THAN_A_THING = re.compile(
    r"\b(?:heavier|bigger|larger|more)\s+than\s+(?:an?|the|your)\b", re.IGNORECASE
)
_KEEPS_IT_DRY = re.compile(r"\b(?:keep|stay|leave)\b.*\bdry\b", re.IGNORECASE)
_WEARS_IT = re.compile(r"(?:please\s+)?(?:wear|use|keep)\b", re.IGNORECASE)
_SAYS_NOT = content_words(
    "never avoid refrain should shouldn't must mustn't cannot allowed please start yet"
)
_OR = re.compile(r"\bor\b|,", re.IGNORECASE)
_WORN = (Subject.sling, Subject.stockings, Subject.walking_aid)
_AID = re.compile(
    r"\b(?:sling|brace|splint|boot|stockings?|socks|walker|crutch(?:es)?|cane)\b", re.IGNORECASE
)
_IS_LESS_THAN_ALWAYS = re.compile(
    r"\b(?:you\s+(?:may|can)|off|remov\w+|without|stop|no\s+longer|(?:not|n't)\s+need|only|just"
    r"|at\s+night|when|while|if|during|outside|outdoors|in\s+crowds)\b",
    re.IGNORECASE,
)
_BANS_WEARING_IT = re.compile(r"\b(?:wear(?:ing)?|us(?:e|ing)|no)\b", re.IGNORECASE)


@dataclass(frozen=True)
class StageRule:
    stage: Stage
    weight: Optional[Quantity]

    def begins_stricter_than(self, other: StageRule) -> bool:
        """ "Days 1 to 3: No lifting." and "Nothing heavier than a coffee cup for 6 weeks."."""
        both_begin_at_once = self.stage.first <= 1 and other.stage.first == 0
        return both_begin_at_once and self._bans_more_lifting_than(other)

    def contradicts(self, other: StageRule) -> bool:
        """Whether only one of them can hold in a time that they share, or for the start."""
        earlier, later = sorted((self, other), key=lambda rule: rule.stage.start)
        both_allow = not (self._is_a_limit or other._is_a_limit)
        if both_allow and earlier.stage.start < later.stage.start:
            return not earlier._allows_less_than(later)
        if self.stage.never_meets(other.stage):
            return False
        if self.begins_stricter_than(other) or other.begins_stricter_than(self):
            return False
        if self._gives_way_to(other) or other._gives_way_to(self):
            return False
        if self.weight and other.weight:
            return not self.weight.overlaps(other.weight)
        only_one_has_a_weight = (self.weight is None) != (other.weight is None)
        return only_one_has_a_weight or self._is_a_ban != other._is_a_ban

    def rules_out(self, later: StageRule) -> bool:
        """Whether surely nobody can follow both in a week that they share."""
        if self._gives_way_to(later):
            return False
        if self._limits_lifting_unlike(later):
            stricter, looser = sorted((self, later), key=lambda rule: rule._most_to_lift)
            return not stricter._can_be_a_part_of(looser)
        return self._bans_what_is_allowed_in(later) or later._bans_what_is_allowed_in(self)

    def leads_to(self, later: StageRule) -> bool:
        """Whether a later stage allows more. "You may drive" in both gives two answers."""
        if self._says_the_same_as(later) or self._may_go_on_as(later):
            return self.stage.first >= 1  # "for 2 weeks" and "weeks 3 to 6" give two ends
        if self.weight and later.weight:
            return self.weight.high < later.weight.low
        if not (self._is_a_ban or self.weight):
            return self._is_worn
        if not later._is_a_ban:
            return True
        allows_more = later.weight is not None or self._bans_more_lifting_than(later)
        return self.weight is None and allows_more

    def _can_be_a_part_of(self, looser: StageRule) -> bool:
        """ "No lifting for 2 weeks" and "You may lift up to 10 pounds for 6 weeks"."""
        begin_at_once = max(self.stage.first, 1) == max(looser.stage.first, 1)
        leaves_some_of_it = self.stage.last < looser.stage.last or not looser._is_a_permission
        return begin_at_once and leaves_some_of_it

    def _gives_way_to(self, later: StageRule) -> bool:
        """ "Up to 10 pounds after 2 weeks" is over when "up to 20 after 6 weeks" begins."""
        has_no_end = self.stage.last == math.inf
        both_have_a_weight = self.weight is not None and later.weight is not None
        ends_there = both_have_a_weight and self.stage.last == later.stage.first
        begins_earlier = self.stage.start < later.stage.start
        return begins_earlier and (has_no_end or ends_there) and self.leads_to(later)

    def _says_the_same_as(self, other: StageRule) -> bool:
        """ "Weeks 1 to 2: Do not drive." and "Weeks 3 to 6: Do not drive."."""
        can_go_on = (self._is_a_ban and other._is_a_ban) or (self._is_worn and other._is_worn)
        return can_go_on and self._has_the_same_words_as(other)

    def _may_go_on_as(self, later: StageRule) -> bool:
        """ "Wear the sling for 2 weeks" and "Weeks 3 to 6: The sling stays on" give two ends."""
        if not (self._is_a_limit and self._aids and self._aids & later._aids):
            return False
        loosens_it = _BANS_WEARING_IT if later._is_a_ban else _IS_LESS_THAN_ALWAYS
        return loosens_it.search(straight_quotes(later.stage.rule)) is None

    def _allows_less_than(self, later: StageRule) -> bool:
        """ "You may drive" and "You can get back to driving" may be two starts for one thing."""
        if later.weight:
            is_heavier = self.weight is not None and self.weight.high < later.weight.low
            return is_heavier and self._has_all_words_of(later)
        if self.weight:
            return self._has_all_words_of(later)
        return allows_more_than(self.stage.rule, later.stage.rule)

    def _has_all_words_of(self, later: StageRule) -> bool:
        """Apart from the weight, as in "You may lift up to 20 pounds"."""
        amount = later.weight.words if later.weight else ""
        return says_nothing_new(self.stage.rule, later.stage.rule.replace(amount, ""))

    def _has_the_same_words_as(self, other: StageRule) -> bool:
        has_the_same_words = content_words(self.stage.rule) == content_words(other.stage.rule)
        return has_the_same_words and self._has_the_same_weight_as(other)

    def _has_the_same_weight_as(self, other: StageRule) -> bool:
        if self.weight and other.weight:
            return self.weight.same_amount(other.weight)
        return self.weight is other.weight

    def _limits_lifting_unlike(self, other: StageRule) -> bool:
        if self.weight and other.weight:
            return not self.weight.overlaps(other.weight)
        if self.weight or other.weight:
            without_weight = other if self.weight else self
            return without_weight._bans_all_lifting
        return self._bans_more_lifting_than(other) or other._bans_more_lifting_than(self)

    def _bans_what_is_allowed_in(self, other: StageRule) -> bool:
        """Not if only a part is banned: "Do not drive at night"."""
        if self.weight or other.weight or not (self._is_a_ban and other._is_a_permission):
            return False
        allowed = content_words(other.stage.rule)
        return any(words <= allowed for words in self._things_banned())

    def _things_banned(self) -> list[frozenset[str]]:
        """Two in "Do not shower or bathe", one in "Do not drive or ride at night"."""
        said = donts(self.stage.rule) or [self.stage.rule]  # "Keep the cuts dry" says no "don't"
        parts = [content_words(part) - _SAYS_NOT for each in said for part in _OR.split(each)]
        if all(len(words) == 1 for words in parts):
            return parts
        whole = frozenset().union(*parts)
        return [whole] if whole else []

    def _bans_more_lifting_than(self, other: StageRule) -> bool:
        return self._bans_all_lifting and bool(_HEAVIER_THAN_A_THING.search(other.stage.rule))

    @cached_property
    def _is_a_permission(self) -> bool:
        return not self._is_a_ban and _begins_something(self.stage.rule)

    @cached_property
    def _most_to_lift(self) -> float:
        if self.weight:
            return self.weight.high
        return 0 if self._bans_all_lifting else math.inf  # nobody knows what a coffee cup weighs

    @cached_property
    def _bans_all_lifting(self) -> bool:
        return _BANS_ALL_LIFTING.search(straight_quotes(self.stage.rule)) is not None

    @cached_property
    def _aids(self) -> frozenset[str]:
        return frozenset(aid.lower() for aid in _AID.findall(self.stage.rule))

    @cached_property
    def _is_a_limit(self) -> bool:
        return self._is_a_ban or self._is_worn

    @cached_property
    def _is_a_ban(self) -> bool:
        return bool(donts(self.stage.rule)) or _KEEPS_IT_DRY.search(self.stage.rule) is not None

    @cached_property
    def _is_worn(self) -> bool:
        """ "Wear the sling" can change from one stage to the next."""
        is_about_it = any(mentions(subject, self.stage.rule) for subject in _WORN)
        return is_about_it and _WEARS_IT.match(self.stage.rule) is not None


def read_stage_rule(clause: str, weight: Optional[Quantity]) -> Optional[StageRule]:
    stage = stage_in_front(clause) or stage_from_surgery(clause) or _stage_of_a_permission(clause)
    return stage and StageRule(stage, weight)


def _stage_of_a_permission(clause: str) -> Optional[Stage]:
    """Nothing for "Rest 2 days after surgery", which means "for 2 days"."""
    after = stage_after(clause)
    if after and _begins_something(after.rule):
        return after
    since_surgery = stage_since_surgery(clause)
    return since_surgery if since_surgery and is_surely_for_later(since_surgery.rule) else None


def _begins_something(rule: str) -> bool:
    """ "You may drive" and "Take off the sling"."""
    return allows_an_activity(rule) or is_surely_for_later(rule)


def follow_each_other(one: StageRule, other: StageRule, stages: Iterable[Stage]) -> bool:
    """Whether they can both be right, with no week between them left open."""
    earlier, later = sorted((one, other), key=lambda rule: rule.stage.first)
    return (
        earlier.stage.ends_before(later.stage)
        and join_up(earlier.stage, later.stage, stages)
        and earlier.leads_to(later)
    )


def rule_each_other_out(one: StageRule, other: StageRule, stages: Iterable[Stage]) -> bool:
    """ "Do not drive for 6 weeks." and "Week 6: You may drive."."""
    earlier, later = sorted((one, other), key=lambda rule: rule.stage.first)
    return share_a_time(earlier.stage, later.stage, stages) and earlier.rules_out(later)
