"""Reworded text may not name a medicine, a dose or a schedule. A drug label may: it is exact."""

from __future__ import annotations

import re
from typing import Iterator

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line, quoted_passage_first
from core.licences import Licence, is_unchanged
from core.quantities import Measure, quantities
from core.wording import sentences

_NAMES = """
    acetaminophen paracetamol tylenol ibuprofen advil motrin naproxen aleve aspirin celecoxib
    celebrex meloxicam ketorolac toradol diclofenac voltaren oxycodone oxycontin percocet
    roxicodone hydrocodone vicodin norco lortab hydromorphone dilaudid morphine codeine tramadol
    ultram fentanyl gabapentin neurontin pregabalin lyrica cyclobenzaprine flexeril
    methocarbamol robaxin ondansetron zofran promethazine phenergan metoclopramide docusate
    colace senna senokot miralax bisacodyl dulcolax warfarin coumadin apixaban eliquis
    rivaroxaban xarelto dabigatran pradaxa clopidogrel plavix enoxaparin lovenox heparin
    cephalexin keflex amoxicillin augmentin clindamycin ciprofloxacin bactrim doxycycline
    omeprazole prilosec famotidine pepcid diphenhydramine benadryl prednisone lidocaine
    levothyroxine co-codamol insulin
""".split()
_NAME = re.compile(rf"\b(?:{'|'.join(_NAMES)})\b", re.IGNORECASE)
_TAKING = re.compile(
    r"\b(?:medicines?|medications?|pills?|painkillers?|tablets?|doses?|take|taking)\b",
    re.IGNORECASE,
)
_SCHEDULE = re.compile(
    r"\b(?:once|twice|(?:\w+ )?(?:\d+|two|three|four|five|six) times) (?:a|per|each|every) day\b"
    r"|\b(?:once|twice) daily\b|\bevery (?:morning|evening|night)\b|\bat bedtime\b",
    re.IGNORECASE,
)


def names_a_medicine(text: str) -> bool:
    return _NAME.search(text) is not None


def is_about_a_medicine(text: str) -> bool:
    """ "Gabapentin", and "Metformin 500 mg" with a name we don't know."""
    has_a_dose = any(amount.measure is Measure.dose for amount in quantities(text))
    return has_a_dose or names_a_medicine(text)


def check(line: Line, guide: CheckedGuide) -> Iterator[Problem]:
    found = mentions(line)
    if found:
        yield Problem(
            key=key_for(Kind.medicine, words_key(" ".join(found)), words_key(line.statement.quote)),
            kind=Kind.medicine,
            message=(
                f"This reworded line gives a medicine, dose or schedule: {_listed(found)}. "
                "Only a drug label or your own rule may do that."
            ),
            needs=(Need.source_wording,),
            lines=(line.statement,),
            passages=quoted_passage_first(line, guide),
        )


def mentions(line: Line) -> list[str]:
    """The names, doses and schedules in a line that isn't its source's exact words."""
    source, quote = line.statement.source, line.statement.quote
    if source.licence == Licence.openfda or is_unchanged(source, line.text, quote):
        return []
    return mentions_in(line.text)


def mentions_in(text: str) -> list[str]:
    """The names, doses and schedules in a text."""
    found = [match[0] for match in _NAME.finditer(text)]
    for sentence in sentences(text):
        amounts = quantities(sentence)
        found += [amount.words for amount in amounts if amount.measure is Measure.dose]
        if _TAKING.search(sentence):
            found += [
                f"every {q.words}" for q in amounts if q.is_rate and q.measure is Measure.time
            ]
            found += [match[0] for match in _SCHEDULE.finditer(sentence)]
    return found


def _listed(found: list[str]) -> str:
    return ", ".join(f"“{words}”" for words in dict.fromkeys(found))
