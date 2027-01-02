"""Whether a sentence may send the patient for help and names nobody: "Come back with any redness".

There are too many ways to say "go there" for a list. So a sentence that gives a reason to worry
counts, unless it surely says what to do at home: "Return to bed if you feel dizzy".
"""

from __future__ import annotations

import re
from typing import Optional

from core.checks.sure_advice import is_surely_advice
from core.checks.warning_signs import names_a_sign
from core.introductions import introduces_donts
from core.known_steps import opens_like_an_order
from core.offered_help import NO_NEED, is_planned
from core.reasons_for_help import has_a_reason
from core.something_wrong import names_something_wrong

_POLITE = r"\W*(?:(?:please|then|also|just|always)\b,? )*"
_CHILD = r"(?:him|her|(?:your|the) (?:child|baby|son|daughter)(?!'s))"
# These verbs open plain advice too, so that other lists take them for care at home.
_MAY_GO_THERE = re.compile(
    rf"{_POLITE}(?:(?:come|go|get|head|be|show|check|report|return|drive back(?! home))\b"
    rf"|(?:bring|take|drive) (?:{_CHILD}\b|your \w+ (?:back|in)\b)|(?:stop|drop|swing) (?:by|in)\b"
    r"|(?:have|let) (?:some(?:one|body)|your \w+ (?:bring|drive|take) you (?:back|in))\b"
    r"|(?:have|get) it\b|move your (?:visit|appointment)\b"
    r"|(?:do not|don't|never) (?:stay|sit|wait) (?:at )?home\b)",
    re.IGNORECASE,
)
_THE_CLINIC = r"(?:us|(?:(?:the|our|your) )?(?:clinic|office|hospital)|(?:an? )?urgent care)"
_STAYS_AT_HOME = re.compile(
    rf"{_POLITE}(?:(?:(?:come|go|get|return)(?: back)?|drive back)"
    rf" (?:to (?!{_THE_CLINIC}\b)|(?:off|out|up|down|on|some|plenty|dressed|your|the|an?|more)\b)"
    r"|go for an? (?:ride|walk)\b|be (?:careful|gentle|patient|sure)\b"
    r"|check (?!back\b|in\b)|show (?!up\b)|slow down\b|(?:hug|tap)\b"
    r"|(?:have|let) some(?:one|body) (?:(?:help|stay with) you|drive you home)\b)",
    re.IGNORECASE,
)
_AND_BACK = re.compile(  # "Have someone drive you home, or back if you faint"
    r"\b(?:and|or|then) (?:come |(?:bring|drive|take) you )?(?:back|in)\b"
    rf"(?! (?:to (?!{_THE_CLINIC}\b)|the\b|your\b|an?\b))",
    re.IGNORECASE,
)
_IS_ROUTINE = re.compile(r"\b(?:each|every|daily)\b", re.IGNORECASE)
_NO_NEED = re.compile(NO_NEED, re.IGNORECASE)

# "You may: Come back with any redness" and "Until your visit, come back with any redness"
_LABEL = re.compile(
    r"(?P<label>(?:[^:.]{1,40}: )*(?:until [^,:.]{1,40}, )?)(?P<rest>.+)", re.IGNORECASE
)

_CASE = r"(?:if|when|whenever|for|with)\b"
_CASE_AND_ORDER = re.compile(
    rf"\W*{_CASE}[^,]*(?:,(?=[^,]*\b(?:or|and)\b)[^,]*)*, (?P<order>.+)", re.IGNORECASE
)
_ONLY_A_CASE = re.compile(  # "If it bleeds" and "Can I type? Yes, after 2 days if it does not hurt"
    rf"\W*(?:[^:?]{{1,30}}[:?] )?(?:(?:yes|ok|okay|only)\b,? )*(?:after \d+ \w+ )?{_CASE}",
    re.IGNORECASE,
)
_BESIDE = re.compile(r"\b(?:with|for|about|at) (?P<what>.+)", re.IGNORECASE)
_TELLS_SOMETHING = re.compile(  # "Your doctor may give you medicine for nausea"
    r"\W*(?:(?:you|we|it|they|this|that|there|the|your|our|an?|any|some|most|many|these)\b"
    r"|\w+(?: \w+){0,4} (?:is|are|can|may|will|helps?|should|must)\b"
    r"|\w{2,}ing\b|.*\b(?:only if|if you (?:want|like|wish))\b)",
    re.IGNORECASE,
)


def may_go_for_help(sentence: str) -> bool:
    return any(map(_may_send_there, (sentence, _behind_its_label(sentence))))


def _behind_its_label(sentence: str) -> str:
    parts = _LABEL.fullmatch(sentence)
    return sentence if parts is None or introduces_donts(parts["label"]) else parts["rest"]


def _may_send_there(sentence: str) -> bool:
    order = _order_in(sentence)
    asks_for_nothing = _IS_ROUTINE.search(sentence) or _NO_NEED.search(sentence)
    if order is None or asks_for_nothing or _stays_at_home(order):
        return False
    if _MAY_GO_THERE.match(order):
        return has_a_reason(sentence) or _is_about_something_wrong(sentence)
    is_known = is_surely_advice(sentence) or opens_like_an_order(order)
    if is_known or _TELLS_SOMETHING.match(order):
        return False
    return has_a_reason(sentence) and (names_something_wrong(sentence) or names_a_sign(sentence))


def _stays_at_home(order: str) -> bool:
    return _STAYS_AT_HOME.match(order) is not None and _AND_BACK.search(order) is None


def _order_in(sentence: str) -> Optional[str]:
    """ "come back" in "If it bleeds, come back", and nothing in "If it bleeds"."""
    if parts := _CASE_AND_ORDER.fullmatch(sentence):
        return parts["order"]
    return None if _ONLY_A_CASE.match(sentence) else sentence


def _is_about_something_wrong(sentence: str) -> bool:
    """ "Come back with any redness", unlike "Come back in 2 weeks for your stitches"."""
    beside = _BESIDE.search(sentence)
    return bool(beside and names_something_wrong(beside["what"]) and not is_planned(sentence))
