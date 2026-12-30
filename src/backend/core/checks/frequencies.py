"""Two lines that say how many times a day to do the same thing, and give different numbers.

"Week 1: walk 4 times a day" and "Week 2: walk 3 times a day" don't clash. If it isn't clear that
two lines are for different days, they do.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from itertools import combinations
from typing import Iterator

from core.checks.findings import Amount, Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.checks.number_boxes import Place, boxes_for_one_answer
from core.checks.spans import never_meet, spans_of
from core.checks.subjects import subjects_in
from core.quantities import NUMBER, number_value
from core.wording import content_words
from db.models import ActionLevel

_TIMES_A_DAY = re.compile(
    r"\b(?:(?P<word>once|twice)"
    rf"|(?P<low>{NUMBER})(?:\s*(?:-|–|to|or)\s*(?P<high>{NUMBER}))?\s+times)"
    r"\s+(?:(?:a|per|each|every)\s+day|daily)\b",
    re.IGNORECASE,
)
_ONCE_OR_TWICE = {"once": 1, "twice": 2}
_HOW_LONG = content_words("minutes mins hours seconds")  # a nap and a walk can both be that long


@dataclass(frozen=True, eq=False)
class _Frequency:
    line: Line
    sentence: str
    place: Place
    low: float
    high: float

    def clashes_with(self, other: _Frequency) -> bool:
        differs = self.low > other.high or other.low > self.high
        return differs and self._is_about_the_same(other) and self._can_meet(other)

    def _can_meet(self, other: _Frequency) -> bool:
        own, its = (spans_of(each.sentence, each.line.statement) for each in (self, other))
        return not never_meet(own, its)

    def _is_about_the_same(self, other: _Frequency) -> bool:
        """ "Walk" and "do your leg exercises" are both activity, but not the same."""
        return bool(
            subjects_in(self.sentence) & subjects_in(other.sentence)
            and content_words(self.sentence) & content_words(other.sentence) - _HOW_LONG
        )


def check(guide: CheckedGuide) -> Iterator[Problem]:
    found = [frequency for line in guide.lines for frequency in _frequencies(line)]
    for one, other in combinations(found, 2):
        if one.clashes_with(other):
            yield Problem(
                key=key_for(
                    Kind.contradiction, *sorted(words_key(f.sentence) for f in (one, other))
                ),
                kind=Kind.contradiction,
                message=(
                    f"2 answers to how often: “{one.place.words}” and “{other.place.words}”."
                ),
                needs=(Need.one_answer,),
                lines=tuple(dict.fromkeys([one.line.statement, other.line.statement])),
                passages=guide.passages_about(one.sentence),
                fill_in=boxes_for_one_answer([one.place, other.place]),
                words=(one.place.words, other.place.words),
            )


def _frequencies(line: Line) -> Iterator[_Frequency]:
    if line.level is not ActionLevel.none:
        return
    for sentence in line.sentences:
        start = line.text.index(sentence)
        for match in _TIMES_A_DAY.finditer(sentence):
            place = Place(
                line.statement, start + match.start(), start + match.end(), Amount.times_a_day
            )
            yield _Frequency(line, sentence, place, *_times(match))


def _times(match: re.Match) -> tuple[float, float]:
    if match["word"]:
        times = _ONCE_OR_TWICE[match["word"].lower()]
        return times, times
    low = number_value(match["low"])
    return low, number_value(match["high"]) if match["high"] else low
