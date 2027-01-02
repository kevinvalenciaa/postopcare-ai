"""Words where the patient needs a number: "heavy", "a few days", "fever", a limit with no end.

A blank counts as the number that goes in it: it is already reported, and filling it in runs
these again.
"""

from __future__ import annotations

import re
from functools import cached_property
from typing import Iterator, Optional

from core.blanks import blanks
from core.checks import changed_numbers
from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.checks.labels import without_labels
from core.checks.number_boxes import boxes_for_a_fever, boxes_for_gaps
from core.checks.subjects import Subject, mentions, subjects_in, words_on
from core.quantities import Measure, vague_lengths
from core.wording import donts, straight_quotes
from db.models import ActionLevel, Option

# Things a patient goes back to, so a ban on them has to say when it ends.
_PAUSED = {
    Subject.driving,
    Subject.bathing,
    Subject.getting_wet,
    Subject.lifting,
    Subject.strenuous,
    Subject.crossing_legs,
    Subject.kneeling,
    Subject.desk_work,
    Subject.physical_work,
    Subject.work,
    Subject.flying,
}
_HEAVY = re.compile(
    r"\bheavy\b|\btoo much weight\b|\b(?:light|limit(?:ed)?) lifting\b|\blifting(?: \w+)? light\b"
    r"|\blight (?:things|objects|items|loads|weights?)\b",
    re.IGNORECASE,
)
_GIVES_A_REASON = re.compile(
    r"\b(?:can|may|might|could) (?:\w+ )?(?:cause|hurt|strain|tear|open|slow|make)\b", re.IGNORECASE
)
_COMPARISON = re.compile(r"\bheavier than (?:a|an|your|one)\b|\bnot even\b", re.IGNORECASE)
_HAS_AN_END = re.compile(
    r"\b(?:until|till|while|when|whenever|once|unless|if|before|after|during|again|as long as"
    r"|permanently|for good|ever|yourself|home|today|tonight|tomorrow)\b",
    re.IGNORECASE,
)
_FEELINGS = (
    r"(?:sore|tired|hoarse|numb|swollen|bruised|stiff|uncomfortable|weak|sick|bloated|painful"
    r"|tender|constipated|red|itchy|warm|puffy|normal|common|usual|expected)"
)
_DESCRIBES = re.compile(
    rf"\b{_FEELINGS}\b"
    r"|\b(?:may|might|will|could|it|this) (?:\w+ )?(?:feel|find|have|notice|see)\b"
    r"|\b(?:may|might|will|can|could|it|this) (?:\w+ )?(?:lasts?|hurt|ache|itch|swell|continue)\b"
    r"|\b(?:it|this|that|healing|recovery) (?:\w+ )?takes?\b"
    r"|\b(?:goes?|go) away\b|\b(?:fades?|heals?|improves?|expect)\b",
    re.IGNORECASE,
)
_IN_WORDS = {
    Need.pounds: "how many pounds",
    Need.length: "how long, as a number",
    Need.end: "when the limit ends",
}


def check(guide: CheckedGuide) -> Iterator[Problem]:
    told: dict[Optional[Option], _Told] = {}
    for line in guide.lines:
        option = line.statement.option
        if option not in told:
            told[option] = _Told(guide.lines_read_with(line))
        gaps = _gaps(line, told[option])
        if gaps:
            yield _vague(line, gaps, guide)
    yield from _fever_without_a_temperature(guide)


class _Told:
    """What the lines that some patients read supply for each other."""

    def __init__(self, lines: list[Line]) -> None:
        self._lines = lines

    @cached_property
    def gives_a_weight(self) -> bool:
        return any(_gives_a_weight(line) for line in self._lines)

    @cached_property
    def subjects_with_an_end(self) -> frozenset[Subject]:
        return _subjects_with_an_end(self._lines)


def _gaps(line: Line, told: _Told) -> dict[Need, str]:
    """What the clinician has to supply, each with the sentence that lacks it.

    Another line may supply it, if everyone who reads this line reads that one too.
    """
    if line.level is not ActionLevel.none:
        return {}  # "sore for a few days" describes, and a warning sets no limit
    gaps: dict[Need, str] = {}
    heavy = _heavy_without_pounds(line)
    if heavy and not told.gives_a_weight:
        gaps[Need.pounds] = heavy
    if changed_numbers.lost_limit(line):
        return gaps  # already reported, with the source's own limit
    length = length_without_a_number(line)
    if length:
        gaps[Need.length] = length
    elif ban := _ban_without_an_end(line, told.subjects_with_an_end):
        gaps[Need.end] = ban
    return gaps


def _heavy_without_pounds(line: Line) -> Optional[str]:
    if _gives_a_weight(line):
        return None
    return next(
        (
            sentence
            for sentence in line.sentences
            if _HEAVY.search(sentence)
            and mentions(Subject.lifting, sentence)
            and not _GIVES_A_REASON.search(sentence)
        ),
        None,
    )


def _gives_a_weight(line: Line) -> bool:
    return any(q.measure is Measure.weight for q in line.quantities) or bool(
        mentions(Subject.lifting, line.text) and (line.has_blank or _COMPARISON.search(line.text))
    )


def length_without_a_number(line: Line) -> Optional[str]:
    for sentence in line.sentences:
        if blanks(sentence):
            continue  # "[number of days]"
        if vague_lengths(sentence) and _sets_a_limit(sentence):
            return sentence
    return None


def _sets_a_limit(sentence: str) -> bool:
    """ "Keep dry for a few days" does. "You may be sore for a few days" doesn't."""
    return bool(
        donts(sentence)
        or re.search(r"\b(?:until|wait|able to|won't)\b", straight_quotes(sentence), re.IGNORECASE)
        or not _DESCRIBES.search(sentence)
    )


def _ban_without_an_end(line: Line, ended: frozenset[Subject]) -> Optional[str]:
    if _has_an_end(line):
        return None
    for sentence in line.sentences:
        banned = {subject for dont in donts(sentence) for subject in subjects_in(dont)} & _PAUSED
        limits_weight = Subject.lifting in subjects_in(sentence) and _gives_a_weight(line)
        if limits_weight:
            banned.add(Subject.lifting)
        if banned - ended:
            return sentence
    return None


def _has_an_end(line: Line) -> bool:
    return (
        line.has_blank
        or any(quantity.is_time_limit for quantity in line.quantities)
        or bool(vague_lengths(line.text))
        or _HAS_AN_END.search(line.text) is not None
    )


def _subjects_with_an_end(lines: list[Line]) -> frozenset[Subject]:
    return frozenset(
        subject
        for line in lines
        if line.level is ActionLevel.none and _has_an_end(line)
        for sentence in line.sentences
        for subject in subjects_in(without_labels(sentence, _PAUSED)) & _PAUSED
    )


def _vague(line: Line, gaps: dict[Need, str], guide: CheckedGuide) -> Problem:
    sentences = list(dict.fromkeys(gaps.values()))
    asked = " or ".join(_IN_WORDS[need] for need in gaps)
    return Problem(
        key=key_for(Kind.vague, words_key(" ".join(sentences))),
        kind=Kind.vague,
        message=f"“{' '.join(sentences)}” doesn’t say {asked}.",
        needs=tuple(gaps),
        lines=(line.statement,),
        passages=guide.passages_about(" ".join(sentences)),
        fill_in=boxes_for_gaps(line.statement, gaps),
        words=tuple(words for need in gaps for words in _words_without(need, gaps[need])),
    )


def _words_without(need: Need, sentence: str) -> Iterator[str]:
    """The words of a sentence that lack what the clinician has to supply."""
    if need is Need.pounds:
        yield from (match[0] for match in _HEAVY.finditer(sentence))
    elif need is Need.length:
        yield from vague_lengths(sentence)
    else:
        yield from (words for subject in _PAUSED for words in words_on(subject, sentence))


def _fever_without_a_temperature(guide: CheckedGuide) -> Iterator[Problem]:
    """One problem however many lines say "fever". One temperature settles them all."""
    about_fever = [
        line
        for line in guide.lines
        if line.level is not ActionLevel.normal and mentions(Subject.fever, line.text)
    ]
    told = {line.statement.option for line in about_fever if _gives_a_temperature(line)}
    lines = [line for line in about_fever if not told & {None, line.statement.option}]
    if lines:
        statements = tuple(line.statement for line in lines)
        yield Problem(
            key=key_for(Kind.vague, "fever"),
            kind=Kind.vague,
            message="The guide says to watch for a fever, but not what temperature counts as one.",
            needs=(Need.temperature,),
            lines=statements,
            passages=guide.passages_on([Subject.fever]),
            fill_in=boxes_for_a_fever(statements),
            words=tuple(
                words for line in lines for words in words_on(Subject.fever, line.text)
            ),
        )


def _gives_a_temperature(line: Line) -> bool:
    return line.has_blank or any(q.measure is Measure.temperature for q in line.quantities)
