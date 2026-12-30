"""Find details in a pasted sheet that could identify a patient: emails, dates, record numbers,
and labels such as "Patient name:".

Code can't tell a patient's date from "Revised March 2026", so a person decides. A name without
a label isn't found.
"""

from __future__ import annotations

import re
from collections import Counter
from enum import StrEnum, auto
from typing import Iterable

from pydantic import BaseModel, ConfigDict


class DetailKind(StrEnum):
    label = auto()
    record_number = auto()
    email = auto()
    date = auto()


class PatientDetail(BaseModel):
    """What was found, with the words on each side. A confirmation has to repeat all of it."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: DetailKind
    text: str
    before: str
    after: str


_CONTEXT_LENGTH = 30

_LABEL = r"""
    \b(?:patient|pt)(?:['’]?s)?\.?\ (?:full\ |first\ |last\ )?(?:name|signature|address|phone|id)\b
    |\bname\ of\ patient\b
    |\b(?:dob|mrn|ssn|csn)\b | \bd\.o\.b\.? | \bdate\ of\ birth\b | \bbirth\ ?date\b
    |(?:^|\t|\ {2})(?:patient|pt|name|first\ name|last\ name|full\ name)\ ?:
"""
# A label's value ends where a form leaves a gap, or where the next label starts.
_LABELLED = rf"(?:{_LABEL})(?:(?!\t|\ {{3}}|{_LABEL}).)*"

_RECORD_NUMBER = r"""
    \b(?:record|chart|account|acct|encounter|case|visit)\.?\ ?(?:number|no\b\.?|id|\#)\s?[:\#]?
        \s?[a-z]{0,3}-?\d[\d-]{2,}
    |(?<![\d-])\d{3}-\d{2}-\d{4}(?![\d-])            # a Social Security number
    |\b[a-z]{1,3}-?\d{6,}\b
    |(?<![\d.-])(?:\d{8,9}|\d{12,})(?![\d-])         # not 7, 10 or 11 digits: a phone number
"""

_EMAIL = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"

_MONTH_NAME = r"""(?:
    jan(?:uary)?|feb(?:ruary)?|(?-i:Mar(?:ch)?|MAR(?:CH)?)|apr(?:il)?|(?-i:May|MAY)|june?|july?
    |aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?"""
_MONTH = r"(?:0?[1-9]|1[0-2])"
_DAY = r"(?:0?[1-9]|[12]\d|3[01])"
_NTH = rf"{_DAY}(?:st|nd|rd|th)?\b"
_YEAR = r"(?:19|20)\d{2}\b"
_A_UNIT = r"\ ?-?(?:tab|tablets?|pills?|caps?|cups?|doses?|hours?|inch|mg|ml|lbs?|pounds?|times|pain)\b"
_WEEKDAY = r"(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?"
_DATE_CUE = (
    rf"(?:on|by|until|before|after|from|date|visit|appointment|surgery|{_WEEKDAY})"
)
_NUMERIC_DAY = rf"(?:{_MONTH}\ ?[/.-]\ ?{_DAY}|{_DAY}\ ?[/.-]\ ?{_MONTH})"
_DATE = rf"""
    (?<![\d/.-]){_NUMERIC_DAY}\ ?[/.-]\ ?(?:{_YEAR}|\d{{2}}\b)(?![/.-]?\d)
    |(?<!\d){_YEAR}[/.-]{_MONTH}[/.-]{_DAY}\b
    |(?<![\d/]){_MONTH}/{_YEAR}
    |\b{_MONTH_NAME}\ {_NTH}(?!{_A_UNIT})(?:,?\ {_YEAR})?
    |\b{_NTH}(?:\ of)?[\ -]{_MONTH_NAME}(?:,?[\ -]{_YEAR})?
    |\b{_MONTH_NAME},?\ {_YEAR}
    # Alone, 1/2 can be a tablet and 10/10 a pain score.
    |\b{_DATE_CUE}[:,]?\ (?P<short>{_MONTH}/{_DAY})\b(?!/|{_A_UNIT})
"""

_PATTERNS = {
    kind: re.compile(pattern, re.IGNORECASE | re.VERBOSE | re.MULTILINE)
    for kind, pattern in {
        DetailKind.label: _LABELLED,
        DetailKind.record_number: _RECORD_NUMBER,
        DetailKind.email: _EMAIL,
        DetailKind.date: _DATE,
    }.items()
}


def find_patient_details(text: str) -> tuple[PatientDetail, ...]:
    """Every detail in the order of the text, each place it appears."""
    text = text.replace("\u00a0", " ")
    found: list[tuple[int, int, DetailKind]] = []
    for kind, pattern in _PATTERNS.items():
        for match in pattern.finditer(text):
            start, end = match.span("short") if _is_short_date(match) else match.span()
            if not any(
                start < other_end and other < end for other, other_end, _ in found
            ):
                found.append((start, end, kind))
    return tuple(_detail(text, *place) for place in sorted(found))


def without_confirmed(
    found: Iterable[PatientDetail], confirmed: Iterable[PatientDetail]
) -> tuple[PatientDetail, ...]:
    """The details nobody has confirmed yet. One confirmation covers one place in the text."""
    covered = Counter(confirmed)
    left = []
    for detail in found:
        if covered[detail]:
            covered[detail] -= 1
        else:
            left.append(detail)
    return tuple(left)


def _is_short_date(match: re.Match[str]) -> bool:
    return match.groupdict().get("short") is not None


def _detail(text: str, start: int, end: int, kind: DetailKind) -> PatientDetail:
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    line_end = len(text) if line_end == -1 else line_end
    return PatientDetail(
        kind=kind,
        text=text[start:end].strip(),
        before=text[max(line_start, start - _CONTEXT_LENGTH) : start].lstrip(),
        after=text[end : min(line_end, end + _CONTEXT_LENGTH)].rstrip(),
    )
