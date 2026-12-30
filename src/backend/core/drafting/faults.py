"""Why a line that the model wrote is dropped before anyone sees it.

The rules compare the line with its passage. They can't tell whether the advice is right, and a
wording that says something else in the passage's own words gets through. So a person still has to
read each line beside its passage.
"""

from __future__ import annotations

import re
from enum import StrEnum, auto
from typing import Callable, Optional

from core.checks import Kind, differences_from_source
from core.checks.guide import CheckedGuide, Line
from core.checks.medicines import mentions_in
from core.checks.subjects import Subject
from core.checks.warning_signs import URGENCY, needs_911
from core.checks.wrong_country import uk_terms
from core.drafting.same_meaning import shared_words
from core.drafting.urgency import changes_how_soon, urgency_of
from core.quantities import sets_a_limit, vague_lengths
from core.wording import donts, straight_quotes
from db.models import ActionLevel, Topic


class Fault(StrEnum):
    no_such_piece = auto()
    several_pages = auto()  # a line has one source, so it can credit only one
    exact_words = (
        auto()
    )  # new wording, or a shortened quote, where the terms don't allow it
    wrong_country = auto()
    medicine = auto()
    surgeons_limit = auto()
    urgency = auto()
    changed_number = auto()
    dropped_dont = auto()
    other_subject = auto()  # its passage is about something else


def fault_in(line: Line, guide: CheckedGuide) -> Optional[Fault]:
    """The first rule that a line breaks. Its passage is already known to be on the page."""
    broken = (fault for fault, breaks in _RULES if breaks(line))
    return (
        next(broken, None)
        or _difference_from_source(line, guide)
        or _about_something_else(line)
    )


_FAULT_OF = {
    Kind.changed_number: Fault.changed_number,
    Kind.dropped_dont: Fault.dropped_dont,
    Kind.medicine: Fault.medicine,
    Kind.source_rights: Fault.exact_words,
    Kind.quote: Fault.exact_words,
}


def _difference_from_source(line: Line, guide: CheckedGuide) -> Optional[Fault]:
    return next(
        (_FAULT_OF[each.kind] for each in differences_from_source(line, guide)), None
    )


def _has_a_uk_term(line: Line) -> bool:
    return any(True for sentence in line.sentences for _ in uk_terms(sentence))


_MEDICINE = (
    r"(?:medicines?|medications?|meds|pain ?killers?|pain relievers?|pills?|tablets?|capsules?"
    r"|doses?|opioids?|narcotics?|antibiotics?|steroids?|laxatives?|(?:stool )?softeners?"
    r"|(?:blood )?thinners?|anticoagulants?|anti-?inflammator\w+)"
)
# "Take pain medicine", unlike "Don't drink alcohol while you take pain medicine".
_ORDERS_A_MEDICINE = re.compile(
    r"(?:^|[.;:,(]\s*|\b(?:and|or|then|please|to|can|may|should|must|not|don't|never|avoid|keep"
    r"|also|just)\s+)(?:tak(?:e|ing)|us(?:e|ing)|try|start\w*|stop\w*|skip\w*|finish\w*"
    rf"|continu\w+|restart\w*|resum\w+|ask for)\b[^.;]{{0,40}}?\b{_MEDICINE}\b",
    re.IGNORECASE,
)


def _decides_on_a_medicine(line: Line) -> bool:
    return bool(
        line.statement.topic is Topic.medicines
        or mentions_in(line.text)
        or _ORDERS_A_MEDICINE.search(straight_quotes(line.text))
    )


_SET_BY_THE_SURGEON = {
    Subject.lifting,
    Subject.driving,
    Subject.getting_wet,
    Subject.bathing,
    Subject.work,
    Subject.desk_work,
    Subject.physical_work,
    Subject.strenuous,
}
_ALLOWS_OR_DELAYS = re.compile(
    r"\b(?:may|can|ok|okay|fine|safe|allowed|until|when|once|after|before|ready|wait|again"
    r"|avoid)\b",
    re.IGNORECASE,
)


def _sets_the_surgeons_limit(line: Line) -> bool:
    if line.level in (ActionLevel.call_911, ActionLevel.call_clinic):
        return False
    if Subject.visit in line.subjects and sets_a_limit(line.text):
        return True
    is_a_rule = (
        donts(line.text)
        or sets_a_limit(line.text)
        or _ALLOWS_OR_DELAYS.search(line.text)
    )
    return bool(line.subjects & _SET_BY_THE_SURGEON and is_a_rule)


def _changes_the_urgency(line: Line) -> bool:
    """ "Call us" for what the passage calls 911 for, or for a core sign that needs 911."""
    passage = line.statement.quote
    if URGENCY[line.level] != URGENCY[urgency_of(passage)]:
        return True
    return line.level is ActionLevel.call_clinic and (
        changes_how_soon(line.text, passage) or needs_911(line.text)
    )


_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_NUMBER_WORD = re.compile(
    r"\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|dozen|half|once|twice"
    r"|hourly|daily|weekly)\b",
    re.IGNORECASE,
)


# "Call 911" stands for "Call 999". The rule on urgency compares those.
_EMERGENCY_NUMBER = re.compile(r"\b(?:911|999|111)\b")


def _has_a_number_of_its_own(line: Line) -> bool:
    """Any number, even one that core/checks can't read as an amount, and "a few weeks"."""
    text, passage = (
        _EMERGENCY_NUMBER.sub("", words.lower())
        for words in (line.text, line.statement.quote)
    )
    return any(
        set(pattern.findall(text)) - set(pattern.findall(passage))
        for pattern in (_NUMBER, _NUMBER_WORD)
    ) or bool(_units(vague_lengths(text)) - _units(vague_lengths(passage)))


def _units(lengths: list[str]) -> set[str]:
    return {length.split()[-1] for length in lengths}


def _about_something_else(line: Line) -> Optional[Fault]:
    return (
        None if shared_words(line.text, line.statement.quote) else Fault.other_subject
    )


_RULES: tuple[tuple[Fault, Callable[[Line], bool]], ...] = (
    (Fault.wrong_country, _has_a_uk_term),
    (Fault.medicine, _decides_on_a_medicine),
    (Fault.surgeons_limit, _sets_the_surgeons_limit),
    (Fault.urgency, _changes_the_urgency),
    (Fault.changed_number, _has_a_number_of_its_own),
)
