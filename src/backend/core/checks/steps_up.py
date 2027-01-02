"""Tell whether a later permission surely allows more than the one before it.

"You may drive short distances" and then "You may drive" is a step up. "You may drive" and then
"You can get back to driving" gives two starts for one thing. A step up drops a limit or allows the
rest, and says nothing else. No list has all the ways to allow less, so any other new word counts
as one: "You may drive on local roads instead of highways".
"""

from __future__ import annotations

import re

from core.headings import ACTIVITIES, ACTIVITY_VERBS
from core.wording import word_stems

_CAN_BE_LIGHT = (
    r"(?:(?:desk|office|house(?:hold)?|kitchen|yard|hand|daily|physical)\s+)?"
    rf"(?:{ACTIVITIES}|duty|duties|tasks?|cleaning|cooking|gardening|cycling|biking|yoga|weights?"
    r"|objects?|things?|items?|loads?|bags?|groceries)"
)
_AID = (
    r"(?:help|walker|crutch(?:es)?|cane|brace|boot|sling|chair|stool|bench|(?:hand)?rail(?:ing)?"
    r"|someone|friend|adult)"
)
# What can limit one permission and not the next: "short distances", "part-time", "with a walker".
_LIMITS = {
    "distance": re.compile(
        r"\b(?:short(?!\s+(?:while|time))|local(?:ly)?|nearby|one\s+flight"
        r"|(?:near|close\s+to)\s+(?:your\s+)?home|a\s+few\s+(?:blocks|miles|steps|stairs)"
        r"|around\s+(?:town|the\s+(?:block|house|neighborhood)))\b",
        re.IGNORECASE,
    ),
    "weight": re.compile(
        rf"\blight(?:er)?\s+{_CAN_BE_LIGHT}\b|\b(?:lift|carry)\s+(?:\w+\s+)?light\b"
        r"|\blightly\b",
        re.IGNORECASE,
    ),
    "time": re.compile(
        r"\b(?:part[\s-]time|half[\s-](?:days?|time)|for\s+a\s+few\s+(?:minutes|hours)"
        r"|(?:minutes|hours)\s+(?:a|each|per)\s+day|(?:during|in)\s+the\s+day(?:time)?)\b",
        re.IGNORECASE,
    ),
    "place": re.compile(
        r"\b(?:(?:from|at)\s+home|indoors|at\s+(?:a|your)\s+desk|on\s+(?:flat|level)\s+ground)\b",
        re.IGNORECASE,
    ),
    "aid": re.compile(
        r"\b(?:sitting|seated|(?:with|on)\s+(?:(?:an?|the|your|some)\s+)?(?:(?!no\b)\w+\s+)?"
        rf"{_AID})\b(?!\s+off\b)",
        re.IGNORECASE,
    ),
}
# "Once you can walk with a cane" limits nothing after that.
_CONDITION = re.compile(
    r"\b(?:if|when|once|unless|until|after|before|as\s+(?:long|soon)\s+as)\b[^,.;]*", re.IGNORECASE
)
# "Except on highways" allows less.
_EXCEPTION = re.compile(
    r"\b(?:except|other\s+than|apart\s+from|not|no|avoid)\b[^,.;]*", re.IGNORECASE
)
_ALLOWS_THE_REST = re.compile(
    r"\b(?:long(?:er)?\s+(?:\w+\s+)?(?:distances?|trips?|drives?|flights?|rides?|walks?)|full[\s-]time"
    r"|full\s+days?|highways?|freeways?|without\s+(?:any\s+)?(?:help|someone))\b",
    re.IGNORECASE,
)
_SAYS_THAT_IT_BEGINS = word_stems(
    """
    you your you'll can may could be will is are it its it's ok okay fine safe allowed able free
    to do doing go going get take use using start begin resume return continue stop wear remove off
    back again also now then normal normally usual usually regular full fully completely freely
    anywhere alone standing a an the and of in on at for as any all anything everything thing job
    heavy heavier weight up most much about maximum
    """
)
# Some of these words can take something back in other places: "no highways" and "before noon".
_TAKES_NOTHING_BACK = re.compile(
    r"\bno\s+more\s+than\b|\bfor\s+good\b|\ball\s+day\b|\bany\s+distance\b"
    r"|\b(?:as|like)\s+before\b|\b(?:a|the|your)\s+car\b|\bwithout\s+(?:(?:an?|any|the|your)\s+)?"
    rf"(?:limits?|limitations?|restrictions?|{_AID})\b",
    re.IGNORECASE,
)
_TAKES_SOMETHING_BACK = re.compile(
    rf"(?:(?:just|only)\s+)?(?:not|never|only)\b|(?:no|avoid)\s+{_ALLOWS_THE_REST.pattern}",
    re.IGNORECASE,
)
_ANOTHER_ACTIVITY = re.compile(rf"\b(?:{ACTIVITIES}|{ACTIVITY_VERBS})\b", re.IGNORECASE)


def allows_more_than(earlier: str, later: str) -> bool:
    has_fewer_limits = _limits_in(later) < _limits_in(earlier)
    adds_the_rest = _allows_the_rest(later) and not _allows_the_rest(earlier)
    return (has_fewer_limits or adds_the_rest) and says_nothing_new(earlier, later)


def says_nothing_new(earlier: str, later: str) -> bool:
    """Whether a later permission has no word that could allow less, as in "only at night"."""
    words = _TAKES_NOTHING_BACK.sub("", later)
    if _allows_the_rest(later):
        words = _ALLOWS_THE_REST.sub("", words)
    return word_stems(words) <= word_stems(earlier) | _SAYS_THAT_IT_BEGINS


def only_takes_back_a_part(text: str) -> bool:
    """ "Not on highways", behind "You may drive, but". "No baths" is about something else."""
    takes_it_back = _TAKES_SOMETHING_BACK.match(text) is not None
    return takes_it_back and _ANOTHER_ACTIVITY.search(text) is None


def _limits_in(permission: str) -> set[str]:
    words = _CONDITION.sub("", permission)
    return {name for name, limit in _LIMITS.items() if limit.search(words)}


def _allows_the_rest(permission: str) -> bool:
    words = _EXCEPTION.sub("", _CONDITION.sub("", permission))
    return _ALLOWS_THE_REST.search(words) is not None
