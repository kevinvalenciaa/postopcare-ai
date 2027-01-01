"""Tell what a part behind a "don't" is: one more don't, a step of its own, or unclear.

Behind "do not" or "avoid", every part stays a don't unless it says by itself that it is allowed, as
"showers are fine" does, or gives an order of its own, as "drink 8 glasses of water a day" does.
Some words fit both: "Do not bend, raise your arm". Those are for the clinician to settle.
"""

from __future__ import annotations

import re
from enum import Enum, auto

from core.dont_words import (
    DOING_SOMETHING,
    HOW_OFTEN,
    NEVER_ASKED,
    NEXT_CLAUSE,
    QUALITY,
    SAYS_WHEN_OR_WHY,
    SOMEONE_MUST,
    THING,
    THINGS,
)
from core.headings import ACTIVITY_VERBS
from core.introductions import STEP
from core.names_to_avoid import names_a_thing
from core.next_rows import ENDS_OR_GOES_ON
from core.often_banned import is_often_banned
from core.quantities import NUMBER
from core.reasons import only_says_why
from core.review.plain_items import only_names_something


class Part(Enum):
    dont = auto()
    step = auto()
    unclear = auto()


# "Your pool", unlike "your dressing should be changed daily" and "walking is fine".
_SAYS_MORE = (
    r"\b(?:should|must|may|can|could|will|needs?|has|have|is|are|was|were|helps?|\w+n't"
    r"|(?<!not\s)(?:ok|okay|fine|safe|allowed|encouraged|recommended))\b"
)
_WITH_NO_MORE_SAID = rf"(?!(?:(?!{NEXT_CLAUSE}).)*{_SAYS_MORE})"
_ONE_OF_THEM = (
    r"(?:an?|the|any|anybody|anyone|anything|other|your|some|these|those|similar|more\s+than"
    r"|another)\b"
    rf"{_WITH_NO_MORE_SAID}"
)
_LENGTH_OR_AMOUNT = (
    r"(?:(?:for|about|around|usually|up\s+to|at\s+(?:least|most)|the\s+first)\s+)*"
    rf"{NUMBER}(?:\s*[a-z]+)?{ENDS_OR_GOES_ON}"
)
# "For the rest of your life". It has to end there: "for the first week sleep on your back".
_TIME_IN_WORDS = (
    r"for\s+(?:life|(?:(?:the|your|an?|at\s+least|another|several|few|first|next|whole|entire"
    r"|rest\s+of)\s+)+(?:day|night|week|month|year|life)s?)"
    r"(?:\s+after\s+(?:your\s+)?(?:surgery|operation))?"
    r"(?=\W*$)"
)
_ONE_WORD_MORE = r"(?:\w+ly|mg)(?=\W*$)"
_GOES_ON = re.compile(
    rf"(?:or\s+)?(?:{THINGS}|{_ONE_OF_THEM}|{NEVER_ASKED}|{_LENGTH_OR_AMOUNT}"
    rf"|{_TIME_IN_WORDS}|{SAYS_WHEN_OR_WHY}|{_ONE_WORD_MORE})|or\s+(?!{SOMEONE_MUST})",
    re.IGNORECASE,
)
# "Until you can turn your head and are off pain medicine"
_WAITS = re.compile(r"\b(?:until|unless|if|when|while|before)\b", re.IGNORECASE)
_ALSO_WAITS_FOR = re.compile(
    r"(?:is|are|has|have\s+(?:healed|closed|stopped|been|seen|had)|you(?:'re|'ve|\s+are|\s+have)"
    r"|it(?:'s|\s+is|\s+has)|we(?:'ve|\s+have|\s+say|\s+tell)"
    r"|your\s+(?:surgeon|doctor|nurse|insurance)\b.*\b(?:has|says|tells|that)"
    r"|can|feel\s+(?:alert|better|well|strong)|(?:healed|closed|dry)(?=\W*$))\b",
    re.IGNORECASE,
)

# "Do not swim until it heals, it is fine to shower", but also "until we see you and it is safe to"
_MAY_ALLOW = re.compile(r"it(?:'s|\s+is)\s+(?:ok|okay|fine|safe|good|best)\s+to\b", re.IGNORECASE)

_AS_TOLERATED = re.compile(
    r"\bas\s+(?:tolerated|able|comfortable|desired|you\s+like)\b", re.IGNORECASE
)
_IS_ALLOWED = (
    r"(?:(?<!not\s)\b(?:ok|okay|fine|safe|allowed|permitted|encouraged|recommended)\b"
    r"|\b(?:is|are)\s+(?:a\s+)?(?:good|better|best)\b|(?<!\bto\s)\bhelps?\b|\bwon't\s+hurt\b"
    r"|\bcan\s+(?:start|begin|resume)\b"
    r"|\b(?:should|must|needs?\s+to|ha(?:s|ve)\s+to|you\s+(?:can|may))\b(?!\s+not\b))"
)
# "Walking without help" allows nothing.
_SAYS_IT_IS_ALLOWED = re.compile(
    rf"(?:(?!{NEXT_CLAUSE}|\bwithout\b).)*{_IS_ALLOWED}", re.IGNORECASE
)


def _any_of(words: str) -> str:
    return "|".join(words.split())


# No sheet tells a patient not to do these.
_ALWAYS_GOOD = _any_of(
    """
    always alternate blot check choose consider continue dab empty encourage finish follow
    hydrate increase limit log moisturize monitor notify prop reapply record reduce relax remember
    report schedule sip sponge swallow switch tell wait wiggle
    """
)
_GOOD_WITH_MORE_WORDS = (
    r"(?:be|make)\s+(?:sure|careful|gentle)|breathe\s+(?:deeply|slowly|in\b|through)"
    r"|bring\s+(?:your|a|the|someone)|come\s+(?:in|back|to)|contact\s+(?:us|your|the)"
    r"|cut\s+(?:down|back)|do\s+(?:your|the)\s+(?:\w+\s+)?exercises|dry\s+(?:it|off|well|the)"
    rf"|drink\s+(?:more(?!\s+than)|enough|extra|clear|{NUMBER}\s+(?:glasses|cups|bottles|liters))"
    r"|get\s+(?:up\s+slowly|plenty|enough|lots|help|some|extra)|go\s+to\s+the\s+(?:er|emergency)"
    r"|go\s+for\s+(?:an?\s+)?(?:\w+\s+)?walks?|have\s+(?:your|the)\s+\w+\s+\w+ed"
    r"|leave\s+(?:it|them|(?:the|your)\s+\w+)\s+(?:on|alone|open|in)"
    r"|(?:gargle|rinse|swish)\s+(?!(?:for|until)\b)\w+|lift\s+with\s+your\s+(?:legs|knees)"
    r"|see\s+(?:your|us|a|the)|watch\s+(?:for|out)"
)
_PLACE = r"(?:call|change|rest|shower|sleep|walk)\s+(?:area|center|home|room|stall|stop|trail)s?\b"
_GOOD_ORDER = rf"(?:{_ALWAYS_GOOD}|{_GOOD_WITH_MORE_WORDS})\b"
_ORDER = rf"(?!{_PLACE}){STEP}(?!-)"  # "sit-ups"
# "Take a bath", "use a straw" and "sit in low chairs" sound like orders, but nobody gives them.
_WITH_SOMETHING_BAD = re.compile(
    r"(?:eat|hold|lie|resume|sit|sleep|start|take|try|use|walk|wear)\s+"
    r"(?:(?:in|on|with|an?|any|some|the)\s+)*(?!(?:cold|hot)\s+(?:drinks|foods?))"
    rf"(?:(?:(?:{QUALITY}|low)\s+)+{THING}"
    r"|alcohol|candy|chips|gum|nuts|popcorn|seeds|straws?|tampons)\b"
    r"|hold\s+your\s+breath|(?:lie|sleep)\s+on\s+your\s+(?:belly|front|stomach)",
    re.IGNORECASE,
)
# "Walk dogs" and "use bleach" name something that no rule knows, unlike "use pillows".
_HELPFUL = _any_of(
    """
    acetaminophen antibiotics bandages bland braces breaks care cool crutches dressings fiber
    fluids fruit gauze gloves help home ice indoors it lotion masks meals medicines?
    moisturizer naps often ointment one outside pads pillows pills protein shoes slippers small
    snacks soap socks soft soup steps stockings sunscreen support them these this turns tylenol
    vegetables water well yogurt
    """
)
_WITH_SOMETHING_UNKNOWN = re.compile(
    rf"(?:change|eat|hold|take|use|walk|wear)\s+(?!(?:{_HELPFUL}|\w+ly)\b)[a-z][\w'-]*"
    r"(?=\W*$|\s+(?:for|or|until)\b)",
    re.IGNORECASE,
)
_AFTER_THAT = r"(?:after\s+that|afterwards|from\s+then\s+on)\s+\w"
# "For pain swallow acetaminophen"
_LEADS_TO_AN_ORDER = r"(?:for|if|when|after|before|until|during|on|at|once)\s+(?:[\w'-]+\s+){1,5}?"
_IS_A_GOOD_ORDER = re.compile(
    rf"{_AFTER_THAT}|(?:{_LEADS_TO_AN_ORDER})?{_GOOD_ORDER}", re.IGNORECASE
)
_IS_AN_ORDER = re.compile(rf"(?:{_LEADS_TO_AN_ORDER})?{_ORDER}", re.IGNORECASE)

# These fit both: "Do not bend, raise your arm" and "Avoid stress, support groups".
_MORE_COMMANDS = _any_of(
    """
    add be begin breathe bring buy care change chop clean close come cook cough cover do dry find
    flex freeze ice lean leave look loosen make massage measure mix move open order pack pick plan
    pour practice prepare press protect raise roll rotate see serve skip smear spray spread squeeze
    step stretch suck support tape text tighten trim tuck turn unwrap visit warm watch weigh wrap
    """
)
_COMMAND = rf"(?:{ACTIVITY_VERBS}|{_MORE_COMMANDS})\b(?!-)"  # "push-ups"
_ITS_OBJECT = (
    r"(?=\s+(?:the|your|an?|it|them|this|some|more|plenty|lots|up|down|on|off|out|in|with|to"
    rf"|well|often|\w+ly|every|each|after|before|at|{NUMBER})\b)"
)
_COMMAND_WITH_ITS_OBJECT = re.compile(rf"{_COMMAND}{_ITS_OBJECT}", re.IGNORECASE)
_COMMAND_FOR_EACH_DAY = re.compile(rf"{_COMMAND}.*{HOW_OFTEN}", re.IGNORECASE)
_ALSO_A_NAME = (
    r"(?:(?:golf|work|travel|heat|exercise|play|massage)(?=\W*$|\s+(?:for|until)\b)"
    r"|(?:exercise|stretch)\s+class|(?:ice|bike)\s+(?:skating|riding))"
)
_SAYS_NO_MORE = re.compile(_WITH_NO_MORE_SAID, re.IGNORECASE)
_OPENS_WITH_A_COMMAND = re.compile(rf"(?!{_ALSO_A_NAME}){_COMMAND}", re.IGNORECASE)

_VERBS_OF_DONTS = """
    bathe bicycle bike box carry chew climb cross dive douche drive dye fly golf hit hunt jog jump
    kneel mow operate play pluck run scratch scrub shave sign smoke sneeze spit squat stoop strain
    submerge swim tan touch twist vacuum vape wax
"""
# "Avoid gum", "do not chew gum" and "do not: gum" go on with names, and "do not lift" with verbs.
_NAMES_WHAT_TO_AVOID = re.compile(
    r"\b(?:avoid(?:ing)?|no|from)\s+$|\b(?:away\s+from|out\s+of)\s", re.IGNORECASE
)
_HAS_AN_OBJECT = re.compile(
    r"(?:chew|drink|eat|go\s+to|have|play|take|touch|use|visit|wear)\s", re.IGNORECASE
)
_MAY_BE_GOOD = re.compile(
    r"(?:light|short|gentle|soft(?!\s+drinks)|loose|warm|cool|clear|regular|normal|plenty|lots"
    r"|more(?!\s+than)|extra|fresh|healthy|bland|slow|deep|plain|clean|small|good|proper|frequent"
    r"|daily|saline|high-fiber)\b"
    rf"|.*(?:{HOW_OFTEN}|\b(?:again|later|one\s+at\s+a\s+time|with\s+(?:care|help))\b"
    r"|\bafter\b(?!\s+(?:the\s+|your\s+)?(?:operation|procedure|surgery)\b))",
    re.IGNORECASE,
)
_DOES_ONE_MORE_THING = re.compile(
    rf"(?:{QUALITY}\s+)*{DOING_SOMETHING}{_WITH_NO_MORE_SAID}", re.IGNORECASE
)
_USUALLY_BANNED = re.compile(
    rf"(?:(?:{_any_of(_VERBS_OF_DONTS)})(?!\s+(?:up|with)\b)|blow\s+(?:out|up|your)|do\s+(?:pull|push|sit)-ups"
    r"|get\s+an?\s+(?:massage|piercing|tattoo)|go\s+(?!walking)\w+ing|hold\s+your\s+breath"
    r"|lean\s+forward|(?:lie|sleep)\s+on\s+your\s+(?:belly|front|stomach)"
    r"|make\s+(?:any|big|important|legal)|pick\s+(?:at|your|up\s+(?!(?:the|your)\b))"
    r"|ride\s+(?!in\b)|skip\s+meals|use\s+(?:bleach|peroxide)|wear\s+(?:contacts|heels)"
    rf"|(?:bend|lift|pull|push|soak)(?=\W*$))\b{_WITH_NO_MORE_SAID}",
    re.IGNORECASE,
)


def read_part(part: str, opening: str, rest: str) -> Part:
    """What a part says behind an opening like "do not ". The rest is all that follows it."""
    if _goes_on(part, rest):
        return Part.unclear if _MAY_ALLOW.match(part) else Part.dont
    first_item = _first_item_of(part)
    if _NAMES_WHAT_TO_AVOID.search(opening):
        is_a_step, is_one_more = gives_an_order(part), _names_one_more(first_item)
    else:
        is_a_step = _gives_an_order_behind_do_not(part)
        is_one_more = _bans_one_more(first_item) or (
            _lists_names(rest) and _names_one_more(first_item)
        )
    if is_a_step:
        return Part.step
    return Part.dont if is_one_more and not _MAY_BE_GOOD.match(part) else Part.unclear


def gives_an_order(part: str) -> bool:
    """ "Raise your leg", which can't go on with "avoid" as it could with "do not"."""
    has_a_command = _COMMAND_WITH_ITS_OBJECT.match(part) is not None
    return _gives_an_order_behind_do_not(part) or (has_a_command and not is_often_banned(part))


def _gives_an_order_behind_do_not(part: str) -> bool:
    is_allowed = _SAYS_IT_IS_ALLOWED.match(part) or _AS_TOLERATED.search(part)
    if is_allowed or _IS_A_GOOD_ORDER.match(part):
        return True
    is_an_order = _IS_AN_ORDER.match(part) or _COMMAND_FOR_EACH_DAY.match(part)
    return is_an_order is not None and not _may_be_banned_too(part)


def _goes_on(part: str, rest: str) -> bool:
    if _AS_TOLERATED.search(part):
        return False
    still_waits = _WAITS.search(rest) is not None and _ALSO_WAITS_FOR.match(part) is not None
    return still_waits or _GOES_ON.match(part) is not None or only_says_why(part)


def _names_one_more(part: str) -> bool:
    """Behind "avoid": "jerky", "raw eggs" and "bending over"."""
    if _opens_like_an_order(part):
        return False
    is_a_thing = names_a_thing(part) and _SAYS_NO_MORE.match(part) is not None
    return is_a_thing or _is_known(part) or _DOES_ONE_MORE_THING.match(part) is not None


def _bans_one_more(part: str) -> bool:
    """Behind "do not": "mow the lawn"."""
    return _is_known(part) or _USUALLY_BANNED.match(part) is not None


def _lists_names(rest: str) -> bool:
    """ "Eat nuts, popcorn", and "gum, popcorn" below "Do not:"."""
    is_a_verb = _opens_like_an_order(rest) or _USUALLY_BANNED.match(rest) is not None
    return _HAS_AN_OBJECT.match(rest) is not None or not is_a_verb


def _opens_like_an_order(part: str) -> bool:
    return any(verb.match(part) for verb in (_OPENS_WITH_A_COMMAND, _IS_AN_ORDER, _IS_A_GOOD_ORDER))


def _may_be_banned_too(order: str) -> bool:
    is_unknown = _WITH_SOMETHING_UNKNOWN.match(order) is not None
    is_bad = _WITH_SOMETHING_BAD.match(order) is not None
    return is_unknown or is_bad or is_often_banned(_first_item_of(order))


def _first_item_of(part: str) -> str:
    """ "Take a bath" from "take a bath or turn your toes in"."""
    return part.split(" or ")[0]


def _is_known(part: str) -> bool:
    if _IS_AN_ORDER.match(part):
        return _WITH_SOMETHING_BAD.match(part) is not None or is_often_banned(part)
    return only_names_something(part) or is_often_banned(part)
