"""What a line's own words tell the patient to do: get emergency care, or call the clinic.

"Get help if you feel faint" counts as a call to the clinic: it sends the patient for help, and
only words that name emergency care can mean more.
"""

from __future__ import annotations

import re
from typing import Optional

from core.checks.warning_signs import names_a_sign
from core.emergency_care import names_emergency_care, sends_to_emergency_care
from core.help_sentences import sends_for_help
from core.possible_help import may_send_for_help
from core.warning_headings import is_listed_as_a_warning
from core.wording import straight_quotes
from db.models import ActionLevel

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
# "You don't need to call us about bruises".
_TAKES_IT_BACK = re.compile(
    r"\b(?:do not|don't|never|not|no need to|not need to|don't need to|don't have to|if you)\s+$",
    re.IGNORECASE,
)


def asks_for_help(text: str) -> bool:
    """Whether a line sends the patient for help, or may."""
    return names_emergency_care(text) or may_send_for_help(text) or says_to_call_the_clinic(text)


def gives_a_reason_to_get_help(text: str) -> bool:
    """ "Call us if you have a fever", unlike "Call us with questions"."""
    return names_emergency_care(text) or may_send_for_help(text) or sends_for_help(text)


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
    """The group for a line that no reviewer has filed yet. Any doubt is for getting help.

    Only the words can file a line under 911. If someone suggests that a line is about getting
    help, it is at least under "Call us", even if its words don't show it.
    """
    if names_emergency_care(text):
        return ActionLevel.call_911
    is_about_help = suggested in (ActionLevel.call_clinic, ActionLevel.call_911)
    if is_about_help or may_send_for_help(text):
        return ActionLevel.call_clinic
    return least_urgent_level(text, suggested)


def least_urgent_level(text: str, chosen: Optional[ActionLevel]) -> ActionLevel:
    """The least urgent group that the words leave a reviewer.

    The choice decides between the two readings of a line such as "Call us with questions".
    """
    if sends_to_emergency_care(text):
        return ActionLevel.call_911
    if is_listed_as_a_warning(text) or sends_for_help(text):
        return ActionLevel.call_clinic
    if says_to_call_the_clinic(text):
        is_no_warning = chosen is ActionLevel.none and not names_a_sign(text)
        return ActionLevel.none if is_no_warning else ActionLevel.call_clinic
    if chosen is ActionLevel.normal and _says_it_is_normal(text):
        return ActionLevel.normal
    return ActionLevel.none


def _says_it_is_normal(text: str) -> bool:
    plain = straight_quotes(text)
    return bool(_SAYS_NORMAL.search(plain)) and not _SAYS_NOT_NORMAL.search(plain)
