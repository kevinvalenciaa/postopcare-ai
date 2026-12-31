"""Guides made from a pasted sheet, with the problems that a reviewer sees. Nothing is saved."""

from __future__ import annotations

from datetime import date
from typing import Any, Callable, Iterator, Sequence

from core.checks import Problem
from core.checks.rules import check_guide
from core.licences import Licence
from core.sheets.assembly import SheetLine, assemble
from core.sheets.pieces import Kind, Piece, split_into_pieces
from core.sheets.reply import SortedLine, SortReply
from db.models import ActionLevel, GuideVersion, Source, Topic
from tests.planted_faults import build_guide

TODAY = date(2026, 12, 30)
_Answer = list[list[int]]  # the numbers of the pieces in each line


def pasted(sheet: str, lines: Sequence[dict[str, Any]]) -> GuideVersion:
    raw = {
        "packet": None,
        "daytime_phone": "402-555-0100",
        "after_hours_phone": "402-555-0199",
        "lines": list(lines),
    }
    version, _ = build_guide(raw)
    version.sources = [
        Source(
            publisher="Your clinic",
            title="The sheet you pasted",
            licence=Licence.clinic,
            credit="Your clinic",
            text=sheet,
            fetched_on=TODAY,
        )
    ]
    return version


def problems_in(version: GuideVersion) -> tuple[Problem, ...]:
    return check_guide(version, None, TODAY).problems


def sorted_guides(sheet: str) -> Iterator[GuideVersion]:
    """The sheet as the app sorts it, for a model that names no piece and one that names each."""
    return _guides(sheet, _short_answers)


def guides_of_many_answers(sheet: str) -> Iterator[GuideVersion]:
    """Also for a model that makes a line of each heading, or puts pieces together itself."""
    return _guides(sheet, _many_answers)


def _guides(
    sheet: str, answers: Callable[[Sequence[Piece]], Iterator[_Answer]]
) -> Iterator[GuideVersion]:
    pieces = split_into_pieces(sheet)
    for groups in answers(pieces):
        reply = SortReply(lines=[_line_of(group) for group in groups], left_out=[])
        yield pasted(sheet, [_stored(line) for line in assemble(pieces, reply).lines])


def _short_answers(pieces: Sequence[Piece]) -> Iterator[_Answer]:
    yield []
    yield [[number] for number in _texts(pieces)]


def _many_answers(pieces: Sequence[Piece]) -> Iterator[_Answer]:
    yield from _short_answers(pieces)
    yield [[piece.number] for piece in pieces if piece.kind is not Kind.page_furniture]
    yield list(_with_the_row_above(pieces))
    yield [_texts(pieces)]


def _texts(pieces: Sequence[Piece]) -> list[int]:
    return [piece.number for piece in pieces if piece.kind is Kind.text]


def _with_the_row_above(pieces: Sequence[Piece]) -> Iterator[list[int]]:
    """Each text with the heading or introduction that stands above it."""
    above: list[int] = []
    for piece in pieces:
        if piece.kind in (Kind.heading, Kind.introduction):
            above = [piece.number]
        elif piece.kind is Kind.text:
            yield [*above, piece.number]


def _line_of(pieces: list[int]) -> SortedLine:
    return SortedLine(pieces=pieces, topic=Topic.other, action_level=ActionLevel.none)


def _stored(line: SheetLine) -> dict[str, Any]:
    return {
        "topic": line.topic.value,
        "text": line.text,
        "action_level": line.action_level.value,
        "first_day": line.days.first,
        "last_day": line.days.last,
        "option": line.option,
    }
