"""Lines that may send the patient for help, in words that core.help_sentences doesn't know.

"Give us a ring if your bandage gets soaked" gives a reason beside someone who can help. "If you
have swelling, raise your leg" names nobody. Any doubt counts as a call for help, since a warning
that isn't on "Get help" can hurt someone. A reviewer can move a line that is there by mistake.
"""

from __future__ import annotations

import re

from core.checks.warning_signs import names_a_sign
from core.help_sentences import CLINICIAN, has_a_reason
from core.one_rule import SYMPTOM
from core.wording import sentences, straight_quotes

_CARE_TEAM = rf"(?:(?:care )?{CLINICIAN}s?|office|clinic|practice|hospital|urgent care|nurse line)"
_NOT_FOR_HEALTH = (
    r"(?:you\b|(?:(?:your|the|an?|for|out|of) )*(?:pharmacy|insur\w+|employer|boss|work|school"
    r"|store|friend|family|relative|ride|cab|taxi|airline)\b)"
)
_CONTACTS = (
    rf"(?:\b(?:call|dial|ring|contact(?! lens)|notify|alert)(?:ing)?\b(?! {_NOT_FOR_HEALTH})"
    r"|\b(?:phone|text|message|page) (?:the|us|our|your)\b)"
)
_HELPER = re.compile(
    rf"{_CONTACTS}|\b(?:us|we|{_CARE_TEAM}|my ?chart|portal|988|poison control|hotline"
    r"|(?:be|get|been) (?:seen|checked|looked at|examined)|(?:see|tell) some(?:one|body)"
    r"|medical (?:help|care|attention|treatment|advice))\b"
    r"|\b(?:do not|don't) wait\b[^.;:]* (?:visit|appointment)\b"
    r"|\b(?:come|get|bring \w+)(?: right| straight| back)? in(?! (?:the|an?|your|and)\b)\b"
    r"|\(?\b\d{3}\)?[-. ] ?\d{3,4}\b",
    re.IGNORECASE,
)
_SAYS_TO_CONTACT = re.compile(_CONTACTS, re.IGNORECASE)
_IS_A_REASON = re.compile(rf"\breasons? to {_CONTACTS}", re.IGNORECASE)

_SYMPTOM = re.compile(rf"\b(?:{SYMPTOM}|falls?|problems?)\b", re.IGNORECASE)
_ALARMING = re.compile(
    r"\b(?:any|new|sudden\w*|wors\w+|severe|over|above|higher)\b", re.IGNORECASE
)
_IS_PAPERWORK = re.compile(
    r"\b(?:refills?|prescriptions?|appointments?|visits?|questions?|bills?|records?|medic\w+|pills?"
    r"|drugs?|allerg\w+)\b",
    re.IGNORECASE,
)

# "Do not go to bed with a fever without calling us" asks for a call.
_NO_NEW_STEP = (
    r"(?: (?!(?:and|but|or|then|without|before|until|no|call\w*|tell\w*)\b)[\w'-]+)*? "
)

_ALREADY_DONE = (  # "if we operated on your right foot", unlike "a doctor is needed"
    r"(?:(?!need|requir)\w+ed|had to|did|put|gave|told|said|took|cut|left|made|sent|set|sewed|found"
    r"|broke)\b"
)

# A helper that the patient doesn't have to ask.
_DOES_IT_ANYWAY = (  # "The nurse will check your cut", "the pills your surgeon gave you"
    rf"\b(?:we|{_CARE_TEAM})(?:'ve|'ll)? (?:(?:has|have|had|already|also|only) )*"
    r"(?:(?:will|may|might)\b(?! (?:want|need|see you))|can\b(?! (?:help|see|check|look|treat))"
    rf"|{_ALREADY_DONE}|gives?\b|tells?\b|says?\b|asks\b"
    r"|(?:prescrib|suggest|recommend|advise|approve|allow|place|use|remove|show|clear|decide)\w*)"
)
_ITS_WORDS = (  # "your surgeon's instructions", "the sheet from the clinic"
    rf"\b(?:{_CARE_TEAM}(?:'s)?|our) (?:orders?|instructions?|advice|directions|approval|permission"
    r"|ok(?:ay)?|website|bill)\b"
    rf"|(?<!advice )(?<!help )(?<!care )\bfrom (?:(?:the|your|our) )?{_CARE_TEAM}\b"
    rf"|(?<!stop )(?<!come )(?<!drop )\bby (?:(?:the|your|our) )?{_CARE_TEAM}\b"
)
_WHEN_YOU_ARE_THERE = (  # "Do not drive until you see your surgeon"
    r"\b(?:if|when|before|until|after|once|unless) you(?: \w+){0,2}?"
    r" (?:go|come|see|seen|visit|leave|talk|speak|check|are|arrive)"
    rf"(?: (?:back|to|with|at|in|from|the|your|our|a|an|emergency))* (?:us|{_CARE_TEAM})\b"
    rf"|^(?:please |always )?(?:bring|show|give) (?:it|this|these){_NO_NEW_STEP}"
    rf"(?:us|{_CARE_TEAM})\b"
    r"(?!.*\b(?:if|when|whenever|for|in case)\b)"
)
_NO_NEED = (  # "Do not come to the clinic if you have a cold"
    r"\b(?:do not|don't|never|no need to|(?:not|don't) (?:need|have) to)"
    rf" (?:call|see|contact|go|come){_NO_NEW_STEP}(?:us|{_CARE_TEAM})\b(?!.*\bunless\b)"
)
_ASKS_FOR_NOTHING = re.compile(
    "|".join((_DOES_IT_ANYWAY, _ITS_WORDS, _WHEN_YOU_ARE_THERE, _NO_NEED)),
    re.IGNORECASE,
)


def may_send_for_help(text: str) -> bool:
    plain = straight_quotes(text)
    return any(
        _may_send_for_help(" ".join(sentence.split())) for sentence in sentences(plain)
    )


def _may_send_for_help(sentence: str) -> bool:
    rest = _ASKS_FOR_NOTHING.sub("_", sentence)
    names_a_helper = _HELPER.search(rest) is not None
    return names_a_helper and (
        has_a_reason(rest)
        or _reports_a_symptom(rest)
        or _IS_A_REASON.search(rest) is not None
    )


def _reports_a_symptom(sentence: str) -> bool:
    """ "Alert your surgeon to any swelling" and "Pus? Call." give a reason without an "if"."""
    names_a_symptom = names_a_sign(sentence) or _SYMPTOM.search(sentence) is not None
    if not names_a_symptom or _IS_PAPERWORK.search(sentence):
        return False
    return bool(_ALARMING.search(sentence) or _SAYS_TO_CONTACT.search(sentence))
