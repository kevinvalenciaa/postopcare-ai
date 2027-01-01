"""Tell a finished rule for a case, "If you have a drain, keep it dry", from the words that only
open a list, "If you have a drain".

What stands below a finished rule is no part of it. The next row may be for every patient.
"""

from __future__ import annotations

import re
from functools import lru_cache

from core.commands import starts_with_a_command
from core.list_headings import points_below
from core.wording import straight_quotes

# More than core.commands has, for these words can also be things: "a drain, cut or cast".
_MORE_COMMANDS = re.compile(
    r"\W*(?:add|alert|bathe|be|breathe|brush|buy|call|carry|chew|climb|come|consult|contact|cut"
    r"|dial|dry|flush|gargle|head|hold|ice|inform|lie|loosen|measure|move|note|notify|pack|page"
    r"|phone|pin|point|practice|press|prop|reach|record|report|ring|rinse|roll|save|secure|seek"
    r"|set|shave|sip|skip|slide|speak|squeeze|store|stretch|strip|swallow|switch|talk|tape|text"
    r"|throw (?:away|out)|unwrap|visit|wipe|wrap)\s+(?!(?:or|and|of|on|in)\b)\w",
    re.IGNORECASE,
)
A_VERB = (
    r"(?:\b(?:may|might|can|cannot|can't|could|should|shouldn't|must|will|won't|needs?|have|has"
    r"|is|isn't|are|aren't|do|does)\b|'ll\b|'re\b)"
)
_SUBJECT_AND_VERB = re.compile(
    rf"(?:you|we|it|they|this|that|there|the|your|our|a|an|any|some)\b.*?{A_VERB}", re.IGNORECASE
)
_BAN = re.compile(r"(?:do not|don't|never|no|avoid|stop)\s+\w", re.IGNORECASE)


def is_a_command(text: str) -> bool:
    """ "Keep it dry" and "Rinse the cut"."""
    return starts_with_a_command(text) or _MORE_COMMANDS.match(text) is not None


def starts_a_clause(text: str) -> bool:
    """ "keep it dry" and "a nurse will call you", unlike "a cast or a splint"."""
    return bool(
        is_a_command(text)
        or _SUBJECT_AND_VERB.match(text)
        or _BAN.match(text)
    )


# "When to call us" and "When you should call us" ask for a time.
_ASKS_WHEN = r"when(?:ever)? (?:you )?(?:to|should|must|can|may|need|do)\b"
_FOR_SOME = r"if|when|whenever|while|as long as|(?:for )?(?:patients|people|those)"
_STARTS_WITH_SOME = re.compile(rf"\W*(?!{_ASKS_WHEN})(?:{_FOR_SOME})\b", re.IGNORECASE)
_STARTS_WITH_A_CASE = re.compile(
    rf"\W*(?!{_ASKS_WHEN})(?:{_FOR_SOME}|once|before|after|until)\b", re.IGNORECASE
)
_ONE_WORD_RULE = r"(?:rest|sit|sleep|walk)\W*"
_MAY_SAY_ENOUGH = re.compile(rf"{_ONE_WORD_RULE}|(?:stop|wait)\W*", re.IGNORECASE)
_PART_BREAK = re.compile(r",\s*|\s*—\s*|\s+[-–]\s+")
_CALLS = re.compile(
    r"\b(?:call|contact|dial|notify|page|phone|ring)\s+(?:us|911|your|the)\b", re.IGNORECASE
)
# "If you have pain, take these" and "If you take opioids, do not" need the rows below them.
_NEEDS_MORE = re.compile(
    r"(?::|\b(?:if|when|for|to|not|don't|never|avoid|no|a|an|the|your|and|or|of|have|like|about"
    r"|until|unless|include|these|those|this|following|below|you (?:may|can|should|must|will)))"
    r"\W*$",
    re.IGNORECASE,
)
# "If you have any problems, call us" says nothing without the problems below it.
_NAMES_WHAT_IS_BELOW = re.compile(
    r"\b(?:problems?|symptoms?|signs?|emergency|emergencies|trouble)\s*(?:,|—|\s[-–]\s)"
    r"|\b(?:any|one) of (?:these|the)\b",
    re.IGNORECASE,
)

# "Be careful", "there are a few rules" and "avoid sports" leave open what to do.
_IS_GENERAL = re.compile(
    r"\b(?:there (?:is|are|will be)|some|certain|several|few|many|more(?! than)|other|special|extra"
    r"|different|careful|cautious|aware|ready|prepared|important|ahead|in mind|slowly|as follows"
    r"|things?|something|changes?|rules?|limits?|restrictions?|precautions?|tips?|steps?|plans?"
    r"|lists?|activit\w+|sports?|(?:takes?|needs?) (?:\w+ )?care"
    r"|(?:two|three|four|five) (?!(?:hour|day|week|month)s?\b)\w+)\b",
    re.IGNORECASE,
)

# "Keep it dry" and "empty it twice a day", unlike "make the most of it" and "store it safely"
_HANDLES_IT = (
    r"(?:(?:please|always|then|do not|don't|never|you (?:may|can|should|must))\s+)*"
    r"(?:(?:bring|change|clean|cover|empty|flush|measure|pin|remove|rinse|squeeze|swallow|wash|wear"
    r"|wipe)\s+(?:it|them)"
    r"|keep\s+(?:it|them)\s+(?:clean|covered|dry|raised)"
    r"|get\s+(?:it|them)\s+wet)\b"
)
# A ban may be a list: "never take them before driving", and "work" in the next row.
_TAKES_IT = (
    r"(?:(?:please|always|then|you (?:may|can|should|must))\s+)*"
    r"take\s+(?:it|them)\s+(?:after|at|before|every|once|twice|with)\b"
)
_GETS_HELP = (
    r"(?:(?:get|seek) (?:\w+ )?(?:help|attention)"
    r"|go to (?:the|an|your) (?:\w+ )?(?:emergency|hospital|er))\b"
)
_SURELY_SAYS_ENOUGH = re.compile(
    rf"{_ONE_WORD_RULE}|(?:{_HANDLES_IT}|{_TAKES_IT}|{_GETS_HELP}).*", re.IGNORECASE
)
# "Do not take them with", "call us before you" and "get help" may go on in the rows below.
_MAY_GO_ON = re.compile(
    r"\b(?:(?:after|as|at|before|by|during|every|from|if|in|on|than|until|when|while|with|without)"
    r"(?: (?:it|they|you|your))?|(?:get|seek) help)\W*$",
    re.IGNORECASE,
)


@lru_cache(maxsize=4096)
def names_a_case(heading: str) -> bool:
    """ "If you have a drain", unlike "Week 2" and "If you have a drain, be careful"."""
    says_more = _PART_BREAK.search(heading.strip(" :,—-")) or is_advice_for_a_case(heading)
    return _STARTS_WITH_SOME.match(heading) is not None and not says_more


def is_advice_for_a_case(text: str) -> bool:
    """ "If you have a drain, keep it dry", unlike "If you have a drain, stitches or a cast"."""
    text = straight_quotes(text)
    names_the_rows_below = points_below(text) or _NAMES_WHAT_IS_BELOW.search(text)
    if names_the_rows_below or _NEEDS_MORE.search(text):
        return False
    is_specific = any(_IS_GENERAL.search(clause) is None for clause in _clauses_for_a_case(text))
    return is_specific or _sends_a_case_for_help(text)


def is_surely_advice_for_a_case(text: str) -> bool:
    """ "If you have a drain, keep it dry", unlike "If you have a cast, your skin needs care"."""
    if not is_advice_for_a_case(text) or _MAY_GO_ON.search(text):
        return False
    clauses = _clauses_for_a_case(straight_quotes(text))
    says_enough = any(map(_SURELY_SAYS_ENOUGH.fullmatch, clauses))
    return says_enough or _sends_a_case_for_help(text)


def tells_about_a_case(text: str) -> bool:
    """Also "If you have a cast, be careful", which leaves open what to do."""
    text = straight_quotes(text)
    return bool(_clauses_for_a_case(text)) or _sends_a_case_for_help(text)


def _clauses_for_a_case(text: str) -> list[str]:
    if _STARTS_WITH_A_CASE.match(text) is None:
        return []
    _, *parts = _PART_BREAK.split(text)
    return [part for part in parts if starts_a_clause(part) or _MAY_SAY_ENOUGH.fullmatch(part)]


def _sends_a_case_for_help(text: str) -> bool:
    return _STARTS_WITH_A_CASE.match(text) is not None and _CALLS.search(text) is not None
