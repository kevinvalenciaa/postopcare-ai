"""UK terms, which can slip in from UK sources. "Call 999" reaches nobody in the US."""

from __future__ import annotations

import re
from typing import Iterator

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide

_US_TERMS = (
    (re.compile(r"(?<![\w.-])999(?![\w-])"), "911"),
    (re.compile(r"(?<![\w.-])111(?![\w-])"), "the clinic’s number"),
    (re.compile(r"\bA ?& ?E\b|\bA and E\b"), "the emergency room"),
    (re.compile(r"\bGPs?\b"), "the patient’s doctor"),
    (re.compile(r"\bNHS\b"), "the clinic"),
    (re.compile(r"\bchemist\b", re.IGNORECASE), "the pharmacy"),
    (re.compile(r"\bphysiotherap(?:y|ists?)\b", re.IGNORECASE), "“physical therapy”"),
    (re.compile(r"\bparacetamol\b|\bco-codamol\b", re.IGNORECASE), "acetaminophen"),
    (re.compile(r"\b(?:\d+ ?)?(?:kgs?|kilos?|kilograms?)\b", re.IGNORECASE), "pounds"),
    (
        re.compile(
            r"(?:°|\bdegrees?) ?C\b|\bcelsius\b|\b(?:3[5-9]|4[0-2])(?:\.\d)? ?C\b"
        ),
        "°F",
    ),
    # No unit, but 38 can only be °C. The words before it keep out "bend your knee 40 degrees".
    (
        re.compile(
            r"\b(?:fever|temperature)\b[^.]{0,40}?\b((?:3[5-9]|4[0-2])(?:\.\d)?)\b"
            r"(?!\.\d| ?(?:°|degrees?)? ?(?:C|F|Celsius|Fahrenheit)\b)",
            re.IGNORECASE,
        ),
        "°F",
    ),
)


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for line in guide.lines:
        for sentence in line.sentences:
            for term, us_term in uk_terms(sentence):
                yield Problem(
                    key=key_for(
                        Kind.wrong_country, words_key(term), words_key(sentence)
                    ),
                    kind=Kind.wrong_country,
                    message=f"“{term}” is a UK term. US patients need {us_term}.",
                    needs=(Need.us_term,),
                    lines=(line.statement,),
                    passages=guide.passages_about(sentence),
                )


def uk_terms(sentence: str) -> Iterator[tuple[str, str]]:
    """Each UK term, with what US patients need instead."""
    for pattern, us_term in _US_TERMS:
        match = pattern.search(sentence)
        if match:
            yield match[match.lastindex or 0], us_term
