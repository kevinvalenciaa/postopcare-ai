"""Whether a text names something that is wrong: a symptom, or a cast, a drain or a cut that isn't
as it should be. "A tight cast" and "the drain leaks", unlike "loose clothes" and "a dry splint"."""

from __future__ import annotations

import re

from core.one_rule import SYMPTOM
from core.opening_hours import without_opening_hours

_THING = (
    r"(?:casts?|splints?|braces?|slings?|boots?|bandages?|dressings?|gauze|wraps?|drains?|tub(?:e|ing)"
    r"|catheters?|bulbs?|pumps?|ports?|stents?|stitch(?:es)?|staples?|sutures?|pins?|wires?|screws?"
    r"|glue|strips?|cuts?|wounds?|incisions?|scars?|skin|toes?|foot|feet|legs?|cal(?:f|ves)|ankles?"
    r"|knees?|hands?|fingers?|arms?|eyes?|lips?|belly|nose)"
)
_BAD = (
    r"(?:tight|loose|wet|soggy|soaked|cold|blue|pale|white|gr[ae]y|purple|black|yellow|red|hot|hard"
    r"|numb|sore|swollen|stuck|bent|crooked|open|smelly|itchy|dirty|weak|stiff|painful|bloody"
    r"|infected|worse)"
)
_IS_BAD = (
    rf"(?:{_BAD} {_THING}|(?:feels?|gets?|is|are|too|turns?|go(?:es)?|looks?|seems?|becomes?|stays?)"
    rf" (?:\w+ )?{_BAD})"
)
_GOES_WRONG = (
    r"(?:slip(?:s|ped)|leak(?:s|y|ing|ed)?|crack(?:s|ed)|breaks|broken?|clog(?:s|ged)?|block(?:s|ed)"
    r"|kink(?:s|ed)?|split(?:s| open)|bursts?|torn|gap(?:es?|ing)|ooz(?:es?|ing)|smells?|smelly"
    r"|pokes|(?:start(?:s|ing)? to|will|may) (?:rub|crack|leak|slip|split)|f[ae]lls? (?:off|out|apart|down)|swells?|swollen"
    r"|c[ao]mes? (?:off|out|loose|undone|apart|open)|pops? (?:out|off|open)|blisters?|hives"
    r"|stop(?:s|ped)? (?:working|draining)|hurts?|burns?(?! \d)|stings?|itch(?:es|y)?|throbs?|faint(?:s|ed)?"
    r"|gives? (?:way|out)|buckl(?:es?|ing)"
    r"|dizzy|side effects?|reactions?|problems?|falls"
    r"|(?:won't|will not|doesn't|does not|has not|hasn't|can't|cannot|not) (?:\w+ )?(?:stop|heal"
    r"|work|drain|close|bend|straighten|worn off|pee|sleep|walk|move|bear weight|put weight|stand))"
)
# "Do not try to fix a slipped splint yourself": nobody mends what is as it should be.
_IS_NOT_TO_BE_MENDED = (
    r"(?:do not|don't|never) (?:try to |attempt to )?(?:fix|repair|mend|re-?attach|unclog|reinsert"
    r"|tighten|(?:put|push|tape|glue) (?:\w+ ){1,4}back)"
)
_SOMETHING_WRONG = re.compile(
    rf"\b(?:(?:{SYMPTOM}|{_GOES_WRONG})\b(?! (?:medic\w+|pills?|pump|patch|drops|relie\w+"
    rf"|thinners?|pressure|sugar|tests?|draw|work|control|scale|diary|log))|{_IS_BAD}\b|{_IS_NOT_TO_BE_MENDED}\b)",
    re.IGNORECASE,
)


def names_something_wrong(text: str) -> bool:
    return _SOMETHING_WRONG.search(without_opening_hours(text)) is not None
