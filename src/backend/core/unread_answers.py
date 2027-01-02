"""Find an activity with an answer that no rule can read, such as "Driving: maybe".

No list has every way to say "no", so an answer is fine only if it clearly allows something, says
when or how, or asks for a step. The clinician is asked about any other one.
"""

from __future__ import annotations

import re

from core.answers import may_start_later
from core.known_steps import opens_like_an_order
from core.quantities import NUMBER
from core.reasons import only_says_why
from core.unclear_times import may_have_to_wait
from core.wording import split_dont

_ACTIVITY_AND_ANSWER = re.compile(
    r"(?:.*:\s+)??(?:(?:can|may|should)\s+(?:i|we)\s+)?(?P<activity>[^:;?!(]*?[^\W\d])"
    r"(?:\s*[:?(]\s*|\s+[-–—]\s+|\s*(?:—|--)\s*)(?P<answer>[^:]*[^\W\d_][^:]*)",
    re.IGNORECASE,
)
# What a guide has below such a heading: "Activity: light" and "Exercise: heel slides"
_NAMES_A_GROUP = re.compile(r"\b(?:activit(?:y|ies)|exercises?|exercising)\b", re.IGNORECASE)
_IS_DOUBTFUL = re.compile(
    r"\?\W*$|\b(?:later|maybe|perhaps|not\s+(?:yet|(?:right\s+)?now|today))\b"
    r"|\b(?:against|bad|danger(?:ous)?|discouraged|harmful|risk(?:s|y)?|unsafe)\b"
    r"|^(?:until|till)\b",
    re.IGNORECASE,
)
_IS_SETTLED = (
    r"(?:yes|ok|okay|fine|sure|allowed|permitted|safe|go\s+ahead|no\s+(?:limits?|restrictions?)"
    r"|(?:please\s+)?(?:quit|stop))"
)
_SAYS_WHEN = (
    r"(?:after|as|before|from|if|in|on|once|start(?:s|ing)?|when(?:ever)?"
    r"|days?|weeks?|months?|nights?|today|tonight|tomorrow)"
)
_SAYS_HOW = (
    r"(?:\w+ly|brief|easy|first|gentle|less|light|limit(?:ed|s)?|little|low|max(?:imum)?|normal"
    r"|only|quick|regular|short|slow|some(?:body|one)?|usual|with(?:out)?"
    r"|(?:cool|lukewarm|warm)\s+water|need\s+a\s+ride)"
)
_LEAVES_IT_TO = r"(?:we|(?:your|the|our)\s+(?:clinic|doctor|nurse|office|surgeon|team|therapist))"
_IS_CLEAR = re.compile(
    rf"^{_IS_SETTLED}\b|\b(?:{_SAYS_WHEN}|{_SAYS_HOW}|{_LEAVES_IT_TO}|{NUMBER})\b", re.IGNORECASE
)


def has_an_unread_answer(sentence: str) -> bool:
    """ "Driving: maybe", unlike "Diet: regular", "Shower: after 2 days" and "Driving: ask us"."""
    if may_start_later(sentence):
        return True
    parts = _ACTIVITY_AND_ANSWER.fullmatch(sentence)
    if parts is None or not _is_one_activity(parts["activity"]):
        return False
    return not _is_read(parts["answer"])


def _is_one_activity(label: str) -> bool:
    return may_have_to_wait(label) and _NAMES_A_GROUP.search(label) is None


def _is_read(answer: str) -> bool:
    if split_dont(answer):  # "Driving: No driving in the sling", which core/avoid_rule.py reads
        return True
    if _IS_DOUBTFUL.search(answer):
        return False
    asks_for_a_step = opens_like_an_order(answer) or only_says_why(answer)
    return asks_for_a_step or _IS_CLEAR.search(answer) is not None
