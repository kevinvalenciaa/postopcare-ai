"""Tell whether a heading limits what is below it: to a time, to a condition or to some people.

"Take a bath" below "Second week" is wrong on the first day, and "Do the driving" below "For your
family" isn't for the patient. A heading is surely no limit only if all of its words are known, and
none of them limits anything. Any other one may be a limit, as "Open repair" is.
"""

from __future__ import annotations

import re
from functools import lru_cache

from core.cases import is_surely_advice_for_a_case
from core.commands import starts_with_a_command
from core.harmless_words import AN_OPERATION
from core.heading_words import ASKS_FOR_HELP
from core.headings import without_topics
from core.list_headings import (
    could_be_a_heading,
    could_be_an_item,
    is_unclear,
    points_below,
    side_of_items_below,
)
from core.page_details import is_a_name
from core.quantities import ORDINAL_WORD, Measure, quantities, vague_lengths
from core.sides import Side
from core.warning_headings import names_warnings
from core.wording import donts, straight_quotes

_ONE_KIND = (
    r"(?:laparoscopic|open|robotic|anterior|posterior|upper|lower|left|right|partial|total"
    r"|emergency)"
)
# "Recovery after surgery" is all of it, and "When to call us" asks for a time.
_LIMITS_NOTHING = re.compile(
    rf"\bafter\s+(?:(?!{_ONE_KIND}\b)[\w'-]+\s+){{0,3}}?{AN_OPERATION}"
    r"|\bwhen\s+(?:to|can|should|will|may|do|does|is|are)\b"
    r"|\b(?:at|from)\s+home\b|\b(?:day[\s-]to[\s-]day|early\s+signs?|ankle\s+pumps)\b"
    r"|\b(?:first|next)(?=\s+(?:steps?|visits?|appointments?|check-?ups?|aid)\b)"
    r"|\b(?:information|instructions|advice|guide|tips|care)\s+for\s+(?:(?:all|our)\s+)?patients$"
    r"|\b(?:every|each)\s+day\b|\bpartners?\s+in\b|\bnext\W*$",
    re.IGNORECASE,
)
_A_TIME = (
    r"(?:today|tonight|tomorrow|mornings?|afternoons?|evenings?|nights?|overnight|noon|midnight"
    r"|bedtime|days?|weeks?|weekends?|months?|years?|phases?|stages?"
    r"|early|late|later|first|next|final|halfway"
    r"|before|after|until|till|during|while|once|since|upon|prior\s+to|by\s+the\s+end)"
)
_A_CONDITION = (
    r"(?:if|unless|when|whenever|only|except|provided|depending|as\s+needed|in\s+case|in\s+the\s+event"
    r"|should\s+(?:you|your|the|an?)|diabet\w+|asthma\w*|pregnan\w+|breastfeeding|pacemakers?)"
)
_PEOPLE = (
    r"(?:famil(?:y|ies)|friends?|helpers?|caregivers?|carers?|spouses?|partners?|husbands?|wives|wife"
    r"|roommates?|drivers?|parents?|mothers?|fathers?|moms?|dads?|child|children|kids?|teens?"
    r"|teenagers?|adults?|women|men|seniors?|smokers?|patients|people|persons?|anyone|everyone|those"
    r"|athletes?|runners?|workers?|veterans?|recipients?|residents?|guardians?|users?|employers?"
    r"|visitors?)"
)
# "Constipation" and "Staples": what is below them is only for those who have some.
_WHAT_SOME_HAVE = (
    r"(?:constipation|diarrhea|gas|nausea|vomiting|cough|dizzy|itching"
    r"|cramps?|spasms?|numbness|dizziness|hiccups|drains?|catheters?|casts?|splints?|braces?|slings?"
    r"|staples|stitches|sutures|steri-strips|glue|grafts?|flaps?|stents?|implants?|\w*ostomy|stoma"
    r"|tubes?|pumps?|vac|packing|shields?|boots?|crutches|walkers?|wheelchairs?|oxygen|nerve\s+blocks?"
    r"|insulin|blood\s+thinners?|opioids?|narcotics|in\s+place"
    rf"|{_ONE_KIND}\s+(?:\w+\s+){{0,2}}?"
    r"(?:approach|surgery|repair|replacement|fusion|side))"
)
_SOMEBODY_ELSE = (
    r"(?:(?:for|to)\s+(?:your|the|our|an?)\s+(?:\w+\s+){0,2}?"
    r"(?:nurse|therapist|doctor|dentist|surgeon|pharmacist|\w+ologist|school|teacher)s?"
    r"|(?:school|clinic|home\s+health)\s+nurses?)"
)
_A_VISIT = (
    r"(?:(?:(?:at|to|for|by|about)\s+(?:(?:your|the|each|every|our|next|first|follow-?up)\s+){1,3}"
    rf"|(?!first\b)(?:{ORDINAL_WORD}|\d+(?:nd|rd|th))\s+)(?:visits?|appointments?|check-?ups?)"
    r"|questions?\s+(?:to|for))"
)
_NAMES_ONLY_SOME = re.compile(rf"\W*{_WHAT_SOME_HAVE}\W*", re.IGNORECASE)
_NAMES_A_LIMIT = re.compile(
    rf"\b(?:{_A_TIME}|{_A_CONDITION}|{_WHAT_SOME_HAVE}|{_PEOPLE}|{_SOMEBODY_ELSE}|{_A_VISIT})\b",
    re.IGNORECASE,
)
# "On crutches", "With a drain" and "For pain", unlike "For your comfort"
_STARTS_WITH_A_LIMIT = re.compile(
    rf"\W*(?:(?:the|your|our|my)\s+)?(?:{_A_TIME}|{_A_CONDITION}"
    r"|(?:in|on|at|by|as|with|without|within|from|between|around|because|every|each"
    r"|for(?!\s+(?:your|the)\b))\b(?!\s+(?:general|short|summary|brief)\b)"
    r"|(?:taking|using|wearing|having)\s+(?!(?:your|the|care|medicines?|medications?|pills)\b)\w+"
    rf"|(?:for|to)\s+(?:(?:your|the|our|an?|any|all)\s+)*{_PEOPLE}|{_SOMEBODY_ELSE}|{_PEOPLE})\b",
    re.IGNORECASE,
)
_AROUND_A_TIME = (
    rf"(?:an?|the|your|our|in|on|at|by|for|from|to|of|and|or|through|about|least|{ORDINAL_WORD}|\d+"
    rf"|{AN_OPERATION}|visits?|appointments?|check-?ups?|discharge|meals?|breakfast|lunch|dinner|bed)"
)
# "(?>" reads "first" once, though it is in both lists.
_ONLY_A_TIME = re.compile(rf"(?:\W*(?>(?:{_A_TIME}|{_AROUND_A_TIME})\b))*\W*", re.IGNORECASE)
_ONLY_A_CASE = re.compile(  # "Until your stitches are out", unlike "If needed take a pill"
    r"\W*(?:only\s+)?(?:after|before|during|until|till|while|when(?:ever)?|once|if|unless|in\s+case"
    r"|as\s+(?:soon|long)\s+as)\s+"
    r"(?:(?:an?|the|you|your|it|they|our|someone|there)\b[^,:;]*|[\w'’-]+)",
    re.IGNORECASE,
)
NAMES_BOTH_SIDES = re.compile(  # "Dos and don'ts", "What you can and can't do"
    r"\bdo['’]?s?\s*(?:and|&|/|\+)\s*don['’]?t['’]?s?\b"
    r"|\b(can|may|should)\s+(?:and|or)\s+(?:\1not|\1\s+not|(?:ca|should)n['’]t)\b",
    re.IGNORECASE,
)
_TELLS_SOMETHING = re.compile(  # "You may shower after 2 days", unlike "After 2 days you may"
    r"\b(?:you|it|they|we)\s+(?:may|can|should|must|will|need|are|is)\s+\w", re.IGNORECASE
)
_HANDS_IT_ON = re.compile(  # "Give this to your therapist"
    r"(?:bring|give|show|take)\s+(?:(?:this|these)\s+(?:\w+\s+)?)?to\b", re.IGNORECASE
)
_SOMEBODY = re.compile(rf"\b(?:{_SOMEBODY_ELSE}|{_PEOPLE})\b", re.IGNORECASE)
_NAMES_WHAT_IS_BELOW = re.compile(  # "Goals for your third month", unlike "Ice for 2 weeks"
    r"\W*(?:(?:the|your|our|my)\s+)?(?:\w+\s+)?"
    r"(?:goals?|milestones?|plans?|instructions|rules|schedule|things|to-?dos?|what)\b",
    re.IGNORECASE,
)
_ASKS_WHO_HAS_IT = re.compile(  # "Had an emergency C-section?", unlike "Have questions?"
    r"(?:had|have|having|taking|using|wearing|missed|(?:are|did|do)\s+you)\b"
    r"(?!.*\b(?:questions?|concerns?|problems?)\b)[^.!?]*\?$",
    re.IGNORECASE,
)
_TELLS_WHEN = re.compile(  # "While you are still in the hospital"
    r"(?:\w+\s+)?(?:after|before|while|when|once|until|if|unless)\s+(?:you|it|they)\b[^,]*",
    re.IGNORECASE,
)
_IS_NOT_FOR_ALL = re.compile(r"\bonly\b", re.IGNORECASE)  # "Right leg surgery only"
_NAMES_AN_OPERATION = re.compile(rf"\b{AN_OPERATION}", re.IGNORECASE)
_ASKS_FOR_HELP = re.compile(rf"\W*{ASKS_FOR_HELP}", re.IGNORECASE)
_A_DOCTOR = re.compile(r"\W*Dr\b", re.IGNORECASE)
_NAMES_A_DAY = re.compile(r"\b(?:today|tonight|tomorrow)\b", re.IGNORECASE)
_A_CLINIC = re.compile(
    r"\b(?:ortho\w*|institutes?|cent(?:er|re)|clinics?|hospitals?|health|healthcare|medical|surgical"
    r"|surgeons|surgery|associates|group|team|partners|physicians|spine|sports?|joint)\b",
    re.IGNORECASE,
)


def may_limit_its_rows(heading: str) -> bool:
    """Whether a heading isn't surely about everyone, from the first day on."""
    if names_a_limit(heading):
        return True
    has_unknown_words = is_unclear(without_topics(heading))
    is_harmless = NAMES_BOTH_SIDES.search(heading) or names_a_clinic(heading)
    return has_unknown_words and is_unclear(heading) and not is_harmless


def reads_as_a_heading(text: str) -> bool:
    """ "Exercises for week 2" and "Take these for a week", unlike "Drive after 2 weeks"."""
    if _HANDS_IT_ON.match(text) or _ASKS_WHO_HAS_IT.match(text):
        return True
    return could_be_a_heading(text) and not _is_advice(text)


def _is_advice(text: str) -> bool:
    if is_surely_advice_for_a_case(text):
        return True
    if text.endswith(":") or points_below(text) or _is_only_a_case(text):
        return False
    tells_something = _TELLS_SOMETHING.search(text) is not None or bool(donts(text))
    return tells_something or starts_with_a_command(text) or _is_an_item(text)


def _is_only_a_case(text: str) -> bool:
    """ "While you are at the hospital", unlike "Once you are home you may shower"."""
    tells_one_thing = len(_TELLS_SOMETHING.findall(text)) <= 1
    return _TELLS_WHEN.fullmatch(text) is not None and tells_one_thing and not donts(text)


def _is_an_item(text: str) -> bool:
    """ "Swimming" and "After 2 days, shower", unlike "Before driving" and "First shower"."""
    is_about_a_case = starts_with_a_limit(text) and not names_a_time(text)
    return could_be_an_item(text) and not is_about_a_case


@lru_cache(maxsize=4096)
def names_a_limit(heading: str) -> bool:
    """ "Goals for your third month", "With a drain" and "Questions to ask at your visit"."""
    if _has_a_rule_of_its_own(heading):
        return False
    rest = _without_harmless_parts(heading)
    return names_a_time(heading) or bool(
        _NAMES_A_LIMIT.search(rest)
        or _STARTS_WITH_A_LIMIT.match(rest)
        or _ASKS_WHO_HAS_IT.match(rest)
    )


def starts_with_a_limit(heading: str) -> bool:
    """ "After your first visit" and "Parents", unlike "Caring for your child"."""
    starts = _STARTS_WITH_A_LIMIT.match(_without_harmless_parts(heading)) is not None
    return starts or names_a_time(heading)


def says_only_when(heading: str) -> bool:
    """ "Second week" and "If you live alone", unlike "If it hurts, rest" and "10 days of ice"."""
    return _ONLY_A_CASE.fullmatch(heading) is not None or _is_only_a_time(heading)


def _is_only_a_time(heading: str) -> bool:
    times = [amount for amount in quantities(heading) if amount.measure is Measure.time]
    around = heading
    for time in reversed(times):
        around = around[: time.start] + around[time.end :]
    return starts_with_a_limit(heading) and _ONLY_A_TIME.fullmatch(around) is not None


def names_what_is_below(heading: str) -> bool:
    """ "Goals for your third month" and "Give this to your dentist", even as one of the items.

    "Bring this to your next visit" is an item itself.
    """
    is_for_somebody = _HANDS_IT_ON.match(heading) and _SOMEBODY.search(heading)
    is_a_part = _NAMES_WHAT_IS_BELOW.match(heading) and names_a_limit(heading)
    return bool(is_for_somebody or is_a_part)


def names_only_some(heading: str) -> bool:
    """ "Constipation" and "Open repair"."""
    return _NAMES_ONLY_SOME.fullmatch(heading) is not None


def names_a_time(heading: str) -> bool:
    times = (amount for amount in quantities(heading) if amount.measure is Measure.time)
    return any(not time.is_rate for time in times) or bool(vague_lengths(heading))


def is_only_right_today(text: str) -> bool:
    """ "TODAY" and "Rest tonight", which a patient may read on any day."""
    return _NAMES_A_DAY.search(text) is not None


def names_the_operation(title: str) -> bool:
    """ "Caring for your child after tonsil surgery", unlike "Week 2 after surgery"."""
    is_for_some = _IS_NOT_FOR_ALL.search(title) or _ASKS_WHO_HAS_IT.match(title)
    is_a_title = not (starts_with_a_limit(title) or is_for_some)
    return is_a_title and _NAMES_AN_OPERATION.search(title) is not None


def asks_for_help(text: str) -> bool:
    """ "Call 911 if:" and "Warning signs". What is below them counts at any time."""
    return _ASKS_FOR_HELP.match(text) is not None or names_warnings(text)


def _has_a_rule_of_its_own(heading: str) -> bool:
    """ "Do not:" and "Call 911 if:" have checks of their own."""
    return asks_for_help(heading) or side_of_items_below(heading) is Side.dont


def _without_harmless_parts(heading: str) -> str:
    return _LIMITS_NOTHING.sub("", " ".join(straight_quotes(heading).split())).strip()


def names_a_clinic(heading: str) -> bool:
    """ "Harbor Joint Institute" and "Dr. Osei and team", unlike "Open surgical repair"."""
    is_a_clinic = is_a_name(heading) and _A_CLINIC.search(heading) is not None
    return is_a_clinic or _A_DOCTOR.match(heading) is not None
