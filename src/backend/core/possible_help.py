"""Lines that may send the patient for help, in words that core.help_sentences doesn't know.

"Give us a ring if your bandage gets soaked" gives a reason beside someone who can help. "If you
have swelling, raise your leg" names nobody. Any doubt counts as a call for help, since a warning
that isn't on "Get help" can hurt someone. A reviewer can move a line that is there by mistake.
"""

from __future__ import annotations

import re

from core.checks.warning_signs import names_a_sign
from core.help_sentences import CLINICIAN
from core.one_rule import SYMPTOM
from core.reasons_for_help import has_a_reason
from core.something_wrong import names_something_wrong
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
    "|".join((_DOES_IT_ANYWAY, _ITS_WORDS, _WHEN_YOU_ARE_THERE, _NO_NEED)), re.IGNORECASE
)


# Care that nobody gets at home, for "If your leg gives way, you need an X-ray that day".
_CARE = (
    r"(?:x-?rays?|(?:CT|MRI)(?: scans?)?|scans?|ultrasounds?|blood tests?|exams?|new (?:stitches|cast"
    r"|splint))"
)
_NEEDS_CARE = re.compile(
    rf"\b(?:needs?|requires?|should (?:have|get)|must (?:have|get)|have to (?:have|get)) (?:\w+ )?{_CARE}\b"
    rf"|\b{_CARE}\b[^.;:]* (?:is|are) needed\b"
    r"|\b(?:needs?|has|have|should|must)(?: to)? be (?:fixed|repaired|opened|reset|redone|drained"
    r"|flushed|trimmed|re-?stitched|stitched|examined|seen|(?<!bandage has to be )replaced)\b",
    re.IGNORECASE,
)
# Somebody who can help without a visit that was planned before.
_THE_CLINIC = rf"(?:(?:the|our|your) (?:\w+ )?{_CARE_TEAM})"
_OFFERS_HELP = re.compile(
    r"\bsame[- ]day\b|\bwalk-?ins?\b|\bopenings\b|\bdoor is (?:\w+ )?open\b"
    r"|\b(?:come|stop|drop|swing|walk) (?:see|by|in|over)\b|\b(?:see|call|text) us\b"
    r"|\b(?:let|have) (?:us|the nurse|our nurses?|someone here) (?!know\b)\w+"
    rf"|\b(?:{_THE_CLINIC}|we) (?:can|will|wants?|has to|have to|needs? to|is|are|takes?|keeps?) "
    r"(?:see|help|look|fix|repair|replace|clear|loosen|reset|put on|sew|close|open|a call|to know"
    r"|to see|to hear|on the phone|here|walk-?ins)\b"
    rf"|\b(?:should|must|needs? to|has to|have to) (?:[\w-]+ ){{1,4}}?(?:at|by|to) (?:us\b|{_THE_CLINIC})",
    re.IGNORECASE,
)
_IS_PLANNED = re.compile(
    r"\b(?:at|to|for|until|before) (?:your|the|each|every|a) (?:[\w-]+ ){0,2}"
    r"(?:visit|appointment|check-?up)s?\b"
    r"|\b(?:in|after|within|for) (?:about )?(?:\d+|an?|one|two|three|four|five|six|eight|ten|twelve)"
    r"(?:(?: to |-| or )\w+)? (?:days?|weeks?|months?|years?)\b",
    re.IGNORECASE,
)
_MOST_WORDS_OF_AN_ANSWER = 9


def may_send_for_help(text: str) -> bool:
    return any(map(_may_send_for_help, _sentences_with_their_answers(text)))


def _sentences_with_their_answers(text: str) -> list[str]:
    """ "Your cast may start to rub. Come see us." sends for help only as a whole."""
    plain = [" ".join(sentence.split()) for sentence in sentences(straight_quotes(text))]
    pairs = zip(plain, plain[1:])
    return plain + [f"{first} {second}" for first, second in pairs if _is_an_answer(second)]


def _is_an_answer(sentence: str) -> bool:
    is_short = len(sentence.split()) <= _MOST_WORDS_OF_AN_ANSWER
    return is_short and _offers_help(sentence)


def _may_send_for_help(sentence: str) -> bool:
    rest = _ASKS_FOR_NOTHING.sub("_", sentence)
    names_a_helper = _HELPER.search(rest) is not None
    return (
        names_a_helper
        and (
            has_a_reason(rest)
            or _reports_a_symptom(rest)
            or _IS_A_REASON.search(rest) is not None
        )
        or _gets_care_for_a_reason(sentence)
        or _offers_help(sentence) and names_something_wrong(sentence)
    )


def _gets_care_for_a_reason(sentence: str) -> bool:
    needs_care = _NEEDS_CARE.search(sentence) and not _IS_PLANNED.search(sentence)
    return bool(needs_care) and has_a_reason(sentence) and names_something_wrong(sentence)


def _offers_help(sentence: str) -> bool:
    is_no_offer = _IS_PLANNED.search(sentence) or _IS_PAPERWORK.search(sentence)
    return _OFFERS_HELP.search(sentence) is not None and not is_no_offer


def _reports_a_symptom(sentence: str) -> bool:
    """ "Alert your surgeon to any swelling" and "Pus? Call." give a reason without an "if"."""
    sentence = _IS_BESIDE_IT.sub("_", sentence)
    names_a_symptom = names_a_sign(sentence) or _SYMPTOM.search(sentence) is not None
    if not names_a_symptom or _IS_PAPERWORK.search(sentence):
        return False
    return bool(_ALARMING.search(sentence) or _SAYS_TO_CONTACT.search(sentence))
