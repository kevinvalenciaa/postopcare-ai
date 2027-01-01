"""Lines that say nothing but to take the medicine before the pain gets bad.

They name bad pain and tell patients not to wait, but they send nobody for help. Any other word in
the line may be a reason to call: "Do not wait until the pain spreads to your chest".
"""

from __future__ import annotations

import re

from core.wording import sentences, straight_quotes

_MEDICINE = (
    r"(?:(?:your|the|this|these|any) )?(?:next )?(?:pain )?"
    r"(?:medicines?|medications?|pills?|tablets?|relievers?|killers?|painkillers?|dose)"
)
_NAMES_MEDICINE = re.compile(rf"\b{_MEDICINE}\b", re.IGNORECASE)
_IT = rf"(?:{_MEDICINE}|it|them)"
_BAD = r"(?:(?:very|too|really|so) )?(?:bad|worse|severe|intense|strong)"
_PAIN_IS_BAD = (
    rf"(?:(?:the |your )?pain (?:is|gets|becomes|to (?:be|get|become)) {_BAD}"
    r"|(?:the |your )?pain (?:starts|comes back|to start|to come back)"
    r"|you(?:'re| are) in (?:(?:bad|severe) )?pain|it hurts|(?:the )?pain)"
)
_BEFORE = rf"before (?:{_PAIN_IS_BAD}|(?:the|your) (?:nerve )?block wears off|bed(?:time)?)"
_DO_NOT_WAIT = (
    rf"(?:do not|don't|never) wait (?:for|until) {_PAIN_IS_BAD}"
    rf"(?: (?:to take|before (?:you take|taking)) {_IT})?"
)
_HOW = (
    r"(?:on time|on schedule|regularly|early|with food|around the clock"
    r"|(?:as|the way) (?:prescribed|directed|needed|told)|at the first sign of pain"
    rf"|every \d+(?: (?:to|or) \d+)? hours|{_BEFORE})"
)
_TAKE_IT = rf"(?:(?:please|always) )?take {_IT}(?:,? {_HOW})*"
_STEP = rf"(?:{_TAKE_IT}|{_DO_NOT_WAIT})"
_ONLY_THAT = re.compile(rf"\W*{_STEP}(?:[,;]?(?: and| so)? {_STEP})*\W*", re.IGNORECASE)


def says_only_to_take_medicine_early(text: str) -> bool:
    """Not if it names no medicine: "Do not wait until the pain is bad" may mean to call."""
    plain = " ".join(straight_quotes(text).split())
    names_medicine = _NAMES_MEDICINE.search(plain) is not None
    return names_medicine and all(map(_ONLY_THAT.fullmatch, sentences(plain)))
