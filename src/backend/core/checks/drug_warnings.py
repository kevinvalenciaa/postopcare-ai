"""The warnings on the ibuprofen label, for a guide that lets patients take ibuprofen.

Its label tells them to stop and get help for an allergic reaction, and for signs of stomach
bleeding. A line that only explains the risk, as the label's own words do, doesn't say so.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Iterator, Sequence

from core.checks.findings import Kind, Need, Problem, SourcePassage, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.checks.medicines import names_a_medicine
from core.checks.said_signs import is_for_some, says, signs_in
from core.checks.warning_signs import URGENCY
from core.wording import donts, instructions, sentences, straight_quotes
from db.models import ActionLevel, Topic

_IBUPROFEN = r"\b(?:ibuprofen|advil|motrin)\b"
_NAMES_IT = re.compile(_IBUPROFEN, re.IGNORECASE)
# "Do not take ibuprofen on an empty stomach" lets patients take it.
_HOW = rf"(?:\b(?:more|longer|without|empty|over \d+|(?<!even )if)\b|{_IBUPROFEN}[^.\n]* with\b)"
_LIMITS_HOW = re.compile(_HOW, re.IGNORECASE)
# "Tylenol instead of ibuprofen", "Ibuprofen: do not take" and "Avoid:" above a list
_NOT_TO_TAKE = re.compile(
    rf"\b(?:stop(?: taking)?|hold|instead of|rather than|allergic to)(?: \w+,?){{0,3}}? {_IBUPROFEN}"
    rf"|, not {_IBUPROFEN}"
    rf"|{_IBUPROFEN}[^:.\n]*: (?:do not|don't|never) (?:take|use)\b(?! more)"
    rf"|{_IBUPROFEN}[^:.\n]*(?:: avoid| (?:should|must) be avoided)\b(?![^.\n]*{_HOW})"
    r"|^\W*(?:avoid|do not take|don't take|never take|stop taking)[^:.\n]*:\s*\n(?:.*\n?)*",
    re.IGNORECASE,
)
_IF_YOU_TAKE_IT = re.compile(
    r"^\W*(?:if|when|while) you(?:'re| are)? (?:tak\w+|us\w+|on) (?:\w+,? ){0,4}?"
    rf"(?:{_IBUPROFEN}|medicines?\b|medications?\b|nsaids?\b)",
    re.IGNORECASE,
)
# "to any medicine, including acetaminophen"
_NAMES_EVERY_DRUG = re.compile(
    r"\bany (?:\w+ )?(?:medicine|medication|drug)\b"
    r"|\b(?:any|all|your) (?:\w+ )?(?:medicines|medications|drugs)\b",
    re.IGNORECASE,
)
_SWELLS = r"(?:swell\w*|swollen|wheez\w*|breath\w*)"
_ALLERGIC_REACTION = re.compile(
    r"(?<!mild )\ballergic reactions?\b(?! to (?!(?:\w+ )?(?:medic|ibuprofen|advil|motrin)))|\banaphyla"
    rf"|\bhives\b.*\b{_SWELLS}\b|\b{_SWELLS}\b.*\bhives\b",
    re.IGNORECASE,
)
_STOMACH_BLEEDING = re.compile(r"\b(?:stomach|internal) bleeding\b", re.IGNORECASE)
# "Ibuprofen can cause stomach bleeding" and "if you have ever had stomach bleeding" only name it.
_NO_SIGN = re.compile(
    r"\b(?:causes?|caused|had|ever|history|rare|about)\b|\bbefore (?:you )?tak\w+", re.IGNORECASE
)
_SIGNS_OF_STOMACH_BLEEDING = signs_in(
    "Feel faint, vomit blood, have bloody stools, black stools, or have stomach pain that does not"
    " get better"
)


@dataclass(frozen=True)
class _Warning:
    name: str
    passage_id: str
    level: ActionLevel
    question: str
    unsaid: Callable[[Sequence[str]], tuple[str, ...]]  # its signs that none of some lines say


def _unsaid_of_an_allergy(texts: Sequence[str]) -> tuple[str, ...]:
    return () if any(map(_ALLERGIC_REACTION.search, texts)) else ("a severe allergic reaction",)


def _unsaid_of_bleeding(texts: Sequence[str]) -> tuple[str, ...]:
    if any(map(_STOMACH_BLEEDING.search, texts)):
        return ()
    return tuple(
        f"“{sign.text}”"
        for sign in _SIGNS_OF_STOMACH_BLEEDING
        if not any(says(text, sign) for text in texts)
    )


_WARNINGS = (
    _Warning(
        "allergic reaction",
        "ibuprofen-allergic-reaction",
        ActionLevel.call_911,
        "No line says to stop and get medical help right away for",
        _unsaid_of_an_allergy,
    ),
    _Warning(
        "stomach bleeding",
        "ibuprofen-signs-of-stomach-bleeding",
        ActionLevel.call_clinic,
        "No line says to stop and call the clinic for signs of stomach bleeding:",
        _unsaid_of_bleeding,
    ),
)


def check(guide: CheckedGuide) -> Iterator[Problem]:
    if not any(lets_patients_take_ibuprofen(line.text) for line in guide.lines):
        return
    texts = [text for line in guide.lines if _warns_everyone(line) for text in _read_with_it(line)]
    for warning in _WARNINGS:
        unsaid = warning.unsaid(texts)
        if unsaid:
            yield _problem(warning, unsaid, guide)


def lets_patients_take_ibuprofen(text: str) -> bool:
    """ "Take ibuprofen with food" and "If you take ibuprofen", unlike "Do not take ibuprofen"."""
    rest = _NOT_TO_TAKE.sub("", straight_quotes(text))
    return any(_NAMES_IT.search(part) and not _forbids_it(part) for part in instructions(rest))


def _forbids_it(instruction: str) -> bool:
    return any(
        _NAMES_IT.search(dont) and not _LIMITS_HOW.search(dont) for dont in donts(instruction)
    )


def _warns_everyone(line: Line) -> bool:
    return line.is_for_everyone and URGENCY[line.level] > 0


def _read_with_it(line: Line) -> list[str]:
    """What a line says to patients who take ibuprofen: "If you take oxycodone" isn't for them."""
    if _is_on_another_drug(line.text):
        return []
    said = (_IF_YOU_TAKE_IT.sub("", straight_quotes(each)) for each in sentences(line.text))
    return [each for each in said if not (is_for_some(each) or _NO_SIGN.search(each))]


def _is_on_another_drug(text: str) -> bool:
    is_on_ibuprofen_too = _NAMES_IT.search(text) or _NAMES_EVERY_DRUG.search(text)
    return names_a_medicine(text) and not is_on_ibuprofen_too


def _problem(warning: _Warning, unsaid: tuple[str, ...], guide: CheckedGuide) -> Problem:
    return Problem(
        key=key_for(
            Kind.left_out_sign, "ibuprofen", words_key(warning.name), words_key(" ".join(unsaid))
        ),
        kind=Kind.left_out_sign,
        message=f"The guide names ibuprofen. {warning.question} {', '.join(unsaid)}.",
        needs=(Need.line,),
        missing=Topic.medicines,
        missing_level=warning.level,
        passages=_on_the_label(warning, guide),
    )


def _on_the_label(warning: _Warning, guide: CheckedGuide) -> tuple[SourcePassage, ...]:
    """Nothing for a surgery without published sources, since its guide has no label either."""
    passages = guide.packet.passages if guide.packet else ()
    return tuple(
        SourcePassage(passage.text, passage.source, excerpt=(passage.text,))
        for passage in passages
        if passage.id == warning.passage_id
    )
