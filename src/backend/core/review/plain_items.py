"""List items that only name an activity, a food or a medicine: "Driving", "Lift a child", "Chips".

"Reduce salt", "Stairs with help" and "Swim, rarely" say more than that. They would turn into their
opposite below the wrong heading, and no list has every word that does this. So an item counts only
if all of its words are known here.
"""

from __future__ import annotations

import re

from core.headings import ACTIVITIES
from core.often_banned import ACTIVITY as OFTEN_BANNED
from core.quantities import NUMBER
from core.review.item_words import ITEM_NAMES, WORDS_BESIDE_THEM

_FOODS = (
    r"(?:(?:spicy|fried|fatty|greasy|crunchy|hard|acidic|hot|cold|raw|salty|sugary|carbonated"
    r"|caffeinated|energy)\s+(?:foods?|drinks?|snacks?)|straws?|chips|nuts|popcorn|caffeine|coffee"
    r"|sodas?|dairy|citrus)"
)
_NAMED = (
    rf"(?:{ACTIVITIES}|{OFTEN_BANNED}|{_FOODS}|{ITEM_NAMES}"
    r"|bend(?:ing)?\s+over|squat(?:s|ting)?|walks?|biking|aspirin|ibuprofen|naproxen"
    r"|lotions?|creams?|heating\s+pads?)"
)
_DESCRIBED = (
    r"(?:any|a|an|the|your|light|heavy|heavier|strenuous|vigorous|intense|hard|hot|contact"
    r"|high-impact|short|air)"
)
_WITH_IT = (
    rf"(?:{WORDS_BESIDE_THEM}|blow(?:ing)?\s+up|take\s+out|taking\s+out"
    r"|child(?:ren)?|bab(?:y|ies)|kids?|pets?|groceries|laundry|luggage|furniture|objects?|things"
    r"|items|cars?|trucks?|bikes?|lawn|floors?|legs?|knees?|waist|overhead|class(?:es)?"
    r"|use|using|take|taking|play|playing|ride|riding|have|having|go|going|soak|soaking)"
)
_JOINED = r"(?:and|or|in|on|to|at|of)"
# These can only be about what not to do.
_LIMIT = (
    rf"(?:(?:(?:more|heavier|greater)\s+than|over|above)\s+{NUMBER}\s*(?:lbs?|pounds?)"
    rf"|for\s+(?:the\s+)?(?:(?:first|next)\s+)?{NUMBER}\s+(?:days?|weeks?|months?))"
)
_WORD = rf"(?:{_LIMIT}|{_NAMED}|{_DESCRIBED}|{_WITH_IT}|{_JOINED})\b"
# "Heavy" is in two of the lists, and reading it as each takes twice as long with every "heavy/".
# "(?>" keeps the first way that leads to another known word: "take out" if "take" doesn't.
_WORD_BEFORE_ANOTHER = rf"(?>{_WORD}[\s,/]*(?={_WORD}|\Z))"
_ONLY_KNOWN_WORDS = re.compile(
    rf"(?!{_JOINED}\b|{_LIMIT}){_WORD_BEFORE_ANOTHER}+(?<!\w\s)", re.IGNORECASE
)
_ENDS_OPEN = re.compile(rf"\b(?:{_JOINED}|{_DESCRIBED})\W*$", re.IGNORECASE)
_NAMES_ONE = re.compile(rf"\b{_NAMED}\b", re.IGNORECASE)
_HAS_A_LIMIT = re.compile(_LIMIT, re.IGNORECASE)
_MAX_WORDS = 8


def only_names_something(item: str) -> bool:
    if len(item.split()) > _MAX_WORDS:
        return False
    names_one = _NAMES_ONE.search(item) is not None
    is_known = _ONLY_KNOWN_WORDS.fullmatch(item.strip()) is not None
    return names_one and is_known and _ENDS_OPEN.search(item) is None


def limits_a_dont(item: str) -> bool:
    """ "Lifting more than 10 lb" and "Driving for 2 weeks"."""
    return _HAS_A_LIMIT.search(item) is not None
