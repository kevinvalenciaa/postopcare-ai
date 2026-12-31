"""Whether a "Yes" to a question of a form surely allows what it asks about.

"Yes" to "Driving" or "May I drive" does, and "Yes" to "Too soon for driving" bans it. No list has
every way to ban something, so a question with any unknown word isn't clear.
"""

from __future__ import annotations

import re

from core.avoid_rule import is_avoid_line
from core.harmless_words import has_only_harmless_words
from core.introductions import introduces_donts
from core.list_headings import hints_at_a_limit, is_unclear
from core.often_banned import ACTIVITY
from core.wording import straight_quotes

_BANS = re.compile(
    r"\b(?:no|not|cannot|never|avoid|stop|skip|delay|postpone|wait|hold|refrain|without|unsafe"
    r"|off.limits|off\s+(?:work|school)|fasting|free|prohibit\w*|forbid\w*|ban(?:ned)?|restrict\w*"
    r"|limit\w*|precaution\w*)\b|n['’]t\b",
    re.IGNORECASE,
)
_OK = r"\b(?:ok|okay|safe|fine|allowed|permitted|cleared|ready)\b"
_NAMES_WHAT_IS_OK = re.compile(_OK, re.IGNORECASE)
_ASKS_IF_OK = re.compile(  # "OK to", "May I", and "Is" with "allowed" at the end
    rf"^\W*(?:is|are)\s+(?=.*{_OK}\W*$)|{_OK}(?:\s+now)?\W*$"
    rf"|^\W*(?:(?:is\s+it|it\s+is|it's)\s+)?(?:{_OK}\s+(?:to|for|with)"
    r"|(?:can|may)(?:\s+(?:i|you|we))?|(?:i|you)\s+(?:can|may))(?:\s+now)?\s",
    re.IGNORECASE,
)
_WHAT_IT_ASKS_ABOUT = re.compile(
    rf"\b(?:{ACTIVITY}|(?:play|rid(?:e|ing)|using|sitting|chewing|rubbing|resum(?:e|ing)|restart"
    r"|hot|contact|heavy)(?=\s)|housework|(?:go(?:ing)?\s+|return(?:ing)?\s+|back\s+)*(?:to\s+)?work"
    r"|weight[\s-]bearing|bear(?:\s+(?:full|partial))?\s+weight|(?:more\s+than|over)(?=\s+\d)|pounds"
    r"|trucks?|blood\s+thinners?|heat|caffeine|straws?)\b",
    re.IGNORECASE,
)


def asks_if_it_is_ok(question: str) -> bool:
    """ "Driving" and "May I drive", unlike "Avoid driving" and "Too soon for driving"."""
    about = _WHAT_IT_ASKS_ABOUT.sub(" ", _ASKS_IF_OK.sub(" ", straight_quotes(question)))
    return has_only_harmless_words(about) and not _bans_something(question)


def may_turn_answers(heading: str) -> bool:
    """ "Restrictions:" and "Problem activities", where "Yes" can mean that something is banned."""
    is_unknown = is_unclear(heading) and not _NAMES_WHAT_IS_OK.search(heading)
    is_above_a_list = heading.rstrip().endswith(":")
    return _bans_something(heading) or hints_at_a_limit(heading) or (is_above_a_list and is_unknown)


def _bans_something(text: str) -> bool:
    return _BANS.search(text) is not None or introduces_donts(text) or is_avoid_line(text)
