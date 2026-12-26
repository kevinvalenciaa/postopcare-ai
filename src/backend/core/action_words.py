"""What a line's own words tell the patient to do: get emergency care, or call the clinic.

"Get help if you feel faint" counts as a call to the clinic: it sends the patient for help, and
only the words "911" or "emergency room" can mean more.
"""

from __future__ import annotations

import re
from typing import Optional

from core.checks.warning_signs import names_a_sign
from core.help_sentences import sends_for_help
from core.warning_headings import is_listed_as_a_warning
from core.wording import straight_quotes
from db.models import ActionLevel

_EMERGENCY_CARE = (
    r"(?:emergency (?:room|department|dept|care|center|services?)|(?-i:\bER\b|\bED\b|\bE\.R\.))"
)
_SENDS_TO_EMERGENCY_CARE = re.compile(
    r"\b(?:call(?:ing)?|dial(?:ing)?|phone) (?:for )?(?:9-1-1|911|an ambulance)\b"
    r"|\b911\b"
    r"|\b(?:go|get|come|head|return|report|proceed|visit|seek|taken|take \w+)\b"
    rf"[^.;:]{{0,40}}?{_EMERGENCY_CARE}"
    r"|\b(?:get|seek) emergency (?:help|care|treatment)\b",
    re.IGNORECASE,
)
_PHONE_NUMBER = r"\(?\b\d{3}\)?[-. ] ?\d{3,4}\b"
_CLINIC = (
    r"\b(?:us|office|clinic|surgeon|doctor|physician|nurse|provider|team|hospital|practice)s?\b"
    rf"|\bDr\.|{_PHONE_NUMBER}"
)
_SAYS_TO_CALL = re.compile(
    rf"\b(?:call|phone|contact|notify|tell|text|message|page)\b[^.;]{{0,40}}?(?:{_CLINIC})"
    r"|\bcall (?:right away|immediately|at once|if|for|when|with)\b"
    r"|\bwhen to (?:call|phone)\b"
    r"|\blet us know\b",
    re.IGNORECASE,
)
# "Do not call 911 for refills" and "If you go to the emergency room, bring this sheet".
_TAKES_IT_BACK = re.compile(
    r"\b(?:do not|don't|never|not|no need to|not need to|don't need to|don't have to|if you)\s+$",
    re.IGNORECASE,
)


def sends_to_emergency_care(text: str) -> bool:
    return _orders(_SENDS_TO_EMERGENCY_CARE, text)


def says_to_call_the_clinic(text: str) -> bool:
    return _orders(_SAYS_TO_CALL, text) or sends_for_help(text)


def _orders(pattern: re.Pattern[str], text: str) -> bool:
    plain = " ".join(straight_quotes(text).split())
    return any(
        not _TAKES_IT_BACK.search(plain[: match.start()]) for match in pattern.finditer(plain)
    )


_SAYS_NORMAL = re.compile(
    r"\b(?:normal|common|expected|nothing to worry about)\b"
    r"|\byou (?:may|might|will|could) (?:\w+ )?(?:feel|have|notice|see)\b",
    re.IGNORECASE,
)
_SAYS_NOT_NORMAL = re.compile(
    r"\b(?:not|isn't|never) (?:\w+ )?(?:normal|common|expected)\b", re.IGNORECASE
)


def action_level_of(text: str, suggested: Optional[ActionLevel]) -> ActionLevel:
    """What the line's own words tell the patient to do about a symptom.

    Only the words can file a line under 911. What someone suggests decides between the two
    readings of a line such as "Call us with questions".
    """
    if sends_to_emergency_care(text):
        return ActionLevel.call_911
    if is_listed_as_a_warning(text) or sends_for_help(text):
        return ActionLevel.call_clinic
    if says_to_call_the_clinic(text):
        is_no_warning = suggested is ActionLevel.none and not names_a_sign(text)
        return ActionLevel.none if is_no_warning else ActionLevel.call_clinic
    if suggested is ActionLevel.normal and _says_it_is_normal(text):
        return ActionLevel.normal
    return ActionLevel.none


def _says_it_is_normal(text: str) -> bool:
    plain = straight_quotes(text)
    return bool(_SAYS_NORMAL.search(plain)) and not _SAYS_NOT_NORMAL.search(plain)
