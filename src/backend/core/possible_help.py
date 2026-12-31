"""Lines that may send the patient for help, in words that core.help_sentences doesn't know.

"Give us a ring if your bandage gets soaked" gives a reason beside someone who can help. "If you
have swelling, raise your leg" names nobody. Any doubt counts as a call for help, since a warning
that isn't on "Get help" can hurt someone. A reviewer can move a line that is there by mistake.
"""

from __future__ import annotations

import re

from core.checks.warning_signs import names_a_sign
from core.offered_help import (
    CARE_TEAM,
    NO_NEED,
    NO_NEW_STEP,
    is_planned,
    needs_care,
    offers_help,
)
from core.one_rule import SYMPTOM
from core.opening_hours import says_only_opening_hours
from core.reasons_for_help import has_a_reason
from core.something_wrong import names_something_wrong
from core.wording import sentences, straight_quotes

_NOT_FOR_HEALTH = (
    r"(?:you\b|(?:(?:your|the|an?|for|out|of) )*(?:pharmacy|insur\w+|employer|boss|work|school"
    r"|store|friend|family|relative|ride|cab|taxi|airline)\b)"
)
# Not the noun, as in "Emergency contact: your sister" and "contact lens".
_TO_CONTACT = r"(?:(?<!emergency )contact(?! lens)|contact(?= (?:us|the|your|our)\b))"
_CONTACTS = (
    rf"(?:\b(?:call|dial|ring|{_TO_CONTACT}|notify|alert)(?:ing)?\b(?! {_NOT_FOR_HEALTH})"
    r"|\b(?:phone|text|message|page) (?:the|us|our|your)\b)"
)
# "Watch for pus and report it"
_REPORTS_IT = r"\breport (?:it|them|this|that|any (?:change|problem)s?)\b"
_HELPER = re.compile(
    rf"{_CONTACTS}|\b(?:us|we|{CARE_TEAM}|my ?chart|portal|988|poison control|hotline"
    r"|(?:be|get|been) (?:seen|checked|looked at|examined)|(?:see|tell) some(?:one|body)"
    r"|medical (?:help|care|attention|treatment|advice))\b"
    r"|\b(?:do not|don't) wait\b[^.;:]* (?:visit|appointment)\b"
    rf"|{_REPORTS_IT}"
    r"|\b(?:come|get|bring \w+)(?: right| straight| back)? in(?! (?:the|an?|your|and)\b)\b"
    r"|\(?\b\d{3}\)?[-. ] ?\d{3,4}\b",
    re.IGNORECASE,
)
_SAYS_TO_CONTACT = re.compile(rf"{_CONTACTS}|{_REPORTS_IT}", re.IGNORECASE)
_WHEN_IT_GOES_WRONG = re.compile(  # "Contact your doctor when your knee gives way"
    r"(?<!ask )\b(?:when|as soon as|any ?time) (?=(?:your|the|an?|it)\b)(?P<event>.*)",
    re.IGNORECASE,
)
_GETS_IN_TOUCH = re.compile(
    rf"{_CONTACTS}|\b(?:let (?:us|(?:the|your|our) {CARE_TEAM}) know|reach out|get in touch"
    rf"|(?:see|tell|visit|talk to|check with) (?:us|(?:the|your|our|an?) {CARE_TEAM}))\b",
    re.IGNORECASE,
)
# "If your tube comes out, do not push it back in. Call." or "Still out? Call."
_ONLY_SAYS_TO_CALL = re.compile(
    r"\W*(?:[^?]+\? )?(?:(?:then|so|please|just) )*(?:call|phone|ring|contact|tell|text|report it|let us know"
    rf"|get in touch)(?: (?:us|(?:the|your|our) {CARE_TEAM}))?"
    r"(?: (?:first|now|right away|at once|immediately|straight away))?\W*",
    re.IGNORECASE,
)
_IS_A_REASON = re.compile(rf"\breasons? to {_CONTACTS}", re.IGNORECASE)

_SYMPTOM = re.compile(
    rf"\b(?:{SYMPTOM}|falls?|problems?|hives|side effects?|reactions?)\b", re.IGNORECASE
)
_ALARMING = re.compile(
    r"\b(?:any|new|sudden\w*|wors\w+|severe|over|above|higher)\b", re.IGNORECASE
)
_IS_PAPERWORK = re.compile(
    r"\b(?:refills?|prescriptions?|appointments?|visits?|questions?|bills?|records?|medic\w+|pills?"
    r"|drugs?|allerg(?:y|ies))\b",
    re.IGNORECASE,
)
# What stands beside the symptom: "Call us with questions or a rash", "hives from your medicine".
_IS_BESIDE_IT = re.compile(
    r"\bquestions?,? (?:and|or)\b|\b(?:and|or) (?:any )?questions?\b(?! (?:about|on)\b)"
    r"|\b(?:from|to|after(?: taking)?|caused by) (?:(?:the|your|this|any|a|an|new|pain) )*"
    r"(?:medic\w+|pills?|drugs?)\b",
    re.IGNORECASE,
)

ALREADY_DONE = (  # "if we operated on your right foot", unlike "a doctor is needed"
    r"(?:(?!need|requir)\w+ed|had to|did|put|gave|told|said|took|cut|left|made|sent|set|sewed|found"
    r"|broke)\b"
)

# "The nurse will call you to ask about pain"
_CALLS_THE_PATIENT = (
    rf"\b(?:we|(?:\w+'s )?{CARE_TEAM})(?:'ll)? (?:(?:will|may|might|can|be) )*"
    r"(?:(?:call|phone|text|email|contact|visit|check (?:on|in with))(?:s|ing)? you\b(?! back)"
    r"|gives? you a (?:call|ring)\b)"
    r"|\b(?:get|expect|have) a (?:phone )?call from"
    rf" (?:(?:the|our|your|a) )?(?:\w+'s )?{CARE_TEAM}\b"
)
# "Take your pills. Don't wait until the pain is bad", unlike the second sentence alone
_BEFORE_THE_PAIN = (
    r"\b(?:not|don't|never) wait (?:for|until)"
    r" (?:(?:the |your )?pain|you(?: are|'re| have) (?:in )?pain|it hurts)\b"
)
_MEDICINE = r"(?:medic\w+|pills?|tablets?|relievers?|killers?)"
_NAMES_MEDICINE = re.compile(rf"\b{_MEDICINE}\b", re.IGNORECASE)
_PAIN_MEDICINE = re.compile(rf"\bpain {_MEDICINE}\b", re.IGNORECASE)
_NEEDS_NO_CALL = re.compile(_CALLS_THE_PATIENT, re.IGNORECASE)
_NEEDS_ONLY_MEDICINE = re.compile(rf"{_CALLS_THE_PATIENT}|{_BEFORE_THE_PAIN}", re.IGNORECASE)
# A helper that the patient doesn't have to ask.
_DOES_IT_ANYWAY = (  # "The nurse will check your cut", "the pills your surgeon gave you"
    rf"\b(?:we|{CARE_TEAM})(?:'ve|'ll)? (?:(?:has|have|had|already|also|only) )*"
    r"(?:(?:will|may|might)\b(?! (?:want|need|see you))|can\b(?! (?:help|see|check|look|treat))"
    rf"|{ALREADY_DONE}|gives?\b|tells?\b|says?\b|asks\b"
    r"|(?:prescrib|suggest|recommend|advise|approve|allow|place|use|remove|show|clear|decide)\w*)"
)
_ITS_WORDS = (  # "your surgeon's instructions", "the sheet from the clinic"
    rf"\b(?:{CARE_TEAM}(?:'s)?|our) (?:orders?|instructions?|advice|directions|approval|permission"
    r"|ok(?:ay)?|website|bill)\b"
    rf"|(?<!advice )(?<!help )(?<!care )\bfrom (?:(?:the|your|our) )?{CARE_TEAM}\b"
    rf"|(?<!stop )(?<!come )(?<!drop )\bby (?:(?:the|your|our) )?{CARE_TEAM}\b"
)
_WHEN_YOU_ARE_THERE = (  # "Do not drive until you see your surgeon"
    r"\b(?:if|when|before|until|after|once|unless) you(?: \w+){0,2}?"
    r" (?:go|come|see|seen|visit|leave|talk|speak|check|are|arrive)"
    rf"(?: (?:back|to|with|at|in|from|the|your|our|a|an|emergency))* (?:us|{CARE_TEAM})\b"
    rf"|^(?:please |always )?(?:bring|show|give) (?:it|this|these){NO_NEW_STEP}"
    rf"(?:us|{CARE_TEAM})\b"
    r"(?!.*\b(?:if|when|whenever|for|in case)\b)"
)
_ASKS_FOR_NOTHING = re.compile(
    "|".join((_DOES_IT_ANYWAY, _ITS_WORDS, _WHEN_YOU_ARE_THERE, NO_NEED)), re.IGNORECASE
)

_MOST_WORDS_OF_AN_ANSWER = 9


def needs_no_call(text: str) -> bool:
    """Only if nothing beside it may be a reason: "Pus? The nurse will call you"."""
    if says_only_opening_hours(text):
        return True
    harmless = _NEEDS_ONLY_MEDICINE if _NAMES_MEDICINE.search(text) else _NEEDS_NO_CALL
    parts = sentences(_PAIN_MEDICINE.sub("_", straight_quotes(text)))
    found = [harmless.search(part) for part in parts]
    if not any(found):
        return False
    before = [part[: match.start()] if match else part for part, match in zip(parts, found)]
    rest = [harmless.sub("_", part) for part in parts]
    return not (
        any(map(_names_a_symptom, before))
        or any(map(has_a_reason, rest))
        or any(map(names_a_helper, rest))
    )


def may_send_for_help(text: str) -> bool:
    if needs_no_call(text):
        return False
    sends_for_help = any(map(_may_send_for_help, _sentences_with_their_answers(text)))
    return sends_for_help or _ends_with_a_call(text)


def names_a_helper(sentence: str) -> bool:
    return _HELPER.search(sentence) is not None


def _sentences_with_their_answers(text: str) -> list[str]:
    """ "Your cast may start to rub. Come see us." sends for help only as a whole."""
    plain = [" ".join(sentence.split()) for sentence in sentences(straight_quotes(text))]
    pairs = zip(plain, plain[1:])
    answered = [f"{first} {second}" for first, second in pairs if _is_an_answer(second)]
    return plain + answered


def _ends_with_a_call(text: str) -> bool:
    """A sentence that is only "Call." has its reason in one before it."""
    before: list[str] = []
    for sentence in sentences(straight_quotes(text)):
        if _IS_PAPERWORK.search(sentence):
            before = []
        elif _ONLY_SAYS_TO_CALL.fullmatch(sentence) and any(map(_is_a_reason_to_call, before)):
            return True
        else:
            before.append(sentence)
    return False


def _is_a_reason_to_call(sentence: str) -> bool:
    is_a_reason = names_something_wrong(sentence) or has_a_reason(sentence)
    return is_a_reason and not is_planned(sentence)


def _is_an_answer(sentence: str) -> bool:
    is_short = len(sentence.split()) <= _MOST_WORDS_OF_AN_ANSWER
    return is_short and _offers_to_look(sentence)


def _may_send_for_help(sentence: str) -> bool:
    rest = _ASKS_FOR_NOTHING.sub("_", sentence)
    return (
        names_a_helper(rest)
        and (
            has_a_reason(rest)
            or _reports_a_symptom(rest)
            or _IS_A_REASON.search(rest) is not None
            or _calls_when_it_goes_wrong(rest)
        )
        or names_something_wrong(sentence)
        and (_offers_to_look(sentence) or needs_care(sentence) and has_a_reason(sentence))
    )


def _calls_when_it_goes_wrong(sentence: str) -> bool:
    when = _WHEN_IT_GOES_WRONG.search(sentence)
    if when is None or _IS_PAPERWORK.search(sentence) or is_planned(sentence):
        return False
    return names_something_wrong(when["event"]) and _GETS_IN_TOUCH.search(sentence) is not None


def _offers_to_look(sentence: str) -> bool:
    return offers_help(sentence) and _IS_PAPERWORK.search(sentence) is None


def _reports_a_symptom(sentence: str) -> bool:
    """ "Alert your surgeon to any swelling" and "Pus? Call." give a reason without an "if"."""
    sentence = _IS_BESIDE_IT.sub("_", sentence)
    if not _names_a_symptom(sentence) or _IS_PAPERWORK.search(sentence):
        return False
    return bool(_ALARMING.search(sentence) or _SAYS_TO_CONTACT.search(sentence))


def _names_a_symptom(sentence: str) -> bool:
    return (
        names_a_sign(sentence)
        or names_something_wrong(sentence)
        or _SYMPTOM.search(sentence) is not None
    )
