"""Take clauses out of a sentence, so that what it says about its subject is left.

"Medicines when you have a drain are off limits" bans the medicines. In "Use a walker when driving
is off limits", the ban is a part of the clause.
"""

from __future__ import annotations

import re

from core.answers import ONCE, OPENS_A_CLAUSE, SHOULD_BE, is_not_ok
from core.headings import ACTIVITIES
from core.known_steps import asks_for_something, may_give_something
from core.often_banned import ACTIVITY

# Without "while": "Driving while not fully awake" can stand in a list of don'ts.
_STARTS_A_CLAUSE = re.compile(
    rf"\b(?:{OPENS_A_CLAUSE}|how|in\s+case|{ONCE}|that|until|what|whether|which|who)\b", re.IGNORECASE
)
_CLAUSE = re.compile(r"[^,;:.()]*")
_PUNCTUATION = re.compile(r"[,;:.()]")
IS_OR_HAS_TO = rf"(?:(?:is|are)(?:n['’]t)?|will\s+(?:not\s+)?be|ha(?:s|ve)\s+to|{SHOULD_BE})"
# "you have a drain" and "are off limits" from "when you have a drain are off limits"
_CLAUSE_AND_BAN = re.compile(rf"(?P<clause>.*\S)\s+(?P<ban>{IS_OR_HAS_TO}\s.*)", re.IGNORECASE)
# "you think swelling" and "you have a fever and your arm" need the words behind them.
_NEEDS_THE_REST = re.compile(
    r"(?:.*\s)?(?:it|this|that|these|those|they|there|you|we|he|she"
    r"|(?:believe|know|notice|see|sure|think)\s.+|(?:and|or|but|so)\s+(?:your|the|it|you)\b.*)",
    re.IGNORECASE,
)
# "you have a drain", "taking opioids" and "your visit", unlike "swelling" and "your arm"
_IS_WHOLE = re.compile(
    r"(?:(?:you|we|they|it|\w+ing|on|at)\s+\S.*|.*\b(?:visit|appointment|surgery))", re.IGNORECASE
)
_MAY_DESCRIBE = re.compile(rf"{IS_OR_HAS_TO}\s+out\b|.*(?:\bnot\b|n['’]t\b)", re.IGNORECASE)
# These open an order too: "Golf", "Work" and "Ice"
_NAMES_A_THING = re.compile(
    rf"(?:{ACTIVITIES}|{ACTIVITY}|contact\s+lens(?:es)?|heat|ice|sleep)", re.IGNORECASE
)
_NAMES_AN_ACTION = re.compile(r"\w+\s+of\b", re.IGNORECASE)
_STATES_SOMETHING = re.compile(
    r"\b(?:is|are|was|were|can|may|might|could|will|would|should|must|has|have|had|do|does|did"
    r"|it|you|we|they|there|people|patients|no|not|never|cannot)\b|n['’]t\b",
    re.IGNORECASE,
)


def main_sentence(instruction: str) -> str:
    """ "Medicines are off limits" from "Medicines when you have a drain are off limits"."""
    main, *clauses = _STARTS_A_CLAUSE.split(instruction)
    for words in clauses:
        clause = _CLAUSE.match(words)[0]
        main += f"{_ban_behind(clause, main)} {words[len(clause) :]}"
    return main


def _ban_behind(clause: str, main: str) -> str:
    parts = _CLAUSE_AND_BAN.fullmatch(clause)
    if parts is None or not is_a_subject(_PUNCTUATION.split(main)[-1].strip()):
        return ""
    return "" if _is_about_the_clause(parts["ban"], parts["clause"]) else parts["ban"]


def is_a_subject(words: str) -> bool:
    """ "Medicines", "Golf" and "Use of straws", unlike "Use a walker" and "It may hurt"."""
    if not words or _STATES_SOMETHING.search(words):
        return False
    if _NAMES_A_THING.fullmatch(words) or _NAMES_AN_ACTION.match(words):
        return True
    return not (asks_for_something(words) or may_give_something(words))


def _is_about_the_clause(ban: str, clause: str) -> bool:
    """ "Pain when your arm is not raised", unlike "nuts when you have a drain are not advised"."""
    if _NEEDS_THE_REST.fullmatch(clause.strip()):
        return True
    only_describes = _MAY_DESCRIBE.match(ban) is not None and not is_not_ok(ban)
    return only_describes and _IS_WHOLE.fullmatch(clause.strip()) is None
