"""A line that may be a reason to call the clinic, in words that no rule reads for sure.

"The office will want to know about hives" names something that is wrong and someone who can help,
and "Come back with any redness" names nobody. Neither is surely a call. So the reviewer is asked:
a needless question costs one click, and a warning that patients don't find can hurt them.
"""

from __future__ import annotations

import re
from typing import Iterator, Optional

from core.checks import warning_signs
from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.going_for_help import may_go_for_help
from core.checks.guide import CheckedGuide, Line
from core.offered_help import CARE_TEAM, NO_NEED, is_planned, needs_care, offers_help
from core.possible_help import ALREADY_DONE, may_send_for_help, names_a_helper, needs_no_call
from core.something_wrong import names_something_wrong
from core.wording import straight_quotes
from db.models import ActionLevel

_MAY_BE_WRONG = re.compile(
    r"\b(?:nosebleeds?|seizures?|confus\w+|yellowing|sores?|lumps?|bulges?|blurr\w+|vision|racing"
    r"|sudden\w*|strange|unusual|tender|weaker|worse|hot|loose(?! (?:cloth|fit|pants|shirt))|broken"
    r"|opens|pops?|digs|cannot|can't|unable|(?:will not|won't) stay)",
    re.IGNORECASE,
)
# "If you can't swallow, don't wait"
_CANNOT_WAIT = (
    r"(?:not|don't|never) (?:wait|delay|hesitate|put (?:it|this) off|ignore (?:it|this))|act fast"
)
_NAMES_CARE = re.compile(
    rf"\b(?:\w+ologist|on[- ]call|on duty|trip to|phone (?:in|call)|{_CANNOT_WAIT}|x-?rays?"
    r"|scans?|ultrasounds?|blood tests?|(?:antibiotics|catheter|stitches) (?:may|might|will) be needed)\b",
    re.IGNORECASE,
)
_ASKS_FOR_NO_CALL = re.compile(
    # "the sling that your nurse put on", "your doctor may suggest stockings"
    rf"\b(?:we|{CARE_TEAM})(?:'ve)? (?:(?:has|have|had|already|also|may|might|will|can) )*"
    rf"(?:{ALREADY_DONE}|(?:suggest|recommend|prescribe|perform|use|ask|give)s?\b)"
    r"|\bwe\b[^.;]* during (?:the |your )?(?:surgery|operation)\b"
    rf"|\b(?:from|in|leave|left|leaving) (?:the |our |your )?{CARE_TEAM}\b"
    rf"|\b(?:until|unless|or) (?:we|(?:the|our|your) (?:\w+ )?{CARE_TEAM}) (?:say|tell|clear)s?\b"
    rf"|{NO_NEED}",
    re.IGNORECASE,
)
_IS_PAPERWORK = re.compile(
    r"\b(?:refills?|prescriptions?|appointments?|questions?|bills?|records?|insurance)\b",
    re.IGNORECASE,
)


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for line in guide.lines:
        if _is_under_get_help(line) or warning_signs.asks_about(line, guide):
            continue
        if sentence := possible_reason_to_call(line):
            yield _question(line, sentence, guide)


def possible_reason_to_call(line: Line) -> Optional[str]:
    """The first sentence that may be one. None if the line's words are clear."""
    if may_send_for_help(line.text):
        return None  # a reviewer took it off "Get help"
    if needs_no_call(line.text):
        return None
    return next(filter(_may_be_a_reason_to_call, line.sentences), None)


def _is_under_get_help(line: Line) -> bool:
    return line.level in (ActionLevel.call_clinic, ActionLevel.call_911)


def _may_be_a_reason_to_call(sentence: str) -> bool:
    plain = " ".join(straight_quotes(sentence).split())
    if _IS_PAPERWORK.search(plain):
        return False
    if may_go_for_help(plain):
        return True
    return not is_planned(plain) and _may_be_wrong(plain) and _names_someone_who_helps(plain)


def _may_be_wrong(sentence: str) -> bool:
    return (
        names_something_wrong(sentence)
        or warning_signs.names_a_sign(sentence)
        or _MAY_BE_WRONG.search(sentence) is not None
    )


def _names_someone_who_helps(sentence: str) -> bool:
    rest = _ASKS_FOR_NO_CALL.sub("_", sentence)
    return (
        names_a_helper(rest)
        or _NAMES_CARE.search(rest) is not None
        or offers_help(sentence)
        or needs_care(sentence)
    )


def _question(line: Line, sentence: str, guide: CheckedGuide) -> Problem:
    return Problem(
        key=key_for(Kind.warning_level, "unclear", words_key(line.text)),
        kind=Kind.warning_level,
        message="This line may be a reason to call the clinic, but it doesn’t say so clearly.",
        needs=(Need.action,),
        lines=(line.statement,),
        passages=guide.passages_about(sentence),
        words=(sentence,),
    )
