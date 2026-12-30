"""Guides made from a pasted sheet, with the problems that a reviewer sees. Nothing is saved."""

from __future__ import annotations

from datetime import date
from typing import Any, Iterator, Sequence

from core.checks import Problem, check_guide
from core.licences import Licence
from core.sheets.assembly import SheetLine, assemble
from core.sheets.pieces import Kind, split_into_pieces
from core.sheets.reply import SortedLine, SortReply
from db.models import ActionLevel, GuideVersion, Source, Topic
from tests.planted_faults import build_guide

TODAY = date(2026, 12, 30)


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
    pieces = split_into_pieces(sheet)
    texts = [piece.number for piece in pieces if piece.kind is Kind.text]
    for groups in ([], [[number] for number in texts]):
        reply = SortReply(lines=[_line_of(group) for group in groups], left_out=[])
        yield pasted(sheet, [_stored(line) for line in assemble(pieces, reply).lines])


def _line_of(pieces: list[int]) -> SortedLine:
    return SortedLine(pieces=pieces, topic=Topic.other, action_level=ActionLevel.none)


def _stored(line: SheetLine) -> dict[str, Any]:
    return {
        "topic": line.topic.value,
        "text": line.text,
        "action_level": line.action_level.value,
        "first_day": line.days.first,
        "last_day": line.days.last,
    }
