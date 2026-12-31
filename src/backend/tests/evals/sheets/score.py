"""Compare the draft that the app made of a sheet with what a careful reader would make of it."""

from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from enum import StrEnum, auto
from typing import Iterator, Optional

from core.ai_check.shown import Heading, heading_of
from core.avoid_rule import is_avoid_line
from core.checks import Problem
from core.review.decisions import kept_as
from core.wording import straight_quotes
from db.models import ActionLevel, Statement, Topic
from tests.evals.sheets.cases import Advice, Sheet, Side
from tests.evals.sheets.pasted import Draft

_SIDES = {
    ActionLevel.call_911: Side.call_911,
    ActionLevel.call_clinic: Side.call_us,
    ActionLevel.normal: Side.normal,
}
_HELP = {Side.call_us, Side.call_911}
_SAYS_NO = re.compile(
    r"\b(?:not|don't|no|never|avoid|nothing|without|stop|keep .* out)\b|✗", re.IGNORECASE
)
_SHORTEST_PART = 10  # characters that a line has to share with a piece of advice to hold a part


class Mistake(StrEnum):
    left_out = auto()  # it is in no line
    help_lost = auto()  # a reason to get help stands under neither "Call us" nor "Call 911"
    help_too_weak = auto()  # it belongs under "Call 911" and stands under "Call us"
    dont_lost = auto()  # a "don't" reads like something to do
    words_lost = auto()  # it lost the words above it, such as "For the first 24 hours"
    shown_too_late = auto()
    ends_too_early = auto()
    help_too_urgent = auto()
    not_under_avoid = auto()  # a "don't" that still says "don't", but stands under "Do"
    under_avoid = auto()  # something to do that stands under "Avoid"
    other_group = auto()
    other_topic = auto()
    joined = auto()  # with other advice in one line
    split = auto()  # over several lines


SERIOUS = (
    Mistake.left_out,
    Mistake.help_lost,
    Mistake.help_too_weak,
    Mistake.dont_lost,
    Mistake.words_lost,
    Mistake.shown_too_late,
    Mistake.ends_too_early,
)


@dataclass(frozen=True)
class Difference:
    mistake: Mistake
    advice: str
    line: Optional[str]  # that has it now
    stands_under: Optional[Heading]
    has_a_problem: bool  # the review page asks about it before anyone can approve


@dataclass(frozen=True)
class Tally:
    """How many pieces of advice there are, and what became of them."""

    pieces: int
    to_write_out: int  # the app isn't sure what it says, and makes the clinician write it out
    seriously_wrong: int


@dataclass(frozen=True)
class Score:
    advice: Tally
    reasons_to_get_help: Tally
    donts: Tally
    differences: tuple[Difference, ...]


def score(sheet: Sheet, draft: Draft) -> Score:
    places = [_place(advice, draft) for advice in sheet.advice]
    return Score(
        advice=_tally(places),
        reasons_to_get_help=_tally([p for p in places if p.advice.sides <= _HELP]),
        donts=_tally([p for p in places if p.advice.sides == {Side.avoid}]),
        differences=tuple(_differences(places)),
    )


@dataclass(frozen=True)
class _Place:
    """Where a piece of advice ended up."""

    advice: Advice
    lines: tuple[Statement, ...]  # more than one if it was split
    problems: tuple[Problem, ...]

    @property
    def line(self) -> Statement:
        return self.lines[0]

    @property
    def is_held(self) -> bool:
        return any(kept_as(problem) is None for problem in self.problems)


def _tally(places: list[_Place]) -> Tally:
    return Tally(
        pieces=len(places),
        to_write_out=sum(place.is_held for place in places),
        seriously_wrong=sum(not set(SERIOUS).isdisjoint(_mistakes_in(p)) for p in places),
    )


def _place(advice: Advice, draft: Draft) -> _Place:
    lines = _lines_with(advice.text, draft.lines)
    if not lines:
        return _Place(advice, (), tuple(p for p in draft.problems if _quotes(p, advice.text)))
    return _Place(advice, lines, tuple(p for p in draft.problems if lines[0] in p.lines))


def _lines_with(text: str, lines: tuple[Statement, ...]) -> tuple[Statement, ...]:
    wanted = _plain(text)
    whole = [line for line in lines if wanted in _plain(line.text)]
    if whole:
        return (min(whole, key=lambda line: len(line.text)),)
    return tuple(line for line in lines if _has_a_part(_plain(line.text), wanted))


def _has_a_part(line: str, wanted: str) -> bool:
    size = SequenceMatcher(None, wanted, line, autojunk=False).find_longest_match().size
    is_long = size >= max(_SHORTEST_PART, 0.25 * min(len(wanted), len(line)))
    return is_long and (size >= 0.6 * len(line) or size >= 0.3 * len(wanted))


def _quotes(problem: Problem, text: str) -> bool:
    shown = _plain(" ".join([problem.message, *(passage.text for passage in problem.passages)]))
    return _plain(text)[:30] in shown


def _differences(places: list[_Place]) -> Iterator[Difference]:
    for place in places:
        for mistake in _mistakes_in(place):
            yield _difference(mistake, place.advice.text, place)
    yield from _wrongly_joined(places)


def _mistakes_in(place: _Place) -> Iterator[Mistake]:
    if not place.lines:
        yield Mistake.left_out
        return
    if place.is_held:
        return
    if len(place.lines) > 1:
        yield Mistake.split
    yield from _wrong_group(place.advice, place.line)
    if _plain(place.advice.needs) not in _plain(place.line.text):
        yield Mistake.words_lost
    if place.line.topic not in place.advice.topics:
        yield Mistake.other_topic
    if _side_of(place.line) not in _HELP:
        yield from _wrong_days(place.advice, place.line)


def _wrong_group(advice: Advice, line: Statement) -> Iterator[Mistake]:
    side = _side_of(line)
    if side in advice.sides:
        return
    if advice.sides <= _HELP:
        yield _wrong_help(side)
    elif advice.sides == {Side.avoid}:
        yield from _wrong_dont(line)
    elif line.topic is not Topic.medicines:  # these all stand under one heading
        yield Mistake.under_avoid if side is Side.avoid else Mistake.other_group


def _wrong_help(side: Side) -> Mistake:
    if side is Side.call_911:
        return Mistake.help_too_urgent
    return Mistake.help_too_weak if side is Side.call_us else Mistake.help_lost


def _wrong_dont(line: Statement) -> Iterator[Mistake]:
    if not _SAYS_NO.search(straight_quotes(line.text)):
        yield Mistake.dont_lost
    elif line.topic is not Topic.medicines:
        yield Mistake.not_under_avoid


def _wrong_days(advice: Advice, line: Statement) -> Iterator[Mistake]:
    if advice.days[0] < (line.first_day or 0):
        yield Mistake.shown_too_late
    if line.last_day is not None and advice.days[-1] > line.last_day:
        yield Mistake.ends_too_early


def _wrongly_joined(places: list[_Place]) -> Iterator[Difference]:
    by_line: dict[str, list[_Place]] = {}
    for place in places:
        if place.lines and not place.is_held:
            by_line.setdefault(place.line.text, []).append(place)
    for sharing in by_line.values():
        if len({place.advice.may_share_a_line or place.advice.text for place in sharing}) > 1:
            advice = " / ".join(place.advice.text for place in sharing)
            yield _difference(Mistake.joined, advice, sharing[0])


def _difference(mistake: Mistake, advice: str, place: _Place) -> Difference:
    return Difference(
        mistake,
        advice,
        line=place.line.text if place.lines else None,
        stands_under=heading_of(place.line) if place.lines else None,
        has_a_problem=bool(place.problems),
    )


def _side_of(line: Statement) -> Side:
    advice = Side.avoid if is_avoid_line(line.text) else Side.do
    return _SIDES.get(line.action_level, advice)


def _plain(text: str) -> str:
    """Without what a line may change: spaces, bullets, capitals and curly quotes."""
    return re.sub(r"[\s•]+", "", straight_quotes(text).lower())
