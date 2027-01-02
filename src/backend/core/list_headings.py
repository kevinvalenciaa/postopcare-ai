"""Tell what a heading says about the items below it: do them, don't, or neither.

A heading that only names a subject, a time or a purpose bans nothing. Those are known by their
words. Any other heading is unclear, because "Drive" below "Common mistakes" is no advice. An
unknown word must never make a "don't" look like a "do".
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Optional

from core.harmless_words import HINTS_AT_A_LIMIT, SOMETHING_GOOD, has_only_harmless_words
from core.heading_words import (
    ASKS_FOR_HELP,
    GIVES_A_PURPOSE,
    LISTED,
    OPENS_WHAT_IS_FINE,
    REASSURES,
)
from core.headings import ACTIVITIES, ACTIVITY_VERBS, TIME_WORDS
from core.introductions import (
    STEP,
    has_a_null_sign,
    introduces_donts,
    read_through_introduction,
    speaks_for_itself,
)
from core.often_banned import is_often_banned, sets_a_goal
from core.quantities import Measure, quantities
from core.sides import Side, has_a_cross, side_of_heading
from core.warning_headings import names_warnings
from core.wording import straight_quotes

_ASKS_FOR_A_STEP = re.compile(STEP, re.IGNORECASE)
_ALLOWS = re.compile(rf"{OPENS_WHAT_IS_FINE}\W*", re.IGNORECASE)
_STARTS_WITH_SOMETHING_GOOD = re.compile(
    rf"(?:(?:some|a\s+few|the|our|more|other)\s+)*{SOMETHING_GOOD}", re.IGNORECASE
)
_HAS_A_PURPOSE = re.compile(GIVES_A_PURPOSE, re.IGNORECASE)
_REASSURES = re.compile(REASSURES, re.IGNORECASE)
_ONLY_A_TIME = re.compile(rf"{TIME_WORDS}\W*", re.IGNORECASE)
# "Driving" can be OK from "Week 6" on. In "First 2 weeks" it can just as well be what to avoid.
_STARTS_NOW = re.compile(
    r"\W*(?:(?:for|during|in)\s+)?(?:the\s+)?(?:first|next|until|through|today|tonight|at\s+home|home"
    r"|days?\s*[01]\b|weeks?\s*1\b|months?\s*1\b|\d+\s*(?:hours|days|weeks|months)\W*$)",
    re.IGNORECASE,
)
_NAMES_A_MOMENT = re.compile(
    r"(?:when|once|after|(?:each|every)\s+time|before\s+you\s+(?:leave|go|come))\b[^,]*",
    re.IGNORECASE,
)
# "After your surgeon's okay" and "Rest at home in place of" put off what is below them.
_PUTS_IT_OFF = re.compile(
    r"\b(?:ok|okay|clear(?:s|ed|ance)?|agree[sd]?|approv\w+|says?|check-?ups?|visits?|appointments?"
    r"|heal(?:s|ed|ing)?|before|first|from|until|instead|in\s+place)\b",
    re.IGNORECASE,
)
_NAMES_A_CONDITION = re.compile(r"(?:what\s+to\s+do\s+)?if\b[^,]*", re.IGNORECASE)
_SENDS_FOR_HELP = re.compile(  # unlike "Call our office before"
    rf"(?!.*\bbefore\b)(?:.*,\s*)?{ASKS_FOR_HELP}", re.IGNORECASE
)
_NAMES_RULES = re.compile(r"\b(?:restrictions?|precautions?|limits?|limitations?|rules?)\b", re.I)
_POINTS_AT_ITEMS = re.compile(  # "If you do any of these"
    r"\b(?:do(?:ing)?|try)\s+(?:any|one|these|this|the\s+following)\b", re.IGNORECASE
)
# "Can raise the pressure in your eye" and "Things that may open your cut", in harmless words
_SAYS_WHAT_IT_DOES = re.compile(
    rf"(?:(?:what|{LISTED})\s+(?:(?:that|which)\s+)?)?(?:can|may|could|might|will|would)\s+"
    r"(?!(?:you|i|we|help|happen)\b)",
    re.IGNORECASE,
)
_NAMES_A_TASK = re.compile(  # "Rinse with salt water"
    r"(?:rinse|brush|clean|wash|apply|massage|move|step|squeeze|tilt|roll|change|cover|mix|put\s+on"
    r"|pull\s+down)\s+(?:your|the|an?|with|in|on)\s+\w",
    re.IGNORECASE,
)
_POINTS_BELOW = re.compile(
    r"\b(?:these|the\s+following(?!\s+(?:day|morning|week|month)))\b", re.IGNORECASE
)
_POINTS_BACK = re.compile(r"\b(?:if|when|above)\b", re.IGNORECASE)  # "If these get worse, call us."
# "Take these with you", unlike "Keep these out of your routine", in harmless words
_TELLS_TO_DO_THEM = re.compile(
    r"(?:(?:please|always|how\s+to|when\s+to)\s+)*(?:(?:do\s+not|don['’]t)\s+(?:skip|miss|forget)|do|try|take|eat|use|bring|follow|practice"
    r"|perform|repeat|wear|drink|choose|expect|pack|start|continue|have|get|buy|you\s+(?:may|can|will))"
    r"\s+(?:(?:all|one|any|some)\s+of\s+)?(?:these|the\s+following)\b"
    r"(?!.*\b(?:out|up|away|aside|to|from|by|your\s+helper)\b)",
    re.IGNORECASE,
)
_HOW_OFTEN = re.compile(r"\b(?:times|twice|once)\s+(?:a|an|per)\s", re.IGNORECASE)
_MAX_WORDS = 12  # without a colon
_ENDS_A_SENTENCE = re.compile(r"[.!?]\W*$")
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")
_IS_A_SHOUT = re.compile(r"(?:\S+\s+){0,3}\S+!$")  # "Hands off!"
_GIVES_LEAVE = re.compile(  # "It's fine to go back to your usual activities."
    r"\b(?:(?:ok|okay|fine|safe|allowed)\s+to|you\s+(?:may|can)\s+(?:do|start|resume|go\s+back\s+to))\b"
    r"(?!.*\b(?:only|unless|if)\b)",
    re.IGNORECASE,
)
_SAYS_NO = re.compile(
    r"\b(?:\w+n't|not|no|none|nothing|never|without|avoid\w*|stop\w*|quit\w*|skip\w*|wait\w*"
    r"|delay\w*|postpon\w*|prohibit\w*|forbid\w*|ban(?:s|ned)?|refrain\w*|against|away"
    r"|(?<!wears\s)off(?!\s+work\b)|un(?!der|it)\w+)\b",
    re.IGNORECASE,
)
_HINTS_AT_A_RISK = re.compile(
    r"\b(?:problem|trouble|safety|risk\w*|danger\w*|high|(?<!of\s)allerg\w+|mistakes?|bad|worst|harm\w*"
    r"|hurt\w*|upset\w*|careful|caution|later)\b",
    re.IGNORECASE,
)
# "Rest often", "Drink water", "Keep the bandage dry". Nobody tells a patient not to.
_SURELY_GOOD = re.compile(
    r"(?:(?:please|always|gently|slowly)\s+)?(?:rest(?:ing)?|relax|cough|breathe|walk(?:ing)?"
    r"|(?:drink|drinking)\s+(?:plenty|lots|more|extra|enough|clear|water|fluids|\d)"
    r"|(?:raise|elevate|prop|ice)\s+(?:up\s+)?your|wash\s+your\s+hands|wear|(?:short|daily)\s+walks"
    r"|keep\s+.*\b(?:dry|clean|covered|raised|elevated|up|handy|moving|visits?|appointments?)"
    r"|eat\s+(?:soft|healthy|small|high-fiber|fiber|light|bland|slowly|fruits?|vegetables)"
    r"|use\s+(?:your|a|the)\s+(?:walker|cane|crutches|sling|brace|ice\s+pack|pillows?)"
    r"|take\s+(?:your|all|the|it(?!\s+easy)|them|deep|slow|short|small|breaks)|deep\s+breaths?"
    r"|sleep\s+(?:on\s+your\s+back|with|propped)|have\s+(?:someone|a\s+(?:friend|family))"
    r"|follow|change\s+your|pat|check|bring|(?:soft|healthy|high-fiber|bland)\s+foods?"
    r"|clear\s+liquids|water|fruits?|vegetables)\b",
    re.IGNORECASE,
)
_STATES_SOMETHING = re.compile(
    r"[\W\d]*$|[(\d]|.*\d{3}[-. ]\d{4}\b|.*\b(?:is|are|was|were|will|you|we|they|it|ok|okay)\b",
    re.IGNORECASE,
)
_COMMAND_OR_ACTIVITY = re.compile(
    rf"(?:any\s+|heavy\s+|hot\s+|contact\s+|taking\s+|using\s+)*(?:{ACTIVITIES}|{ACTIVITY_VERBS}"
    r"|aspirin|ibuprofen|sports|saunas?|ladders?|lotions?|creams?|heating|housework|gardening|yard"
    r"|weights)\b",
    re.IGNORECASE,
)

_NAMES_A_GROUP = re.compile(
    r"(?:how|what|when|things|ways|tips|jobs|chores|activit(?:y|ies)|exercises?|movements?|sports)\s+\w",
    re.IGNORECASE,
)
_TELLS_WHO_DOES_IT = re.compile(  # "Your driver does the driving", unlike "Driving if you can"
    r"\W*(?:(?!(?:if|when|while|that|which|than|or|and)\b)[\w'-]+\s+){1,4}"
    r"(?:is|are|does|do|has|have|will|can|should|must)\b",
    re.IGNORECASE,
)
_LEADS_TO_ITEMS = re.compile(r"\b(?:from|of|with|for)$", re.IGNORECASE)  # "Take a rest from"
_ENDS_WITH_AN_ACTIVITY = re.compile(rf"\b(?!activit|exercise|food){ACTIVITIES}\W*$", re.IGNORECASE)


@lru_cache(maxsize=4096)
def side_of_items_below(heading: str) -> Optional[Side]:
    """Do or don't, if the heading says so itself: "First 2 weeks: Do not:", "Today you may:"."""
    nearest = _nearest(heading)
    if introduces_donts(nearest):
        return Side.dont
    allows = _ALLOWS.fullmatch(nearest) or _names_something_good(nearest)
    return side_of_heading(nearest) or (Side.do if allows else None)


def _names_something_good(heading: str) -> bool:
    """ "Good foods to try" and "Best drinks for your throat", unlike "Best avoided"."""
    starts_well = _STARTS_WITH_SOMETHING_GOOD.match(heading) is not None
    return starts_well and has_only_harmless_words(heading)


def could_be_an_item(text: str) -> bool:
    """ "Swimming" above "Drive" may be one more item, unlike "Jobs for your helper"."""
    is_set_apart = ":" in text or text.isupper() or _names_what_is_below(text)
    is_a_group = _NAMES_A_GROUP.match(text) is not None or _names_a_risk(text)
    needs_more = _TELLS_WHO_DOES_IT.match(text) or _LEADS_TO_ITEMS.search(text)
    return names_an_activity(text) and not (is_set_apart or is_a_group or needs_more)


def could_be_a_heading(text: str) -> bool:
    if text.endswith(":") or _IS_A_SHOUT.match(text) or _names_what_is_below(text):
        return True
    is_a_task = (_HOW_OFTEN.search(text) or _NAMES_A_TASK.match(text)) is not None
    is_short = len(text.split()) <= _MAX_WORDS and not _ENDS_A_SENTENCE.search(text)
    return is_short and not (is_a_task or is_surely_good(text))


def _names_what_is_below(text: str) -> bool:
    """ "Lifting restrictions" and "Put these off for 6 weeks", which look like items."""
    names_it = points_below(text) or _NAMES_RULES.search(text) is not None
    return names_it and not _ENDS_A_SENTENCE.search(text)


def points_below(text: str) -> bool:
    """ "Hold these medicines until your doctor restarts them"."""
    return _POINTS_BELOW.search(text) is not None


def says_what_follows(text: str) -> bool:
    """ "Avoid the following." and "Skip these for now!", which could end with a colon."""
    last_sentence = _SENTENCE_BREAK.split(text)[-1]
    points_ahead = points_below(last_sentence) and not _POINTS_BACK.search(last_sentence)
    return points_ahead and _ENDS_A_SENTENCE.search(last_sentence) is not None


def is_a_shouted_ban(text: str) -> bool:
    """ "Not yet!" says no to what is below it, or to a question above it."""
    return text.endswith("!") and side_of_items_below(text.rstrip(" !")) is Side.dont


def may_head_donts(text: str) -> bool:
    """ "Too soon for" and "Never", even if "Drive" is the row below, without a colon."""
    is_a_ban = side_of_items_below(text) is Side.dont
    return could_be_a_heading(text) and (is_a_ban or is_unclear(text))


def is_unclear(heading: str) -> bool:
    """Whether a heading may be about what not to do, for all that its words tell."""
    nearest = _nearest(heading)
    return side_of_items_below(nearest) is None and not _bans_nothing(nearest)


def _nearest(heading: str) -> str:
    return " ".join(straight_quotes(heading).split()).rpartition(": ")[2]


def _bans_nothing(heading: str) -> bool:
    names_them = points_below(heading) and not _TELLS_TO_DO_THEM.match(heading)
    if _SAYS_WHAT_IT_DOES.match(heading) or (names_them and not _is_about_a_moment(heading)):
        return _SENDS_FOR_HELP.match(heading) is not None or names_warnings(heading)
    return bool(
        has_only_harmless_words(heading)
        or _ONLY_A_TIME.fullmatch(heading)
        or _HAS_A_PURPOSE.match(heading)
        or _REASSURES.match(heading)
        or (is_surely_good(heading) and not (says_no(heading) or _PUTS_IT_OFF.search(heading)))
        or (_is_about_a_moment(heading) and not _POINTS_AT_ITEMS.search(heading))
        or _SENDS_FOR_HELP.match(heading)
        or names_warnings(heading)
    )


def _is_about_a_moment(heading: str) -> bool:
    """ "If you can't sleep", unlike "When not driving" and "If you smoke, your cut may open"."""
    names_a_moment = _NAMES_A_MOMENT.fullmatch(heading) is not None
    is_now = not (says_no(heading) or _PUTS_IT_OFF.search(heading.partition(" ")[2]))
    return (names_a_moment and is_now) or _NAMES_A_CONDITION.fullmatch(heading) is not None


def starts_at_once(heading: str) -> bool:
    """ "TODAY" and "First 3 days", unlike "Week 6"."""
    nearest = _nearest(heading)
    return _ONLY_A_TIME.fullmatch(nearest) is not None and _STARTS_NOW.match(nearest) is not None


def needs_a_clear_yes(item: str, heading: str) -> bool:
    """Whether "Drive" stands below a heading that doesn't allow it, such as "For your safety"."""
    return is_often_banned(item) and not (_has_its_own_side(item) or is_clear_about_it(heading))


def is_clear_about_it(heading: str) -> bool:
    nearest = _nearest(heading)
    is_a_later_time = _ONLY_A_TIME.fullmatch(nearest) and not starts_at_once(nearest)
    allows = is_a_later_time or _REASSURES.match(nearest) or sets_a_goal(nearest)
    gives_leave = _GIVES_LEAVE.search(nearest) and not says_no(nearest)
    return bool(allows or gives_leave) or side_of_items_below(nearest) is not None


@lru_cache(maxsize=4096)
def may_be_banned(item: str, heading: str) -> bool:
    """Whether "Drive" could be what not to do, below a heading that is unclear."""
    return _has_no_side(item, heading) and not _reads_as_a_dont(item, heading)


def _has_no_side(item: str, heading: str) -> bool:
    if _has_its_own_side(item) or not any(map(str.isalnum, item)):
        return False
    if says_no(heading):
        return True
    return not (is_surely_good(item) or _STATES_SOMETHING.match(item) or _gives_a_dose(item))


def _gives_a_dose(item: str) -> bool:
    """ "Prednisolone, 1 drop 4 times a day"."""
    return any(amount.measure is Measure.dose for amount in quantities(item))


def says_no(heading: str) -> bool:
    return _SAYS_NO.search(straight_quotes(heading)) is not None


def hints_at_a_limit(heading: str) -> bool:
    """ "Problem positions", "Medicines with aspirin" and "Best avoided"."""
    return says_no(heading) or _names_a_risk(heading)


def leans_to_donts(heading: str) -> bool:
    """ "Common mistakes", "Lifting restrictions" and "Things that may open your cut"."""
    names_limits = hints_at_a_limit(heading) or _NAMES_RULES.search(heading) is not None
    return names_limits or _SAYS_WHAT_IT_DOES.match(heading) is not None


def only_names_a_subject(heading: str) -> bool:
    """ "Common mistakes" and "To prevent clots", unlike "Take your pills without food"."""
    names_it = (
        _names_a_risk(heading)
        or _SAYS_WHAT_IT_DOES.match(heading)
        or _HAS_A_PURPOSE.match(heading)
        or _ONLY_A_TIME.fullmatch(heading)
    )
    return bool(names_it) and not (_ASKS_FOR_A_STEP.search(heading) or is_surely_good(heading))


def _names_a_risk(heading: str) -> bool:
    """ "Aspirin products" and "Problem positions"."""
    lower_case = heading.lower()
    return bool(_HINTS_AT_A_RISK.search(heading) or HINTS_AT_A_LIMIT.search(lower_case))


def _has_its_own_side(item: str) -> bool:
    """ "No driving" and "✗ Drive"."""
    return speaks_for_itself(item) or has_a_cross(item) or has_a_null_sign(item)


def _reads_as_a_dont(item: str, heading: str) -> bool:
    """ "Activity restrictions: driving"."""
    in_one_line = f"{heading.rstrip(' :')}: {item}"
    return read_through_introduction(in_one_line).startswith("do not ")


def names_an_activity(item: str) -> bool:
    is_one = _COMMAND_OR_ACTIVITY.match(item) or _ENDS_WITH_AN_ACTIVITY.search(item)
    return is_one is not None and not is_surely_good(item)


def is_surely_good(item: str) -> bool:
    return _SURELY_GOOD.match(item) is not None


def heading_and_items(text: str) -> tuple[str, list[str]]:
    """ "Common mistakes" and its items, below it or in "Common mistakes: drive"."""
    heading, *items = text.split("\n")
    if items:
        return heading, items
    heading, _, item = heading.rpartition(": ")
    return heading, [item]


def unclear_heading_of(text: str) -> Optional[str]:
    """ "Common mistakes" above "Drive" and "Swim", or in "Common mistakes: drive"."""
    heading, *items = text.split("\n")
    if items:
        may_be_unclear = could_be_a_heading(heading) and is_unclear(heading)
        leaves_it_open = _has_no_side if may_be_unclear else needs_a_clear_yes
        has_one = any(leaves_it_open(item, heading) for item in items)
        return heading.rstrip(" :") if has_one else None
    *headings, item = heading.split(": ")
    unclear = next(filter(is_unclear, headings), None)
    if items or unclear is None or _has_its_own_side(item) or _reads_as_a_dont(item, unclear):
        return None
    could_be_a_dont = names_an_activity(item) and may_be_banned(item, unclear)
    return unclear if says_no(unclear) or could_be_a_dont else None
