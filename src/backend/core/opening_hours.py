"""Lines that only say when a place is open: "The clinic is open until 8".

They name a clinic or an emergency room, and "open" can be a cut's, but they send nobody there.
"""

from __future__ import annotations

import re

from core.one_rule import SYMPTOM
from core.wording import sentences, straight_quotes

_PLACE = (
    r"(?:office|clinic|practice|hospital|pharmacy|lab|front desk|(?:nurse|phone) lines?"
    r"|urgent care|emergency (?:room|department)|ER)"
)
# "The clinic is open until 8", unlike "the cut we made at the clinic is open".
_WHO = (
    r"(?<!\bat )(?<!\bby )(?<!\bfrom )(?<!\bin )\b"
    rf"(?:we|urgent care|(?:the|our|your|[\w.]+'s) (?:(?!(?:at|by|from|in|of)\b)[\w'-]+ ){{0,2}}{_PLACE})"
    rf"(?: and (?:(?:the|our) )?{_PLACE})?"
)
_OPENING_HOURS = re.compile(rf"{_WHO} (?:is|are|stays?) (?:\w+ )?open\b", re.IGNORECASE)

# "The ER at Mercy is always open", unlike "The ER at Mercy if you faint is always open". A capital
# letter only shows a name if the words around it are in small ones, and a reason can have some too:
# "The ER at Mercy If You Faint never closes".
_NO_NAME = (
    r"(?!(?:if|when|while|for|in|during|after|because|once|with|as|until|unless|should|or|and|an?"
    rf"|you|faint\w*|{SYMPTOM})\b)"
)
_NAME = rf"{_NO_NAME}(?-i:[A-Z][\w'.-]*|\d[\w-]*)"
_NAMED_PLACE = (
    rf"(?:(?:{_NAME} ){{0,3}}?{_NAME}|you|town"
    r"|(?:the|our) (?:hospital|lobby|(?:first|second|third|ground|main) floor))"
    r"(?= (?-i:is|are|stays?|never|does|doesn't)\b)"
)
# For a line with nothing else in it, more names of places are safe to know.
_WHERE = (
    rf"(?:{_WHO}|(?:the|our|your|[\w.]+'s) (?:[\w'-]+ )?call (?:center|line)|emergency rooms|ERs)"
    rf"(?: (?:center|clinic))?(?: (?-i:at|on|in|near) {_NAMED_PLACE})?"
)
_IS_OPEN = r"(?:(?:is|are|stays?) (?:\w+ )?(?:open|closed)|(?:never|does not|doesn't) closes?)\b"
_WHEN = (
    r"(?:on|at|from|to|until|till|through|between|and|or|but|not|every|all|each|the|a|in|now|too"
    r"|also|again|only|always|late|early|around|clock|round|year|days?|nights?|weeks?|weekdays?"
    r"|weekends?|weeknights?|hours?|mornings?|afternoons?|evenings?|noon|midnight|holidays?"
    r"|(?:mon|tues|wednes|thurs|fri|satur|sun)days?|[ap]\.?m\b\.?|24/7|\d{1,2}(?::\d\d)?)"
)
_ONLY_OPENING_HOURS = re.compile(
    rf"\W*{_WHERE} {_IS_OPEN}(?:,? {_WHEN}|(?<=\d)[ap]\.?m\b\.?| ?[-–] ?\d{{1,2}})*\W*",
    re.IGNORECASE,
)


def without_opening_hours(text: str) -> str:
    return _OPENING_HOURS.sub("_", straight_quotes(text))


def says_only_opening_hours(text: str) -> bool:
    """Not if anything else stands beside them: "Chest pain? The ER is always open"."""
    parts = sentences(straight_quotes(text))
    return bool(parts) and all(map(_ONLY_OPENING_HOURS.fullmatch, parts))
