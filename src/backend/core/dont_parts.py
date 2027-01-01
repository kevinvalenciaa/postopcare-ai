"""Tell what a part behind a "don't" is: one more don't, a step of its own, or unclear.

No list has every way to ask for something, so this never guesses. A part is a don't only in one of
the forms below and a step only in one of those in core/known_steps.py. Every other part is unclear,
and so is a known one with a word in it that can turn it around: "baths, short showers only".
"""

from __future__ import annotations

import re
from enum import Enum, auto

from core.dont_words import (
    HOW_OFTEN,
    NEVER_ASKED,
    OR_ELSE,
    QUALITY,
    SAYS_WHEN_OR_WHY,
    THINGS,
)
from core.headings import ACTIVITY_VERBS
from core.introductions import STEP
from core.known_steps import is_a_known_step, may_give_something
from core.names_to_avoid import is_often_done, is_often_taken, names_a_medicine, names_a_thing
from core.next_rows import ENDS_OR_GOES_ON
from core.often_banned import is_often_banned
from core.quantities import NUMBER
from core.reasons import only_says_why
from core.review.plain_items import only_names_something
from core.turning_words import may_turn_around


class Part(Enum):
    dont = auto()
    step = auto()
    unclear = auto()


_LENGTH_OR_AMOUNT = (
    r"(?:(?:for|about|around|usually|up\s+to|at\s+(?:least|most)|the\s+first)\s+)*"
    rf"{NUMBER}(?:\s*(?:%|percent|degrees|pounds?|lbs?|kg|g|mg|ml|oz|miles?|feet|inches|stairs|steps"
    rf"|times|minutes?|mins?|hours?|hrs?|days?|nights?|weeks?|wks?|months?|years?))?{ENDS_OR_GOES_ON}"
)
# "For the rest of your life". It has to end there: "for the first week sleep on your back".
_TIME_IN_WORDS = (
    r"for\s+(?:life|(?:(?:the|your|an?|at\s+least|another|several|few|couple\s+of|first|next|whole|entire"
    r"|rest\s+of)\s+)+(?:day|night|week|month|year|life)s?)"
    r"(?:\s+after\s+(?:your\s+)?(?:surgery|operation))?"
    r"(?=\W*$)"
)
_ONE_WORD_MORE = r"(?:permanently|completely|entirely|mg|a\s+right\s+angle)(?=\W*$)"
_IS_A_THING = re.compile(THINGS, re.IGNORECASE)
# "Anything with sharp edges", unlike "a warm blanket" and "some light walking"
_ANY_OF_THEM = r"(?:any(?:body|one|thing|where)?|these|those|similar|another|other|more\s+than)\b"
_GOES_ON = re.compile(
    rf"(?:{_ANY_OF_THEM}|{NEVER_ASKED}|{_TIME_IN_WORDS}"
    rf"|{SAYS_WHEN_OR_WHY}|{_ONE_WORD_MORE}|{OR_ELSE})",
    re.IGNORECASE,
)
_AN_OR = re.compile(r"^or\s+(?!(?:you|we|it|they|your|the)\b)", re.IGNORECASE)
_IS_AN_AMOUNT = re.compile(_LENGTH_OR_AMOUNT, re.IGNORECASE)
# "Until you can turn your head and are off pain medicine"
_WAITS = re.compile(r"\b(?:until|unless|if|when|while|before)\b", re.IGNORECASE)
_ALSO_WAITS_FOR = re.compile(
    r"(?:is|are|has|have\s+(?:healed|closed|stopped|been|seen|had)|you(?:'re|'ve|\s+are|\s+have)"
    r"|it(?:'s|\s+is|\s+has)|we(?:'ve|\s+have|\s+say|\s+tell)"
    r"|your\s+(?:surgeon|doctor|nurse|insurance|therapist|dentist)\b.*\b(?:has|says|tells|that)"
    r"|can|feel\s+(?:alert|better|well|strong)|(?:healed|closed|dry)(?=\W*$))\b",
    re.IGNORECASE,
)
_IT_IS = re.compile(
    r"it(?:'s|\s+is)\b", re.IGNORECASE
)  # "until the cut heals, it is fine to shower"
_HAS_AN_AND = re.compile(r"\band\b|^$", re.IGNORECASE)

_VERBS_OF_DONTS = """
    bathe bicycle bike box carry chew climb cross dive douche drive dye fly golf hit hunt jog jump
    kneel mow operate play pluck run scratch scrub shave sign smoke sneeze spit squat stoop strain
    submerge swim tan touch twist vacuum vape wax
"""
_USUALLY_BANNED = re.compile(
    rf"(?:(?:{'|'.join(_VERBS_OF_DONTS.split())})(?!\s+(?:up|with)\b)|blow\s+(?:up|your)"
    r"|do\s+(?:pull|push|sit)-ups|get\s+an?\s+(?:massage|piercing|tattoo)|go\s+(?!walking)\w+ing"
    r"|hold\s+your\s+breath|lean\s+forward|(?:lie|sleep)\s+on\s+your\s+(?:belly|front|stomach)"
    r"|make\s+(?:any|big|important|legal)|pick\s+(?:at|your|up\s+(?!(?:the|your)\b))"
    r"|ride\s+(?!in\b)|skip\s+meals|use\s+(?:bleach|peroxide)|wear\s+(?:contacts|heels)"
    r"|(?:bend|lift|pull|push|soak)(?=\W*$))\b",
    re.IGNORECASE,
)
_BANNED_ING = """
    bath bend bik blow box carry chew climb cough crawl cross crouch cycl danc dig div douch driv
    fly gardn golf jogg jump kick kneel leap lift lung mopp mow pick pluck pull push rak reach rid
    row rubb runn scratch scrubb shav shovel skat ski smok soak spitt squatt stoop strain submerg
    sunbath swimm swing tann twist vacuum vap weightlift wrestl
"""
_DOES_ONE_MORE_THING = re.compile(
    rf"(?:{QUALITY}\s+)*(?:{'|'.join(_BANNED_ING.split())})ing\b", re.IGNORECASE
)
_WITH_A_THING = re.compile(
    r"(?:being\s+(?:around|near|in)|chew|drink|eat|go\s+to|hav|play|swallow|tak|touch|us|visit|wear)"
    r"(?:e|ing)?\s+(?:(?:an?|any|the|your)\s+)?",
    re.IGNORECASE,
)
# "Avoid gum", "do not chew gum" and "do not: gum" go on with names, and "do not lift" with verbs.
_NAMES_WHAT_TO_AVOID = re.compile(
    r"\b(?:avoid(?:ing)?|no|from)\s+$|\b(?:away\s+from|out\s+of)\s", re.IGNORECASE
)
_HAS_AN_OBJECT = re.compile(
    r"(?:carry|chew|do|drink|eat|go\s+(?:back\s+)?to|have|hold|lift|pick\s+up|play|take|touch|use|visit|wear)\s",
    re.IGNORECASE,
)
_IS_A_COMMAND = re.compile(rf"(?:{STEP}|{ACTIVITY_VERBS}\b)", re.IGNORECASE)
MAY_BE_GOOD = re.compile(
    r"\b(?:light|short|gentle|gently|soft(?!\s+drinks)|loose|warm|cool|clear|regular|normal|plenty|lots"
    r"|more(?!\s+than)|extra|fresh|healthy|bland|slow|slowly|deep|plain|clean|small|good|proper"
    r"|frequent|daily|saline|high-fiber|mild|low-fat|again|later|one\s+at\s+a\s+time)\b"
    rf"|{HOW_OFTEN}|\bafter\s+(?:{NUMBER}|(?:an?|that|this|each|every|meals|eating|you|\w+day|your\s+(?:visit|checkup))\b)",
    re.IGNORECASE,
)
_WITH_SOMETHING = re.compile(  # "Carry with the other arm", unlike "lift with the sore one"
    r"\bwith\s+(?!an?\s+open\b|(?:the|your)\s+(?:affected|operated|bad|sore)\b|or\s+without\b)",
    re.IGNORECASE,
)

# "Water and other clear fluids"
_ANOTHER_GOOD_ONE = re.compile(
    rf"(?:another|other|similar|these|those)\b.*(?:{MAY_BE_GOOD.pattern})", re.IGNORECASE
)


def read_part(part: str, joint: str, opening: str, rest: str) -> Part:
    """What a part says behind an opening like "do not ". The rest is all that follows it."""
    if _also_waits(part, joint, rest):
        is_clear = not (may_turn_around(f"until {part}") or is_often_done(part))
    elif is_a_known_step(part):
        may_go_on = _WAITS.search(rest) is not None and _IT_IS.match(part) is not None
        return Part.unclear if may_go_on else Part.step
    else:
        is_one_more = _is_one_more(part, joint, opening, rest) and not may_turn_around(part)
        is_clear = is_one_more or only_says_why(part)
    return Part.dont if is_clear else Part.unclear


def _also_waits(part: str, joint: str, rest: str) -> bool:
    is_joined = _HAS_AN_AND.search(joint) is not None
    return is_joined and _WAITS.search(rest) is not None and _ALSO_WAITS_FOR.match(part) is not None


def _is_one_more(part: str, joint: str, opening: str, rest: str) -> bool:
    if _GOES_ON.match(part):
        return _ANOTHER_GOOD_ONE.match(part) is None
    has_an_or = _AN_OR.match(part) is not None
    part = _AN_OR.sub("", part, count=1)
    if has_an_or and not may_give_something(part):
        return True
    item = part.split(" or ")[0]  # "take a bath" from "take a bath or turn your toes in"
    is_given = is_often_done(item) or (is_often_taken(item) and not _HAS_AN_AND.search(joint))
    if MAY_BE_GOOD.search(item) or _WITH_SOMETHING.search(item) or is_given:
        return False
    if _IS_AN_AMOUNT.match(item):
        return True
    if _NAMES_WHAT_TO_AVOID.search(opening):
        return _names_one_more(item)
    return _bans_one_more(item) or (_lists_names(rest) and _names_one_more(item))


def _names_one_more(item: str) -> bool:
    """Behind "avoid": "jerky", "raw eggs" and "bending over"."""
    if _DOES_ONE_MORE_THING.match(item):
        return True
    thing = _WITH_A_THING.sub("", item, count=1) if "ing" in item else item
    if _IS_A_COMMAND.match(thing):
        return False
    is_a_thing = names_a_thing(thing) or _IS_A_THING.match(thing) is not None
    return is_a_thing or only_names_something(item) or is_often_banned(item)


def _bans_one_more(item: str) -> bool:
    """Behind "do not": "mow the lawn" and "take a bath", but not "take ibuprofen"."""
    if item.lower().startswith("take ") and names_a_medicine(item):
        return False
    if _USUALLY_BANNED.match(item) or is_often_banned(item) or only_names_something(item):
        return True
    with_a_thing = _WITH_A_THING.match(item)
    return with_a_thing is not None and names_a_thing(item[with_a_thing.end() :])


def _lists_names(rest: str) -> bool:
    """ "Eat nuts, popcorn", and "gum, popcorn" below "Do not:"."""
    is_a_verb = _IS_A_COMMAND.match(rest) is not None or _USUALLY_BANNED.match(rest) is not None
    return _HAS_AN_OBJECT.match(rest) is not None or not is_a_verb
