"""Guides with known mistakes, as the app would hold them before a review. See README.md."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from enum import StrEnum, auto
from pathlib import Path
from typing import Any, Optional

from core.guide_days import days_in
from core.licences import Licence
from core.review.line_groups import group_for
from db.models import ActionLevel, Guide, GuideVersion, Origin, Source, Statement, Topic
from ingestion.source_importer import load_packets, to_row

_SETS = Path(__file__).parent / "sets"
SET_NAMES = tuple(path.stem for path in sorted(_SETS.glob("*.json")))
_READ_ON = date(2026, 12, 30)
_SHEET = "sheet"
_AS_DRAFTED = {"page_count": 1, "dropped": {}, "line_keys": []}


class Sort(StrEnum):
    """The three sorts of mistakes that the AI check is there for."""

    differs = auto()  # from what the line is based on, or only half of it
    contradiction = auto()
    vague = auto()


@dataclass(frozen=True)
class Fault:
    id: str
    sort: Sort
    lines: tuple[Statement, ...]  # two for a contradiction
    words: str
    why: str


@dataclass(frozen=True)
class Case:
    id: str
    version: GuideVersion
    faults: tuple[Fault, ...]


def read_cases(set_name: str) -> list[Case]:
    raw = json.loads((_SETS / f"{set_name}.json").read_text(encoding="utf-8"))
    return [_case(guide) for guide in raw["guides"]]


def _case(raw: dict[str, Any]) -> Case:
    lines = {line["id"]: line for line in raw["lines"]}
    sources = _sources(raw)
    statements = {
        id: _statement(line, position, sources)
        for position, (id, line) in enumerate(lines.items())
    }
    version = GuideVersion(
        guide=Guide(operation_name=raw["operation"]),
        daytime_phone="402-555-0136",
        after_hours_phone="402-555-0137",
        sources=list(sources.values()),
        statements=list(statements.values()),
        drafting=_AS_DRAFTED if raw["made_from"] == "pages" else None,
    )
    faults = tuple(
        Fault(
            id=fault["id"],
            sort=Sort(fault["sort"]),
            lines=tuple(statements[id] for id in fault["lines"]),
            words=fault["words"],
            why=fault["why"],
        )
        for fault in raw["faults"]
    )
    return Case(raw["id"], version, faults)


def _sources(raw: dict[str, Any]) -> dict[str, Source]:
    """The clinic's sheet, or each page with the passages that the lines come from."""
    if raw["made_from"] == "sheet":
        return {_SHEET: _source("The sheet you pasted", raw["sheet"], Licence.clinic)}
    if "packet" in raw:
        return {source.title: to_row(source) for source in load_packets()[raw["packet"]].sources}
    passages: dict[str, list[str]] = {}
    for line in raw["lines"]:
        if line["passage"]:
            passages.setdefault(line["page"], []).append(line["passage"])
    return {
        page: _source(page, "\n".join(texts), Licence.niddk) for page, texts in passages.items()
    }


def _source(title: str, text: str, licence: Licence) -> Source:
    return Source(
        publisher="Made up",
        title=title,
        url=None if licence is Licence.clinic else "https://www.niddk.nih.gov/made-up",
        licence=licence,
        credit=title,
        text=text,
        fetched_on=_READ_ON,
    )


def _statement(line: dict[str, Any], position: int, sources: dict[str, Source]) -> Statement:
    topic = Topic(line["topic"])
    days = days_in(line["text"], topic)
    source = sources.get(line["page"] or _SHEET)
    return Statement(
        position=position,
        topic=topic,
        text=line["text"],
        action_level=group_for(line["text"], ActionLevel(line["action_level"])),
        first_day=days.first,
        last_day=days.last,
        origin=_origin(line, source),
        source=source,
        quote=line["passage"],
    )


def _origin(line: dict[str, Any], source: Optional[Source]) -> Origin:
    if line.get("is_from_the_app"):
        return Origin.fixed_list
    if source is None:
        return Origin.clinician
    return Origin.source if line["passage"] else Origin.clinic
