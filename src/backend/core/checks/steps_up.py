"""Tell whether a later permission surely allows more than the one before it.

"You may drive short distances" and then "You may drive" is a step up. "You may drive" and then
"You can get back to driving" gives two starts for one thing. No list has all the words for the
same thing, so this looks for what limits only one of the two. Without that, nobody can tell.
"""

from __future__ import annotations

import re

from core.headings import ACTIVITIES

_CAN_BE_LIGHT = (
    r"(?:(?:desk|office|house(?:hold)?|kitchen|yard|hand|daily|physical)\s+)?"
    rf"(?:{ACTIVITIES}|duty|duties|tasks?|cleaning|cooking|gardening|cycling|biking|yoga|weights?"
    r"|objects?|things?|items?|loads?|bags?|groceries)"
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
        r"(?:help|walker|crutch(?:es)?|cane|brace|boot|sling|chair|stool|bench|(?:hand)?rail(?:ing)?"
        r"|someone|friend|adult))\b(?!\s+off\b)",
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


def allows_more_than(earlier: str, later: str) -> bool:
    has_fewer_limits = _limits_in(later) < _limits_in(earlier)
    return has_fewer_limits or (_allows_the_rest(later) and not _allows_the_rest(earlier))


def _limits_in(permission: str) -> set[str]:
    words = _CONDITION.sub("", permission)
    return {name for name, limit in _LIMITS.items() if limit.search(words)}


def _allows_the_rest(permission: str) -> bool:
    words = _EXCEPTION.sub("", _CONDITION.sub("", permission))
    return _ALLOWS_THE_REST.search(words) is not None
