"""How urgent a published page says something is, in its own words, UK numbers included."""

from __future__ import annotations

import re

from core.heading_words import ASKS_FOR_HELP
from core.warning_headings import names_warnings
from db.models import ActionLevel

_EMERGENCY = re.compile(r"\b(?:999|911)\b|\bA&E\b|\bemergency room\b|\bambulance\b", re.IGNORECASE)
_CLINIC = r"(?:us|your|the|a) ?(?:\w+ )?(?:doctor|surgeon|nurse|clinic|office|team|GP)?"
_GET_HELP = re.compile(
    r"\bNHS 111\b|\bGP\b|\bseek (?:\w+ )?(?:medical|help|care)\b|\bget (?:medical )?help\b"
    r"|\bcall (?:right away|if|when|as soon as)\b|\bplease call\b"
    rf"|\b(?:call|contact|phone|see|tell) {_CLINIC}\b"
    r"|\blet (?:us|your (?:doctor|surgeon|nurse)) know\b",
    re.IGNORECASE,
)
# "Call your surgeon's office before dentist appointments" is no warning.
_NAMES_A_REASON = re.compile(r"\b(?:if|when)\b|\bas soon as\b|\bsymptoms?\b", re.IGNORECASE)
# "Call RIGHT AWAY:" and "Let us know about:" give their reasons in the list below them.
_ASKS_FOR_HELP = re.compile(
    rf"\b(?:{ASKS_FOR_HELP}|(?:page|ring|report|reach out|let (?:us|someone))\b"
    r"|(?:be|get|been) (?:seen|checked)\b|(?:come|go) back\b|urgent care\b|a call to\b)",
    re.IGNORECASE,
)
_IS_NOT_ABOUT_A_SIGN = re.compile(  # "Call your doctor's office to schedule:"
    r"\bto (?:schedule|make|book|arrange|set up|change|cancel|pick up|learn|ask)\b"
    r"|\b(?:appointments?|refills?|prescriptions?|medicines?|medications?|bills?|insurance)\b"
    r"|\bbefore\b|\bwhen you (?:can|may|will)\b|\b(?:whether|how)\b",
    re.IGNORECASE,
)
_ENDS_A_SENTENCE = re.compile(r"[.!][”\"’)]*$")
_LIST_MARK = "- "
_RIGHT_AWAY = re.compile(
    r"\b(?:right away|straight away|immediately|urgent\w*|as soon as you)\b", re.IGNORECASE
)
# A line to call when it can't wait, so both "call us" and "call us right away" fit it.
_MAY_BE_URGENT = re.compile(r"\bNHS 111\b", re.IGNORECASE)


def urgency_of(passage: str) -> ActionLevel:
    """What a passage tells the patient to do about a symptom."""
    if _EMERGENCY.search(passage):
        return ActionLevel.call_911
    if _GET_HELP.search(passage) and _NAMES_A_REASON.search(passage):
        return ActionLevel.call_clinic
    if any(map(opens_a_list_of_signs, passage.splitlines())):
        return ActionLevel.call_clinic
    return ActionLevel.none


def opens_a_list_of_signs(row: str) -> bool:
    """ "Call RIGHT AWAY:" and "When to call", which name no reason themselves."""
    if row.startswith(_LIST_MARK) or _ENDS_A_SENTENCE.search(row):
        return False
    return names_warnings(row) or asks_for_help(row)


def asks_for_help(text: str) -> bool:
    """ "Contact the office with any bleeding", unlike "Call your surgeon's office before"."""
    is_a_call = _ASKS_FOR_HELP.search(text) is not None
    return is_a_call and not _IS_NOT_ABOUT_A_SIGN.search(text)


def changes_how_soon(line: str, passage: str) -> bool:
    """ "Call us right away" where the passage doesn't say so, or "call us" where it does."""
    is_urgent, says_urgent = _RIGHT_AWAY.search(passage), _RIGHT_AWAY.search(line)
    if says_urgent:
        return not (is_urgent or _MAY_BE_URGENT.search(passage))
    return is_urgent is not None
