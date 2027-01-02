"""Whether a "do not" only holds somewhere, in some case or with something: "Do not smoke in bed".

It says nothing about the rest, so it can't stand in for "Do not smoke".
"""

from __future__ import annotations

import re
from functools import lru_cache
from itertools import takewhile

from core.blanks import blanks
from core.checks.subjects import Subject, places_of, words_on
from core.drafting.same_meaning import words_of
from core.quantities import quantities
from core.wording import donts, sentences

# A phrase that says where, when, with what or what for.
_OPENS = (
    r"(?:with(?:out)?|in(?:side|to)?|on(?:to)?|at|near|around|by|under|over|before|after|during|while"
    r"|when(?:ever)?|if|for|from|alone)"
)
_PHRASE = re.compile(rf"\b{_OPENS}\b(?:(?!\b{_OPENS}\b)[^,.;])*", re.IGNORECASE)
_ON_THE_CUT = re.compile(
    r"\bon (?:your|the|any|an) (?:\w+ )?(?:cuts?|wounds?|incisions?)\b", re.IGNORECASE
)
# "Do not clean your cuts with alcohol" and "Stay away from people who smoke"
_INSIDE_A_PHRASE = re.compile(
    r"(?<!drinks )(?<!anything )\bwith (?:(?:any|rubbing) )?$"
    r"|\b(?:after|before|when(?:ever)?|while|if|who|near|around)\b"
    r"(?:(?!\b(?:not|no|never|avoid|stop)\b|n't\b)[^,.;:])*$",
    re.IGNORECASE,
)
# What comes next is another rule, or how long or why this one holds. It still holds everywhere.
_ANOTHER_MATTER = re.compile(
    r",|\b(?:and|even|until|unless|because|since|so|as (?:it|this|they|you))\b", re.IGNORECASE
)
# "Do not kneel on your new knee" and "Do not lift with the arm that had surgery"
_IN_EVERY_CASE = re.compile(
    r"\b(?:at (?:all|least)|procedure|ana?esthesia|recover\w*|(?:on|at) (?:your|the) (?:\w+ )?knees?"
    r"|with (?:your|the|either) (?:\w+ )?(?:arm|hand)s?)\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=16384)
def is_narrower(text: str, subjects: frozenset[Subject], limit: str = "") -> bool:
    """Whether each "do not" of a text has a phrase that the limit hasn't."""
    rules = [each for each in sentences(text) if donts(each)]
    return bool(rules) and all(
        _is_inside_a_phrase(rule, subjects) > _is_inside_a_phrase(limit, subjects)
        or _adds_a_phrase(rule, subjects, limit)
        for rule in rules
    )


def _is_inside_a_phrase(rule: str, subjects: frozenset[Subject]) -> bool:
    """Whether a rule only names a subject to say when or with what another thing holds."""
    places = [place for subject in subjects for place in places_of(subject, rule)]
    return bool(places) and all(_INSIDE_A_PHRASE.search(rule[:place]) for place in places)


def _adds_a_phrase(rule: str, subjects: frozenset[Subject], limit: str) -> bool:
    ends = [rule.rfind(words) + len(words) for each in subjects for words in words_on(each, rule)]
    rest = _ANOTHER_MATTER.split(rule[max(ends, default=0) :])[0]
    if _ON_THE_CUT.search(rest) and not _ON_THE_CUT.search(limit):
        return True
    # What follows a time belongs to it: "for 2 days after you go home".
    phrases = takewhile(lambda phrase: not _has_a_time(phrase), _PHRASE.findall(rest))
    return any(_narrows(phrase, limit) for phrase in phrases)


def _has_a_time(phrase: str) -> bool:
    """A time, or the blank for one."""
    return any(amount.is_time_limit for amount in quantities(phrase)) or bool(blanks(phrase))


def _narrows(phrase: str, limit: str) -> bool:
    words = words_of(phrase)
    return bool(words) and not (words & words_of(limit) or _IN_EVERY_CASE.search(phrase))
