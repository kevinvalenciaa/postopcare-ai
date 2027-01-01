"""The limits that only the surgeon can set, and whether a text sets one of them.

Every draft has a line with a blank for each (core/drafting/fixed_lines.py). Naming the subject isn't
enough to stand in for it: "Do not drive to the emergency room" and "When you shower, use mild soap"
don't say when the patient may drive or shower.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Sequence

from core.blanks import blanks
from core.checks.subjects import Subject, mentions, places_of
from core.quantities import quantities
from core.wording import instructions, sentences, straight_quotes

# What a line on each of them says.
SURGEONS_LIMITS = {
    Subject.lifting: "how much patients may lift",
    Subject.driving: "when patients may drive",
    Subject.getting_wet: "when patients may shower",
    Subject.bathing: "when patients may take a bath or swim",
    Subject.work: "when patients may go back to work",
    Subject.strenuous: "when patients may play sports or do hard exercise",
    Subject.visit: "when to come back for a visit",
}


def _any(*patterns: str) -> re.Pattern[str]:
    return re.compile("|".join(patterns), re.IGNORECASE)


_HOSPITAL = r"(?:emergency (?:room|department)|er|hospital)"
_VISIT = r"(?:visit|appointment|check-?up)s?"
# The subject's own words, in advice about something else.
_SOMETHING_ELSE = {
    Subject.driving: _any(
        r"\bdriv(?:e|ing) (?:yourself )?(?:home|to (?:the|an|your)(?: nearest| closest)?"
        rf" {_HOSPITAL})\b(?: from (?:the )?{_HOSPITAL}\b)?"
    ),
    Subject.lifting: _any(r"\blift(?:ing)? yourself\b"),
    Subject.visit: _any(
        rf"\b(?:dental|dentist(?:'s)?) {_VISIT}\b",
        rf"\bdentist\b(?:(?!\bfollow)[^.;]){{0,40}}\b{_VISIT}\b",
    ),
}
PAIN_PILLS = (
    r"\b(?:opioids?|narcotics?|pain (?:medicines?|medications?|pills?|killers?)|painkillers?)\b"
)
_IMPACT_SPORTS = r"impact (?:sports?|exercises?|activit\w+)\b"
_HIGH_IMPACT = _any(rf"\bhigh-{_IMPACT_SPORTS}")
_LOW_IMPACT = _any(rf"\blow-{_IMPACT_SPORTS}")
# "Find out when you can do them", unlike "Do them when you can".
_ASKS_WHEN = _any(r"\bwhen you (?:can|may) (?!manage|without)\w+")
_HOLDS_BACK = _any(r"\b(?:not|never|no|avoid|wait|only|stick to|keep to)\b", r"n't\b")
RUNNING = r"\b(?:run|jog)(?:n?ing|ging)?\b"
SWIMMING = r"\bsw(?:im|ims|imming|am)\b|\bpools?\b|\blakes?\b|\boceans?\b"
_SAYS_WHEN = (
    r"until|when|once|after|before|if|unless|from|start\w*|any ?time|now|soon|later|right away"
    r"|tonight|tomorrow|\w*days?|hours?|weeks?|months?|mornings?|evenings?|nights?|daily|every|each"
)
_SAYS_IT_IS_FINE = (
    r"you (?:can|may)|ok(?:ay)?|fine|safe|allowed|all right|good|able to|feel free|go ahead"
    r"|as usual"
)
# One part of the subject. A rule on it leaves the rest open.
_ONE_CASE = {
    Subject.driving: (
        _any(
            r"(?:\bfor (?:(?!or\b)\w+ ){1,4})?\b(?:while|if|when|as long as|after|on|with|under)\b"
            r"(?:(?!\b(?:or|if|while|when|off|not?|stop\w*|finish\w*)\b)[^,.;])*?"
            rf"{PAIN_PILLS}"
        ),
    ),
    Subject.strenuous: (
        _any(RUNNING),
        _any(
            r"\b(?:contact|high-impact) (?:sports?|exercises?|activit\w+)\b",
            r"\b(?:sports?|activit\w+)(?: or \w+)? where you\b",
        ),
    ),
    Subject.bathing: (_any(SWIMMING), _any(r"\bhot tubs?\b")),
    # "Keep the wound dry for 48 hours" says when a shower is fine, and "Keep it dry" doesn't.
    # Nor does "Shower with warm water, not hot".
    Subject.getting_wet: (
        _any(
            r"^(?!.*(?:\d|\buntil\b)).*\b(?:keep|stay)\b.*\bdry\b.*",
            rf"^(?!.*(?:\d|\b(?:{_SAYS_WHEN}|{_SAYS_IT_IS_FINE})\b)).*\b(?:warm|cool|hot) water\b.*",
        ),
    ),
}
# "When you shower, use mild soap" and "after showering", but not "Ask when you can shower".
_ONLY_IN_PASSING = re.compile(
    r"\b(?:when|whenever|while|before|after|if|once|each time|every time) (?:you )?"
    r"(?:(?:have|take|get|are|go|a|an|the|your|in|into|for) ){0,4}$",
    re.IGNORECASE,
)
# "Wait 2 weeks before you drive" and "Ask us before you drive" are rules on driving.
_HAS_TO_COME_FIRST = re.compile(r"\b(?:wait|ask|check|talk|call|tell)\b.*\bbefore\b", re.IGNORECASE)
_HAS_AN_END = re.compile(r"\b(?:until|unless)\b", re.IGNORECASE)
_LABEL = re.compile(r"[^:.]*:")


@lru_cache(maxsize=4096)
def said_apart(text: str) -> tuple[str, ...]:
    """What a text says, one thing at a time, with its label: "Shower: OK after 2 days"."""
    return tuple(each for sentence in sentences(text) for each in _with_its_label(sentence))


def _with_its_label(sentence: str) -> list[str]:
    first, *others = instructions(sentence) or [sentence]
    label = _LABEL.match(sentence)
    return [f"{label[0]} {first}" if label else first, *others]


def is_about(subject: Subject, text: str) -> bool:
    """Whether a text names a subject in advice about that, and not about something else."""
    return mentions(subject, _without_something_else(subject, text))


def has_a_rule_on(subject: Subject, text: str) -> bool:
    """Whether a text says something on a subject itself, or on one case of it."""
    return bool(_rules_on(subject, text))


def is_limited_by(subject: Subject, texts: Sequence[str]) -> bool:
    """Whether texts have a rule on the whole subject, in one of them or in several together."""
    in_one = any(sets_the_limit(subject, text) for text in texts)
    return in_one or (subject is Subject.strenuous and _are_on_every_impact(texts))


def _are_on_every_impact(texts: Sequence[str]) -> bool:
    """High-impact sports can be off limits for good. Low-impact ones are allowed at some time."""
    rules = [rule for text in texts for rule in said_apart(text)]
    return any(_HIGH_IMPACT.search(rule) for rule in rules) and any(
        _LOW_IMPACT.search(rule) and (_ASKS_WHEN.search(rule) or _has_a_start(rule))
        for rule in rules
    )


def _has_a_start(rule: str) -> bool:
    """ "Do low-impact exercise until you feel tired" says how long each time, not from when."""
    return _has_a_number(rule) or bool(_HOLDS_BACK.search(rule) and _HAS_AN_END.search(rule))


def sets_the_limit(subject: Subject, text: str) -> bool:
    """Whether a text has a rule on the whole subject, and not only on one case of it."""
    return any(_is_on_the_whole(subject, rule) for rule in _rules_on(subject, text))


def covers(subject: Subject, text: str, limit: str) -> bool:
    """Whether a text has a rule on all that a limit is on: the whole subject, or the same case."""
    if sets_the_limit(subject, text):
        return True
    if sets_the_limit(subject, limit):
        return False
    wanted = _all_cases_in(subject, limit)
    return bool(wanted & _all_cases_in(subject, text))


def _all_cases_in(subject: Subject, text: str) -> frozenset[re.Pattern[str]]:
    return frozenset(case for rule in _rules_on(subject, text) for case in _cases_in(subject, rule))


def _without_something_else(subject: Subject, text: str) -> str:
    plain = straight_quotes(text)
    return _SOMETHING_ELSE[subject].sub("", plain) if subject in _SOMETHING_ELSE else plain


@lru_cache(maxsize=16384)
def _rules_on(subject: Subject, text: str) -> tuple[str, ...]:
    parts = (_without_something_else(subject, part) for part in said_apart(text))
    return tuple(part for part in parts if _is_its_matter(subject, part))


def _is_its_matter(subject: Subject, instruction: str) -> bool:
    """Whether it names the subject other than to say when something else holds."""
    leads = (instruction[:place] for place in places_of(subject, instruction))
    return any(
        _HAS_TO_COME_FIRST.search(lead) or not _ONLY_IN_PASSING.search(lead) for lead in leads
    )


def _cases_in(subject: Subject, rule: str) -> list[re.Pattern[str]]:
    return [case for case in _ONE_CASE.get(subject, ()) if case.search(rule)]


def _is_on_the_whole(subject: Subject, rule: str) -> bool:
    """ "Don't drive for 2 weeks, or while you take opioids" is, and "Don't swim" isn't."""
    cases = _cases_in(subject, rule)
    if not cases:
        return True
    for case in cases:
        rule = case.sub("", rule)
    # Without its case, "Never drive on opioids" still names driving, but not until when.
    is_left = subject is not Subject.driving or _has_an_end(rule)
    return is_left and mentions(subject, rule)


def _has_an_end(rule: str) -> bool:
    return _has_a_number(rule) or _HAS_AN_END.search(rule) is not None


def _has_a_number(rule: str) -> bool:
    """A time, or the blank for one."""
    return any(amount.is_time_limit for amount in quantities(rule)) or bool(blanks(rule))
