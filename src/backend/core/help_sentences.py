"""Sentences that send the patient for help, such as "Get help if you feel faint."

They name a way to get help and a reason to need it. "See your doctor in 2 weeks" and "Call us
with questions" give no reason, and "Get help with lifting" is about another kind of help.
"""

from __future__ import annotations

import re

from core.checks.warning_signs import names_a_sign
from core.one_rule import opens_with_a_symptom
from core.wording import sentences, straight_quotes

_HELP = r"(?:help|care|attention|treatment)"
CLINICIAN = r"(?:doctor|surgeon|nurse|provider|physician|specialist|dentist|team)"
_THE_CLINICIAN = rf"(?:us|Dr\.? [\w'-]+|(?:a|an|the|your|our|any|another) (?:\w+ ){{0,2}}?{CLINICIAN})"
_THE_CLINIC = (
    r"(?:the |our |an? |your |any )?"
    r"(?:(?:nearest|closest|local|walk-in|urgent care|doctor's|surgeon's|surgery) )*"
    rf"(?:hospital|clinic|office|urgent care|center|practice|{CLINICIAN})"
)
_AT_ONCE = (
    r"(?:right away|immediately|at once|straight away|promptly|urgently|without delay|help fast"
    r"|as soon as possible|(?<!from )now|the same day)"
)
_WAY = r"(?: (?:back|over|in|right|straight|right away|immediately|at once))*"

_SEEKS_CARE = re.compile(
    rf"\bseek (?:\w+ ){{0,3}}(?:{_HELP}|advice)\b(?! with\b)"
    rf"|\b(?:get|needs?|ask for|call for) (?:\w+ )?(?:medical|immediate|prompt|urgent)"
    rf" (?:\w+ )?{_HELP}\b",
    re.IGNORECASE,
)
_REPORTS = re.compile(
    r"\breport (?:(?:any|all)\b(?! (?:\w+ )?(?:medic|allerg|drug))"
    r"|(?:these|signs?|symptoms?|falls?)\b|(?P<reported>(?!to\b).+))",
    re.IGNORECASE,
)
_WAYS_TO_GET_HELP = re.compile(
    r"\b(?:"
    r"(?:get|find|ask for|call for|needs) (?:some )?(?:help|care|attention)\b"
    r"(?! (?:with|to|from|at home|\w+ing)\b)"
    rf"|(?:go|come|get|return|report|head|be taken|(?:take|drive|bring) you){_WAY} to {_THE_CLINIC}"
    rf"|(?:(?:come|go) back|return)(?: in)?(?= (?:{_AT_ONCE}|if|for)\b|\W*$)"
    rf"|(?:call|(?:come|go) in|follow up)(?= (?:{_AT_ONCE}|if|for)\b)"
    rf"|(?:see|visit|consult|follow up with|talk to|talk with|speak to|speak with|check with)"
    rf" {_THE_CLINICIAN}"
    rf"|(?:call|phone|contact|notify|tell|alert|inform) (?:someone|{_THE_CLINICIAN}|{_THE_CLINIC})"
    r"|(?:make|get|schedule) an appointment"
    r"|(?:get|be|have)(?: \w+){0,3} (?:checked|seen|looked at|examined|evaluated|treated)"
    rf"|(?:have|ask) {_THE_CLINICIAN} (?:to )?(?:check|look at|examine)"
    r"|get in touch|reach out|let (?:us|someone|(?:your|our|the|a) (?:\w+ )?\w+) know"
    r")\b",
    re.IGNORECASE,
)
# "If you go to the hospital, bring this sheet" and "Do not drive until you see your surgeon".
_ORDERS_NOTHING = re.compile(
    r"\b(?:do not|don't|never|not|will|no need to|not need to|don't need to|(?:not|don't) have to"
    r"|(?:if|when|before|until|after|once) you(?: \w+ to)?)\s+$",
    re.IGNORECASE,
)

_AT_ONCE_PATTERN = re.compile(
    rf"\b(?:{_AT_ONCE}|(?:do not|don't) (?:wait|delay|hesitate|put off))\b",
    re.IGNORECASE,
)
_CONDITION = re.compile(
    r"\b(?:if|whenever|should you|at the first)\b|\bwhen you (?:feel|have|notice|see|faint)\b",
    re.IGNORECASE,
)
_ASKS_WHETHER = re.compile(
    r"\b(?:ask(?! for\b| to be\b)(?: \w+){0,6}|find out|to see|check) if\b",
    re.IGNORECASE,
)
# "Get help if you need it", "See us if you have questions", "Talk to us if you take insulin".
_IS_NO_REASON = re.compile(
    r"\bif (?:needed|possible|necessary)\b"
    r"|\bif you (?:(?:do not|don't) have one|(?:will|are going to) be late)\b"
    r"|\bif you are (?:not sure|unsure) (?:whether|if|how|what|which|about)\b"
    r"|\bif\b.*\b(?:questions?|concerns?|refills?|appointments?|reschedule|paperwork|insurance)\b"
    r"|\bif your (?:job|work) (?:involves|requires|includes)\b(?!.* you )"
    r"|\b(?:if|when) you (?:need|have to|want|wish|would like|plan|live|smoke|use|take|are taking"
    r"|are on|are pregnant|feel (?:ready|well|better|able|strong|up to)"
    r"|have (?:an? |any )?(?:\w+ )?(?:stairs|steps|pets|children|diabetes|allerg\w+)"
    r"|have trouble (?:putting|getting|dressing|reaching|bathing|showering|climbing|lifting)"
    r"|(?:still )?have (?:an? )?(?:staples|stitches|sutures|drain|catheter|cast|splint|stent)"
    r"(?! \w))\b",
    re.IGNORECASE,
)
_TOO_MUCH = re.compile(
    r"\b(?:more|too (?:much|many)|extra|double|worse)\b", re.IGNORECASE
)
_IS_PLANNED = re.compile(
    r"\s*(?:in|on|at|after|within) (?:about )?"
    r"(?:\d|an?\b|one|two|three|four|five|six|eight|ten|twelve|your|the)",
    re.IGNORECASE,
)


def sends_for_help(text: str) -> bool:
    plain = straight_quotes(text)
    return any(
        _sends_for_help(" ".join(sentence.split())) for sentence in sentences(plain)
    )


def _sends_for_help(sentence: str) -> bool:
    if any(_is_an_order(match, sentence) for match in _SEEKS_CARE.finditer(sentence)):
        return True
    for match in _REPORTS.finditer(sentence):
        is_symptom = match["reported"] is None or opens_with_a_symptom(
            match["reported"]
        )
        if is_symptom and _is_an_order(match, sentence):
            return True
    return any(
        _is_an_order(match, sentence)
        and _gives_a_reason(sentence, after=sentence[match.end() :])
        for match in _WAYS_TO_GET_HELP.finditer(sentence)
    )


def _is_an_order(match: re.Match[str], sentence: str) -> bool:
    return _ORDERS_NOTHING.search(sentence[: match.start()]) is None


def _gives_a_reason(sentence: str, after: str) -> bool:
    is_a_sign = names_a_sign(sentence) and not _IS_PLANNED.match(after)
    return is_a_sign or has_a_reason(sentence)


def has_a_reason(sentence: str) -> bool:
    if _AT_ONCE_PATTERN.search(sentence):
        return True
    has_condition = _CONDITION.search(_ASKS_WHETHER.sub("", sentence)) is not None
    is_a_reason = _TOO_MUCH.search(sentence) or not _IS_NO_REASON.search(sentence)
    return has_condition and bool(is_a_reason)
