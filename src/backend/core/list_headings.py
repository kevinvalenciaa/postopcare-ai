"""Tell what a heading says about the items below it: do them, don't, or neither.

A heading that only names a subject, a time or a purpose bans nothing. Those are known by their
words. Any other heading is unclear, because "Drive" below "Common mistakes" is no advice. An
unknown word must never make a "don't" look like a "do".
"""

from __future__ import annotations

import re
from typing import Optional

from core.heading_words import ASKS_FOR_HELP, GIVES_A_PURPOSE, OPENS_WHAT_IS_FINE, REASSURES
from core.headings import ACTIVITIES, TIME_WORDS
from core.introductions import (
    has_a_null_sign,
    introduces_donts,
    read_through_introduction,
    speaks_for_itself,
)
from core.sides import Side, has_a_cross, side_of_heading
from core.warning_headings import names_warnings
from core.wording import straight_quotes

_ALLOWS = re.compile(rf"{OPENS_WHAT_IS_FINE}\W*", re.IGNORECASE)
_HAS_A_PURPOSE = re.compile(GIVES_A_PURPOSE, re.IGNORECASE)
_REASSURES = re.compile(REASSURES, re.IGNORECASE)
_ONLY_A_TIME = re.compile(rf"{TIME_WORDS}\W*", re.IGNORECASE)
_NAMES_A_MOMENT = re.compile(r"(?:when|once|if|after|(?:each|every)\s+time)\b", re.IGNORECASE)
_LISTS_SIGNS = re.compile(rf"(?:if\b|{ASKS_FOR_HELP})", re.IGNORECASE)
_MAX_WORDS = 12  # without a colon
_ENDS_A_SENTENCE = re.compile(r"[.!?]\W*$")
_HARMLESS_WORDS = frozenset(
    """
    a about activities activity after again all allergies always am an and anesthesia any
    appointment appointments are around arrange arrive as ask at back balance bandage bandages
    bath bathing bathroom baths be bed bedroom bedtime before belly better bladder bleeding body
    bones bowel bowels brace breakfast breath breathing breaths bring bruising buy by can cane
    car care caregiver caring cast center change changes changing check checklist chest clean
    cleaning clinic clothes clothing clots comfort comfortable coming constipation contact
    contacts control cough coughing crutches daily dates day days deep diet dinner directions
    discharge do doctor does doing dose doses down drain dressing dressings drink drinking
    drinks drive driver driving during each early easy eat eating elevate elevation emptying
    encourage energy equipment evening every everyday exercise exercises expect family feel
    feeling feet fiber first fluid fluids follow follow-up following followup food foods for
    form forms friends from full gauze general gentle get getting go goal goals going good great
    have healing health healthy heart help helper helpers helpful helping helps here hernia hip
    home hospital hourly hours house household how hydrated hydration hygiene i ice if important
    in incision incisions information instructions into is it items job joint keep key kitchen
    knee know later learn leave leaving leg legs life lifestyle lift lifting light list little
    living look looking lunch lungs main make manage management managing may meal meals medical
    medication medications medicine medicines meds mental milestones mobility month months mood
    more morning move movement moving much muscles must-do my nausea need needs next night
    nights normal note notes number numbers nurse nutrition of office often ok okay on once one
    operation order other our out over overnight pack pain pair partner patient patients
    pharmacy phase phone physical pillow pillows pills plan planning please points positions
    post-op postop posture practice prepare preparing prescriptions prevention procedure program
    progress protein pump pumps putting questions quick reach ready reasons recipe recipes
    recommend recommendations recommended recover recovering recovery regular relax relief
    remember reminder reminders removal repair replacement rest restart restarting resting
    resume resuming return returning ride rides right routine safe safely safety schedule school
    seat self-care set sex shopping shoulder shower showering showers showing side sign signs
    skin sleep sleeping sling slowly smoking snack snacks someone soon sores special spirometer
    stair stairs staples start starting stay steady step steps stitches stockings stomach stool
    strength stretches stretching strong summary supplies support surgeon surgery surgical
    swelling take taking tape team that the their therapy these they things this three throat
    through time times tips to today together tomorrow tonight top topics toward transportation
    travel treatment try two under up upcoming urinate urinating us use useful using vaccines
    visit visits vitamins walk walker walking warm wash washing water we wear wearing week
    weekly weeks well wellness what when where which while who why will with work working worth
    wound wounds yogurt you your yourself
    """.split()
)
_SAYS_NO = re.compile(
    r"\b(?:\w+n't|not|no|none|nothing|never|without|avoid\w*|stop\w*|quit\w*|skip\w*|wait\w*"
    r"|delay\w*|postpon\w*|prohibit\w*|forbid\w*|ban(?:s|ned)?|refrain\w*|against|away|off|un(?!der|it)\w+)\b",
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
    r"[\W\d]*$|[(\d]|.*\b(?:is|are|was|were|will|you|we|they|it|ok|okay)\b", re.IGNORECASE
)
_COMMAND_OR_ACTIVITY = re.compile(
    rf"(?:any\s+|heavy\s+|hot\s+|contact\s+|taking\s+|using\s+)*(?:{ACTIVITIES}|drive|lift|carry"
    r"|bathe|swim|soak|climb|kneel|squat|bend|twist|reach|push|pull|run|jog|bike|bicycle|golf|smoke"
    r"|vape|fly|sit|stand|cross|return|go|take|use|put|apply|remove|play|have|sleep|lie|eat|drink"
    r"|shower|wash|travel|work|mow|vacuum|garden|strain|scrub|touch|pick|aspirin|ibuprofen|sports"
    r"|saunas?|ladders?|lotions?|creams?|heating|heat|housework|gardening|yard|weights)\b",
    re.IGNORECASE,
)

_NAMES_A_GROUP = re.compile(
    r"(?:activit(?:y|ies)|exercises?|movements?|sports)\s+\w", re.IGNORECASE
)
_ENDS_WITH_AN_ACTIVITY = re.compile(rf"\b(?!activit|exercise|food){ACTIVITIES}\W*$", re.IGNORECASE)


def side_of_items_below(heading: str) -> Optional[Side]:
    """Do or don't, if the heading says so itself: "First 2 weeks: Do not:", "Today you may:"."""
    nearest = _nearest(heading)
    if introduces_donts(nearest):
        return Side.dont
    return side_of_heading(nearest) or (Side.do if _ALLOWS.fullmatch(nearest) else None)


def could_be_a_heading(text: str) -> bool:
    if text.endswith(":"):
        return True
    is_short = len(text.split()) <= _MAX_WORDS and not _ENDS_A_SENTENCE.search(text)
    is_an_item = names_an_activity(text) and not _NAMES_A_GROUP.match(text)
    return is_short and not (is_an_item or is_surely_good(text))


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
    words = re.findall(r"[a-z]+(?:-[a-z]+)*(?:'t)?", re.sub(r"'(?!t\b)\w+", "", heading.lower()))
    return bool(
        _HARMLESS_WORDS.issuperset(words)
        or _ONLY_A_TIME.fullmatch(heading)
        or _HAS_A_PURPOSE.match(heading)
        or _REASSURES.match(heading)
        or (is_surely_good(heading) and not says_no(heading))
        or (_NAMES_A_MOMENT.match(heading) and not says_no(heading))
        or _LISTS_SIGNS.match(heading)
        or names_warnings(heading)
    )


def may_be_banned(item: str, heading: str) -> bool:
    """Whether "Drive" could be what not to do, below a heading that is unclear."""
    if _is_clear_anyway(item, heading) or not any(map(str.isalnum, item)):
        return False
    if says_no(heading):
        return True
    return not (is_surely_good(item) or _STATES_SOMETHING.match(item))


def says_no(heading: str) -> bool:
    return _SAYS_NO.search(straight_quotes(heading)) is not None


def _is_clear_anyway(item: str, heading: str) -> bool:
    """ "No driving", "✗ Drive" and "Activity restrictions: driving" can only be don'ts."""
    has_its_own_side = speaks_for_itself(item) or has_a_cross(item) or has_a_null_sign(item)
    read_together = read_through_introduction(f"{heading.rstrip(' :')}: {item}")
    return has_its_own_side or read_together.startswith("do not ")


def names_an_activity(item: str) -> bool:
    is_one = _COMMAND_OR_ACTIVITY.match(item) or _ENDS_WITH_AN_ACTIVITY.search(item)
    return is_one is not None and not is_surely_good(item)


def is_surely_good(item: str) -> bool:
    return _SURELY_GOOD.match(item) is not None


def unclear_heading_of(text: str) -> Optional[str]:
    """ "Common mistakes" above "Drive" and "Swim", or in "Common mistakes: drive"."""
    heading, *items = text.split("\n")
    if items and could_be_a_heading(heading) and is_unclear(heading):
        has_one = any(may_be_banned(item, heading) for item in items)
        return heading.rstrip(" :") if has_one else None
    *headings, item = heading.split(": ")
    unclear = next(filter(is_unclear, headings), None)
    if items or unclear is None or _is_clear_anyway(item, unclear):
        return None
    could_be_a_dont = names_an_activity(item) and may_be_banned(item, unclear)
    return unclear if says_no(unclear) or could_be_a_dont else None
