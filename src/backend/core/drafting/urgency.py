"""How urgent a published page says something is, in its own words, UK numbers included."""

from __future__ import annotations

import re

from db.models import ActionLevel

_EMERGENCY = re.compile(
    r"\b(?:999|911)\b|\bA&E\b|\bemergency room\b|\bambulance\b", re.IGNORECASE
)
_CLINIC = r"(?:us|your|the|a) ?(?:\w+ )?(?:doctor|surgeon|nurse|clinic|office|team|GP)?"
_GET_HELP = re.compile(
    r"\bNHS 111\b|\bGP\b|\bseek (?:\w+ )?(?:medical|help|care)\b|\bget (?:medical )?help\b"
    r"|\bcall (?:right away|if|when|as soon as)\b|\bplease call\b"
    rf"|\b(?:call|contact|phone|see|tell) {_CLINIC}\b"
    r"|\blet (?:us|your (?:doctor|surgeon|nurse)) know\b",
    re.IGNORECASE,
)
# "Call your surgeon's office before dentist appointments" is no warning.
_NAMES_A_REASON = re.compile(
    r"\b(?:if|when)\b|\bas soon as\b|\bsymptoms?\b", re.IGNORECASE
)
_RIGHT_AWAY = re.compile(
    r"\b(?:right away|straight away|immediately|urgent\w*|as soon as you)\b",
    re.IGNORECASE,
)
# A line to call when it can't wait, so both "call us" and "call us right away" fit it.
_MAY_BE_URGENT = re.compile(r"\bNHS 111\b", re.IGNORECASE)


def urgency_of(passage: str) -> ActionLevel:
    """What a passage tells the patient to do about a symptom."""
    if _EMERGENCY.search(passage):
        return ActionLevel.call_911
    if _GET_HELP.search(passage) and _NAMES_A_REASON.search(passage):
        return ActionLevel.call_clinic
    return ActionLevel.none


def changes_how_soon(line: str, passage: str) -> bool:
    """ "Call us right away" where the passage doesn't say so, or "call us" where it does."""
    is_urgent, says_urgent = _RIGHT_AWAY.search(passage), _RIGHT_AWAY.search(line)
    if says_urgent:
        return not (is_urgent or _MAY_BE_URGENT.search(passage))
    return is_urgent is not None
