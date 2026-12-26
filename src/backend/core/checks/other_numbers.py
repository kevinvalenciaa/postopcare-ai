"""A phone number in a line that is neither of the clinic's two.

"Get help" shows such a line beside both numbers, so a patient could see three. That can be right,
since a pharmacy or a nurse line has its own number. The clinician decides.
"""

from __future__ import annotations

import re
from typing import Iterator, NamedTuple

from core.checks.findings import Kind, Need, Problem, key_for
from core.checks.guide import CheckedGuide, Line

_DASH = r"[-‐‑–.]"
_AREA_CODE = rf"(?:\+?1[-‐‑–. ]?)?(?:\([2-9]\d\d\)\s*|[2-9]\d\d(?:{_DASH}|[ /]))"
# "(402) 555-0142", "402.555.0142", "4025550142" and "555-0142". Seven digits need a dash or a
# dot, since "200 1400" can be part of an address. "500-1000 mg" is an amount.
_NUMBER = (
    rf"(?<![\d-])(?:{_AREA_CODE}[2-9]\d\d[-‐‑–. ]\d{{4}}|[2-9]\d{{9}}|[2-9]\d\d{_DASH}\d{{4}})"
    r"(?![\d-]|\s*(?:mg|mcg|ml|units?|steps?|calories)\b)"
)
# Nobody calls a fax, so its number is matched without a name.
_PHONE_NUMBER = re.compile(rf"\bfax\b[^\d.;\n]*{_NUMBER}|(?P<number>{_NUMBER})", re.IGNORECASE)
_EXTENSION = re.compile(r"(?:ext|x|#).*", re.IGNORECASE)

_WITH_AREA_CODE = 10
_WITHOUT_AREA_CODE = 7
_POISON_CONTROL = "8002221222"


class _Mention(NamedTuple):
    line: Line
    sentence: str
    number: str

    @property
    def digits(self) -> str:
        return _digits(self.number)


def check(guide: CheckedGuide) -> Iterator[Problem]:
    clinic_numbers = [
        _digits(phone or "") for phone in (guide.daytime_phone, guide.after_hours_phone)
    ]
    if not all(clinic_numbers):
        return  # that is already a problem, and the number in the line may be the one to fill in
    known = [*clinic_numbers, _POISON_CONTROL]
    others = [
        mention
        for mention in _mentions(guide)
        if not any(_is_same_number(mention.digits, number) for number in known)
    ]
    for number, mentions in _by_number(others).items():
        yield Problem(
            key=key_for(Kind.other_number, number),
            kind=Kind.other_number,
            message=_message(mentions),
            needs=(Need.number_to_call,),
            lines=tuple(dict.fromkeys(mention.line.statement for mention in mentions)),
        )


def _mentions(guide: CheckedGuide) -> Iterator[_Mention]:
    for line in guide.lines:
        for sentence in line.sentences:
            for match in _PHONE_NUMBER.finditer(sentence):
                if match["number"]:
                    yield _Mention(line, sentence, match["number"])


def _by_number(mentions: list[_Mention]) -> dict[str, list[_Mention]]:
    """Group "555-0142" with "(402) 555-0142", but not that one with "(712) 555-0142"."""
    full_numbers = [m.digits for m in mentions if len(m.digits) == _WITH_AREA_CODE]
    groups: dict[str, list[_Mention]] = {}
    for mention in mentions:
        same = (number for number in full_numbers if _is_same_number(mention.digits, number))
        groups.setdefault(next(same, mention.digits), []).append(mention)
    return groups


def _digits(phone: str) -> str:
    """The digits to compare, without an extension or the 1 in front of an area code."""
    digits = re.sub(r"\D", "", _EXTENSION.sub("", phone))
    return digits.removeprefix("1") if len(digits) > _WITH_AREA_CODE else digits


def _is_same_number(one: str, other: str) -> bool:
    """Whether two numbers are the same, though one may lack its area code."""
    if _WITHOUT_AREA_CODE in (len(one), len(other)):
        return one[-_WITHOUT_AREA_CODE:] == other[-_WITHOUT_AREA_CODE:]
    return one == other


def _message(mentions: list[_Mention]) -> str:
    first = mentions[0]
    lines = {mention.line for mention in mentions}
    opening = f"“{first.sentence}” gives" if len(lines) == 1 else f"{len(lines)} lines give"
    return f"{opening} {first.number}, which isn’t the daytime or the after-hours number."
