"""Read an instruction without the heading in front of it: "LIFTING: Nothing over 10 lb".

Here, only words that name a topic or a time are a heading. "Showers only: no baths" already says
what to do before its colon. See core/checks/labels.py for what a heading is about.
"""

from __future__ import annotations

import re

POLITE = r"(?:please|kindly)"
ACTIVITIES = (
    r"(?:driving|lifting|(?:tub\s+)?bath(?:s|ing)?|(?:hot\s+|bath)?tubs?|pools?|swimming|soaking"
    r"|shower(?:s|ing)?|work(?:ing)?|school|jobs?|activit(?:y|ies)|exercises?|exercising|sports?"
    r"|gym|running|jogging|walking|stairs|climbing|kneeling|squatting|bending|twisting|reaching"
    r"|pushing|pulling|gripping|housework|chores|yard\s+work|sex|intercourse|travel(?:ing)?"
    r"|flying|smoking|vaping|tobacco|nicotine|alcohol|drinking|eating|food)"
)
ACTIVITY_VERBS = (
    r"(?:drive|lift|carry|bathe|swim|soak|climb|kneel|squat|bend|twist|reach|push|pull|run|jog|bike"
    r"|bicycle|golf|smoke|vape|fly|sit|stand|cross|return|go|get|take|use|put|apply|remove|play|have"
    r"|sleep|lie|eat|drink|shower|exercise|wash|travel|work|mow|vacuum|garden|strain|scrub|touch"
    r"|pick|heat)"
)
_OTHER_TOPICS = (
    r"(?:diet|medicines?|medications?|meds|pills?|narcotics|opioids?|pain|wounds?|incisions?|cuts?"
    r"|dressings?|bandages?|stitches|staples|splint|cast|sling|brace|drain|skin|hygiene|care"
    r"|control|relief|safety|sleep(?:ing)?|positions?|ice|important|warning|caution"
    r"|(?:please\s+)?(?:note|remember)|reminder)"
)
_QUALIFIERS = r"(?:heavy|hard|strenuous|sexual|physical|home|your|the|to|of|returning|return)"
_BETWEEN_NAMES = r"(?:\s*[/&,+]\s*|\s+)(?:(?:and|or)\s+)?"
_WORD_BEFORE = rf"(?:{_QUALIFIERS}\s+)*"


def _made_of(names: str) -> str:
    name = rf"{_WORD_BEFORE}{names}\b"
    return rf"{name}(?:{_BETWEEN_NAMES}{name})*"


_UNIT = r"(?:hours?|hrs?|days?|nights?|weeks?|wks?|months?)"
_NUMBER = r"(?:\d+(?:st|nd|rd|th)?|one|two|three|four|five|six)"
_AROUND_A_TIME = (
    r"(?:first|second|third|next|the|your|at|least|about|on|of|from|to|through|until|after|and"
    r"|post-?op|home|surgery|operation|procedure|discharge|anesthesia|midnight|visit)"
)
# Any words about time, in any order: "24 hours after surgery", "DAYS 2 TO 10", "tonight".
TIME_WORDS = (
    rf"(?:(?:{_UNIT}|{_NUMBER}|{_AROUND_A_TIME}|today|tonight|tomorrow)\b\s*|[-–+&(),]\s*)+"
)
_TIME = rf"(?=[^:]*\b(?:{_UNIT}|today|tonight|tomorrow|home|surgery)\b){TIME_WORDS}"
_ENDS_A_HEADING = r"(?:\s*:\s*(?:[-*•]\s+)?|\s+[-–—]\s+)(?=\S)"
# With or without spaces, but not in "no-no" and "yes-no".
_ANY_DASH = r"\s?(?:--|[‒–—―]|(?<!\bno)(?<!\byes)[-‐‑−])\s?"
DASH_BEFORE_A_DONT = (
    rf"{_ANY_DASH}(?=(?:{POLITE},?\s+)?(?:do\s+not|don't|no|never|avoid|nothing)\b)"
)
# "Shower—do not bathe" can ask for the shower.
_MAY_ASK_FOR_IT = (
    r"(?:walking|shower|baths?\b|exercis|work|school|travel|eating|drinking|food|ice|sleep)"
)

_ANY_TOPIC = _made_of(rf"(?:{ACTIVITIES}|{_OTHER_TOPICS})")
_ONLY_NAMES_IT = _made_of(rf"(?!{_MAY_ASK_FOR_IT})(?:{ACTIVITIES}|{_OTHER_TOPICS})")
_BEFORE_A_DONT = rf"(?:{_ONLY_NAMES_IT}|{_TIME}){DASH_BEFORE_A_DONT}"
_TOPICS_OR_TIME = rf"(?:{_ANY_TOPIC}|{_TIME})"
_HEADINGS = re.compile(
    rf"^(?:{_TOPICS_OR_TIME}{_ENDS_A_HEADING}|{_BEFORE_A_DONT})+", re.IGNORECASE
)
# "(?>" keeps a heading once it is read. Trying each way to divide "days - days - days" takes
# twice as long with every dash. In ": - - home", the first dash is no bullet.
_ENDS_BEFORE_ANOTHER = r"(?:\s*:\s*(?:[*•]\s+|-\s+(?![-–—]\s))?|\s+[-–—]\s+)(?=\S)"
_HEADING_IN_FRONT = rf"(?>{_TOPICS_OR_TIME}{_ENDS_BEFORE_ANOTHER}|{_BEFORE_A_DONT})"
# "Driving: not for 2 weeks" and "SMOKING: Don't" ban what the heading names.
_BANS_ITS_HEADING = re.compile(
    rf"^{_HEADING_IN_FRONT}*?(?P<activity>{_made_of(ACTIVITIES)})(?:{_ENDS_A_HEADING}|{_ANY_DASH})"
    r"(?:not|none|no|avoid|never|don't|do\s+not)"
    r"(?=\W*$|\s+(?:for|x|until|before|during|while|yet|allowed|permitted|recommended|safe)\b)",
    re.IGNORECASE,
)
_ONLY_A_TOPIC = re.compile(_ANY_TOPIC, re.IGNORECASE)
_TOPIC = re.compile(rf"\b(?:{ACTIVITIES}|{_OTHER_TOPICS})\b", re.IGNORECASE)


def read_without_heading(sentence: str) -> str:
    """ "DAYS 2 TO 10: No driving" as "No driving", and "Driving: not yet" as "no Driving yet"."""
    return _HEADINGS.sub("", _BANS_ITS_HEADING.sub(r"no \g<activity>", sentence))


def without_topics(heading: str) -> str:
    """ "Caring for your" from "Caring for your cuts"."""
    return _TOPIC.sub("", heading)


def is_heading(sentence: str) -> bool:
    """Whether a sentence is only a heading, as the first one in "LIFTING. Nothing over 10 lb."."""
    return sentence.isupper() and _ONLY_A_TOPIC.fullmatch(sentence.rstrip(" .")) is not None
