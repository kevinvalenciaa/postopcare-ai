"""Store a clinic's sheet as a draft guide, with the sheet itself and the published sources."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from core.licences import Licence
from core.sheets.assembly import SheetLine, SortedSheet
from core.sheets.sorter import SortResult
from core.surgeries import Match, find_surgery
from db.guides import start_draft
from db.models import ActionLevel, Guide, GuideVersion, Origin, Source, Statement, Topic
from ingestion.source_importer import add_sources, packet_for

SAMPLE_FILE = Path(__file__).parents[1] / "demo" / "sample_sheet.json"


@dataclass(frozen=True)
class ClinicSheet:
    operation_name: str
    daytime_phone: Optional[str]
    after_hours_phone: Optional[str]
    text: str


def add_pasted_sheet(session: Session, sheet: ClinicSheet, result: SortResult) -> Guide:
    draft = start_draft(
        session, _guide(sheet), result.model_version, result.prompt_version
    )
    return _fill(session, draft, sheet, result.sheet)


def add_sample_sheet(session: Session) -> Guide:
    """The demo's sheet, which was sorted by hand. No model is called."""
    sheet, sorted_sheet = _read_sample()
    return _fill(session, start_draft(session, _guide(sheet)), sheet, sorted_sheet)


@lru_cache
def _read_sample() -> tuple[ClinicSheet, SortedSheet]:
    raw = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
    lines = tuple(
        SheetLine(
            text=line["text"],
            topic=Topic(line["topic"]),
            action_level=ActionLevel(line.get("action_level", ActionLevel.none)),
        )
        for line in raw["lines"]
    )
    sheet = ClinicSheet(
        operation_name=raw["operation_name"],
        daytime_phone=raw["daytime_phone"],
        after_hours_phone=raw["after_hours_phone"],
        text="\n".join(line.text for line in lines),
    )
    return sheet, SortedSheet(lines=lines, left_out=())


def _guide(sheet: ClinicSheet) -> Guide:
    """With the clinic's own name for the surgery, such as "Total knee replacement"."""
    answer = find_surgery(sheet.operation_name)
    if not isinstance(answer, Match):
        return Guide(operation_name=sheet.operation_name)
    surgery = answer.surgery
    is_our_name = _plain(surgery.name) == _plain(sheet.operation_name)
    return Guide(
        operation_name=surgery.name if is_our_name else sheet.operation_name,
        surgery_id=surgery.id,
    )


def _plain(name: str) -> str:
    """Without capitals and extra spaces."""
    return " ".join(name.split()).casefold()


def _fill(
    session: Session, draft: GuideVersion, sheet: ClinicSheet, sorted_sheet: SortedSheet
) -> Guide:
    draft.daytime_phone = sheet.daytime_phone
    draft.after_hours_phone = sheet.after_hours_phone
    pasted = Source(
        publisher="Your clinic",
        title="The sheet you pasted",
        licence=Licence.clinic,
        credit="Your clinic",
        text=sheet.text,
        fetched_on=date.today(),
        left_out=list(sorted_sheet.left_out),
    )
    draft.sources = [pasted]
    draft.statements = [
        _statement(line, position, pasted)
        for position, line in enumerate(sorted_sheet.lines)
    ]
    packet = packet_for(draft.guide.surgery_id)
    if packet:
        add_sources(session, draft, packet)
    session.flush()
    return draft.guide


def _statement(line: SheetLine, position: int, sheet: Source) -> Statement:
    return Statement(
        position=position,
        topic=line.topic,
        text=line.text,
        action_level=line.action_level,
        first_day=line.days.first,
        last_day=line.days.last,
        origin=Origin.clinic,
        source=sheet,
    )
