"""Tell a line that lets a patient do something later from one that says what to expect.

"You may drive 1 week after surgery" waits for its day. "You may feel tired 1 week after surgery"
allows nothing, and "Rest 2 days after surgery" means "for 2 days". So the verbs that a permission
can have are listed here, and any other verb is no permission.
"""

from __future__ import annotations

import re

from core.checks.subjects import Subject, mentions
from core.one_rule import START, SYMPTOM, without_labels

_PERMITS = (
    r"(?:(?:what |things )?you (?:may|can)"
    r"|(?:it(?:'s| is) )?(?:ok(?:ay)?|fine|safe) to)(?: also)?"
    r"(?:(?: do)?(?: the following)?:)? "
)
_STARTS = rf"{START}(?! bed\b)"
# "Remove the sling for showers" and "Take the weight off your leg" can go on until a day.
_REMOVES = (
    r"(?:remove|take off(?! (?:from|work|school|time)\b)"
    r"|take (?:(?!(?:days?|time|weight|pressure)\b)[\w-]+ ){1,4}off(?=\W*$))\b(?!.* (?:for|to) )"
)
_SPORT = (
    r"(?:swim|run(?! an? )|jog|hike|bike|cycle|golf|ski|dance|garden|exercise|work out|play"
    r"|participate|take part|engage)"
)
_BATH = r"(?:tub |hot |full )?(?:baths?|showers?)"
_ACTIVITY = (
    rf"(?:{_SPORT}|drive|ride|travel|fly|work|walk|climb|lift|carry|pick up|push|pull|bend|twist"
    r"|squat|kneel|shower|bathe|soak|submerge|wash|shave|brush|chew|vacuum|mow|stop|discontinue"
    rf"|(?:take|have) (?:an? )?{_BATH}|have (?:sex|intercourse|alcohol)|drink alcohol"
    r"|(?:take|use) the stairs|eat (?:normal|regular|solid|anything)\w*"
    r"|do (?:\w+ )?(?:housework|chores|yard ?work|exercises?|sports|lifting|laundry)"
    r"|go (?:swimming|running|jogging|hiking|biking|dancing|up|down|to (?:the gym|work|school))"
    r"|get (?:[\w-]+ ){1,3}wet|(?:get|sit) in(?:to)? (?:a|the) (?:[\w-]+ )?(?:pool|tub|bath))\b"
)
_ALLOWS_AN_ACTIVITY = re.compile(rf"{_PERMITS}(?:{_STARTS}|{_REMOVES}|{_ACTIVITY})", re.IGNORECASE)
_STARTS_OR_REMOVES = re.compile(
    rf"(?:{_PERMITS}|you (?:should|must) |please )?(?:{_STARTS}|{_REMOVES})", re.IGNORECASE
)

# "You may lift only light things 2 weeks after surgery" and "Remove the stockings at night 2 weeks
# after surgery" may leave out "for".
_MAY_LAST_UNTIL_ITS_TIME = re.compile(
    r"\b(?:only|just|no more than|up to|at most|less than|or less|under|at night|daily|every|each"
    r"|twice|times|a day"
    r"|(?:in|on) (?:(?:a|the|your) )?(?:sling|brace|splint|cast|boot|crutches|walker))\b",
    re.IGNORECASE,
)
_GOES_TO_THE_CLINIC = re.compile(
    r"\bto (?:see|have|get|be)\b"
    r"|\b(?:us|clinic|office(?! (?:work|job))|center|department|unit|\w+ology|orthop\w+|hospital"
    r"|surgeon|doctor|physician|nurse|provider)\b",
    re.IGNORECASE,
)

_AS_BEFORE = r"(?:(?:also|likely|probably|sometimes|often|(?:start|begin|continue|stop)(?: to)?) )*"
_HAPPENS_TO_YOU = (
    r"(?:see(?:ing)?|need(?:ing)?|want|becom(?:e|ing)|los(?:e|ing)|gain|find|hear(?:ing)?|pass"
    r"|wake|limp|bleed|bruise|swell|itch|ache|hurt|tire|cough|sweat|leak|struggle|vomit|throw up"
    rf"|hav(?:e|ing) (?!sex|intercourse|alcohol|visitors|(?:an? )?{_BATH}|(?:\w+ )?(?:food|drink))"
    r"|be (?!able to|(?:more |fully )?active|up\b|out\b)"
    r"|get(?:ting)? (?!(?:[\w-]+ ){1,3}wet\b|in\b|into\b|up\b|out\b|back\b))"
)
# "Your scar will fade", unlike "Your bandage may come off".
_HAPPENS_TO_A_PART = (
    r"(?:^|(?<=: ))(?:your|the|these) (?:[\w-]+ ){1,3}(?:will|may|might|could|should) "
    r"(?!be (?:removed|taken|changed)\b|come (?:off|out)\b|get wet\b|start\b|begin\b)"
)
_SAYS_WHAT_TO_EXPECT = re.compile(
    r"\b(?:still|expect|feel(?:s|ing)?|notic(?:e|ing)|experienc(?:e|ing)|develop(?:ing)?)\b"
    r"|\b(?:normal|common|usual) to\b"
    rf"|\byou (?:may|might|can|could|will|should) {_AS_BEFORE}{_HAPPENS_TO_YOU}"
    rf"|{_HAPPENS_TO_A_PART}"
    rf"|\b(?:{SYMPTOM}|tired|sore|swollen|stiff\w*|numb|weak|dizzy|constipated|nauseous|bloated"
    r"|tender\w*|itchy|fatigue|discomfort|energy|appetite|scabs?)\b"
    r"(?! (?:thinners?|pills?|killers?|relievers?|medicines?|medications?|pressure|sugar)\b)",
    re.IGNORECASE,
)

_AND = re.compile(r"\band\b|&", re.IGNORECASE)
_OR_BETWEEN = re.compile(r"\s*,\s*(?:or\s+)?|\s+or\s+", re.IGNORECASE)
# "You may walk now or drive after 1 week", "You may take a sponge bath, or shower after 2 days".
_ALLOWS_ONE_NOW = re.compile(
    r"\b(?:now|today|right away|immediately|already|sponge)\b|^[^,]*,\s*or\b", re.IGNORECASE
)


def allows_an_activity(text: str) -> bool:
    """ "You may drive" and "OK to: shower", unlike "You may feel tired" and "You should rest"."""
    is_permission = _ALLOWS_AN_ACTIVITY.match(without_labels(text)) is not None
    return is_permission and not says_what_to_expect(text)


def says_what_to_expect(text: str) -> bool:
    """ "You may still have swelling", which patients must not read as "Not yet"."""
    return _SAYS_WHAT_TO_EXPECT.search(text) is not None


def is_surely_for_later(text: str) -> bool:
    """Whether "2 weeks after surgery" beside this can't mean "for 2 weeks after surgery"."""
    begins_then = _STARTS_OR_REMOVES.match(without_labels(text)) or allows_an_activity(text)
    is_for_later = bool(begins_then) and not _MAY_LAST_UNTIL_ITS_TIME.search(text)
    is_a_visit = mentions(Subject.visit, text) or _GOES_TO_THE_CLINIC.search(text)
    return is_for_later and not is_a_visit and not says_what_to_expect(text)


def without_alternatives(permission: str) -> str:
    """ "work or school" as one thing: both wait. "And" may join something allowed right away."""
    may_differ = _AND.search(permission) or _ALLOWS_ONE_NOW.search(permission)
    return permission if may_differ else _OR_BETWEEN.sub(" ", permission)
