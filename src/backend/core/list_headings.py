"""Tell what a heading says about the items below it: do them, don't, or neither.

A heading that only names a subject, a time or a purpose bans nothing. Those are known by their
words. Any other heading is unclear, because "Drive" below "Common mistakes" is no advice. An
unknown word must never make a "don't" look like a "do".
"""

from __future__ import annotations

import re
from typing import Optional

from core.harmless_words import has_only_harmless_words
from core.heading_words import (
    ASKS_FOR_HELP,
    GIVES_A_PURPOSE,
    LISTED,
    OPENS_WHAT_IS_FINE,
    REASSURES,
)
from core.headings import ACTIVITIES, ACTIVITY_VERBS, TIME_WORDS
from core.introductions import (
    has_a_null_sign,
    introduces_donts,
    read_through_introduction,
    speaks_for_itself,
)
from core.quantities import Measure, quantities
from core.sides import Side, has_a_cross, side_of_heading
from core.warning_headings import names_warnings
from core.wording import straight_quotes

_ALLOWS = re.compile(rf"{OPENS_WHAT_IS_FINE}\W*", re.IGNORECASE)
_HAS_A_PURPOSE = re.compile(GIVES_A_PURPOSE, re.IGNORECASE)
_REASSURES = re.compile(REASSURES, re.IGNORECASE)
_ONLY_A_TIME = re.compile(rf"{TIME_WORDS}\W*", re.IGNORECASE)
_NAMES_A_MOMENT = re.compile(
    r"(?:when|once|after|(?:each|every)\s+time|before\s+you\s+(?:leave|go|come))\b[^,]*",
    re.IGNORECASE,
)
_NAMES_A_CONDITION = re.compile(r"(?:what\s+to\s+do\s+)?if\b[^,]*", re.IGNORECASE)
_SENDS_FOR_HELP = re.compile(rf"(?:.*,\s*)?{ASKS_FOR_HELP}", re.IGNORECASE)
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
_POINTS_BELOW = re.compile(r"\b(?:these|the\s+following)\b", re.IGNORECASE)
# "Take these with you", unlike "Keep these out of your routine", in harmless words
_TELLS_TO_DO_THEM = re.compile(
    r"(?:(?:please|always|how\s+to|when\s+to)\s+)*(?:(?:do\s+not|don['’]t)\s+(?:skip|miss|forget)|do|try|take|eat|use|bring|follow|practice"
    r"|perform|repeat|wear|drink|choose|expect|pack|start|continue|have|get|buy|you\s+(?:may|can|will))"
    r"\s+(?:all\s+of\s+|one\s+of\s+|any\s+of\s+)?(?:these|the\s+following)\b"
    r"(?!.*\b(?:out|up|away|aside|to|from|by|your\s+helper)\b)",
    re.IGNORECASE,
)
_HOW_OFTEN = re.compile(r"\b(?:times|twice|once)\s+(?:a|an|per)\s", re.IGNORECASE)
_MAX_WORDS = 12  # without a colon
_ENDS_A_SENTENCE = re.compile(r"[.!?]\W*$")
_SAYS_NO = re.compile(
    r"\b(?:\w+n't|not|no|none|nothing|never|without|avoid\w*|stop\w*|quit\w*|skip\w*|wait\w*"
    r"|delay\w*|postpon\w*|prohibit\w*|forbid\w*|ban(?:s|ned)?|refrain\w*|against|away|(?<!wears\s)off|un(?!der|it)\w+)\b",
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
    r"|take\s+(?:your|all|the|it|them|deep|slow|short|small|breaks)|deep\s+breaths?"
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
_ENDS_WITH_AN_ACTIVITY = re.compile(rf"\b(?!activit|exercise|food){ACTIVITIES}\W*$", re.IGNORECASE)


def side_of_items_below(heading: str) -> Optional[Side]:
    """Do or don't, if the heading says so itself: "First 2 weeks: Do not:", "Today you may:"."""
    nearest = _nearest(heading)
    if introduces_donts(nearest):
        return Side.dont
    return side_of_heading(nearest) or (Side.do if _ALLOWS.fullmatch(nearest) else None)


def could_be_an_item(text: str) -> bool:
    """ "Swimming" above "Drive" may be one more item, unlike "Jobs for your helper"."""
    is_set_apart = text.endswith(":") or text.isupper() or _names_what_is_below(text)
    return names_an_activity(text) and not (is_set_apart or _NAMES_A_GROUP.match(text))


def could_be_a_heading(text: str) -> bool:
    if text.endswith(":") or is_a_shouted_ban(text) or _names_what_is_below(text):
        return True
    is_a_task = (_HOW_OFTEN.search(text) or _NAMES_A_TASK.match(text)) is not None
    is_short = len(text.split()) <= _MAX_WORDS and not _ENDS_A_SENTENCE.search(text)
    return is_short and not (is_a_task or is_surely_good(text))


def _names_what_is_below(text: str) -> bool:
    """ "Lifting restrictions" and "Put these off for 6 weeks", which could be items by their verb."""
    names_it = _NAMES_RULES.search(text) or _POINTS_BELOW.search(text)
    return names_it is not None and not _ENDS_A_SENTENCE.search(text)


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
    points_below = _POINTS_BELOW.search(heading) and not _TELLS_TO_DO_THEM.match(heading)
    if _SAYS_WHAT_IT_DOES.match(heading) or (points_below and not _is_about_a_moment(heading)):
        return _SENDS_FOR_HELP.match(heading) is not None or names_warnings(heading)
    return bool(
        has_only_harmless_words(heading)
        or _ONLY_A_TIME.fullmatch(heading)
        or _HAS_A_PURPOSE.match(heading)
        or _REASSURES.match(heading)
        or (is_surely_good(heading) and not says_no(heading))
        or (_is_about_a_moment(heading) and not _POINTS_AT_ITEMS.search(heading))
        or _SENDS_FOR_HELP.match(heading)
        or names_warnings(heading)
    )


def _is_about_a_moment(heading: str) -> bool:
    """ "If you can't sleep", unlike "When not driving" and "If you smoke, your cut may open"."""
    names_a_moment = _NAMES_A_MOMENT.fullmatch(heading) is not None and not says_no(heading)
    return names_a_moment or _NAMES_A_CONDITION.fullmatch(heading) is not None


def may_be_banned(item: str, heading: str) -> bool:
    """Whether "Drive" could be what not to do, below a heading that is unclear."""
    return not _reads_as_a_dont(item, heading) and _has_no_side(item, heading)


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


def unclear_heading_of(text: str) -> Optional[str]:
    """ "Common mistakes" above "Drive" and "Swim", or in "Common mistakes: drive"."""
    heading, *items = text.split("\n")
    if items and could_be_a_heading(heading) and is_unclear(heading):
        has_one = any(_has_no_side(item, heading) for item in items)
        return heading.rstrip(" :") if has_one else None
    *headings, item = heading.split(": ")
    unclear = next(filter(is_unclear, headings), None)
    if items or unclear is None or _has_its_own_side(item) or _reads_as_a_dont(item, unclear):
        return None
    could_be_a_dont = names_an_activity(item) and may_be_banned(item, unclear)
    return unclear if says_no(unclear) or could_be_a_dont else None
