"""Activities that patients are often told not to do yet, such as "Driving" and "Lift a child".

No list has every heading that bans them: "For your safety", "While taking opioids", "In good time".
So they need a heading that clearly allows them, and below any other one they are a problem.
"""

from __future__ import annotations

import re

from core.wording import straight_quotes

_SPORTS = (
    r"(?:sports?|gym|golf|tennis|pickleball|bowling|soccer|football(?!\s+hold)|basketball|baseball|softball"
    r"|hockey|volleyball|skiing|skating|surfing|boating|hiking|hunting|fishing|danc(?:e|ing)|yoga"
    r"|pilates|aerobics|zumba|crossfit|weights|weight\s*lifting|trampolines?|horseback|cycling"
    r"|(?:motor)?bik(?:es?|ing)|bicycles?|bicycling|motorcycles?|treadmill|run(?:ning)?(?!\s+(?:a|an|the|cool|warm|water)\b)|jog(?:ging)?"
    r"|swim(?:ming)?|scuba|diving|martial\s+arts|wrestling|gymnastics)"
)
_CHORES = (
    r"(?:mow(?:ing)?|rak(?:e|ing)|shovel(?:ing)?|vacuum(?:ing)?|garden(?:ing)?|digging|yard\s*work"
    r"|chores|lawn|ladders?|power\s+tools|machinery|mopping|scrubbing)"
)
_WATER = (
    r"(?:(?:hot\s+)?tubs?|tub\s+baths?|baths?|bathing|bathtubs?|pools?|lakes?|ocean|saunas?"
    r"|jacuzzis?)"
)
_HABITS = (
    r"(?:sex(?:ual)?|intercourse|alcohol|beer|wine|liquor|cigarettes?|smok(?:e|ing)|vap(?:e|ing)"
    r"|tobacco|nicotine|marijuana|cannabis|contact\s+lens(?:es)?|eye\s+makeup|makeup|tampons?"
    r"|douch(?:e|es|ing))"
)
_PART_OF_THE_BODY = (
    r"(?:arms?|legs?|heads?|knees?|foot|feet|heels?|hips?|hands?|toes?|chin|shoulders?|elbows?"
    r"|eyelids?|lids?|bottom|buttocks|tongue)"
)
_EFFORTS = (
    r"(?:driv(?:e|ing)(?!\s+you\b)|fly(?:ing)?|climb(?:ing)?|kneel(?:ing)?|twist(?:ing)?"
    r"|strain(?:ing)?|heavy|strenuous"
    rf"|(?:lift|carry)(?:ing)?(?!\s+(?:(?:your|the|one|both|each)\s+)?(?:\w+\s+)?{_PART_OF_THE_BODY}\b))"
)
_ACTIVITY = rf"(?:{_SPORTS}|{_CHORES}|{_WATER}|{_HABITS}|{_EFFORTS})"
_BEFORE_IT = (
    r"(?:(?:any|all|hot|long|contact|high-impact|using|use|taking|take|playing|play|riding|ride"
    r"|having|have|wearing|wear|drinking|drink|going|go|getting|get|returning|return|back|soaking|soak|sitting"
    r"|sit|working|work|on|in|to|the|a|an|your|with)\s+)*"
)
_MAX_WORDS = 7
_SAYS_WHEN_OR_HOW = (
    r"(?:after|once|when|until|unless|if|for|starting|week|month|day"
    r"|slowly|gently|safely|carefully)"
)
_NAMES_ONE = re.compile(
    rf"\W*{_BEFORE_IT}{_ACTIVITY}\b(?!.*(?::\s|\b{_SAYS_WHEN_OR_HOW}\b))", re.IGNORECASE
)
_SETS_A_GOAL = re.compile(r"\b(?:goals?|milestones?)\b", re.IGNORECASE)


def is_often_banned(item: str) -> bool:
    """ "Driving" and "Go to the gym", unlike "Drive after 2 weeks" and "Lift your arm"."""
    is_bare = len(item.split()) <= _MAX_WORDS
    return is_bare and _NAMES_ONE.match(straight_quotes(item)) is not None


def sets_a_goal(heading: str) -> bool:
    return _SETS_A_GOAL.search(heading) is not None
