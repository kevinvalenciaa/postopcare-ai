"""Publish a guide written as plain data, for tests of what a patient sees."""

import json
from datetime import date
from pathlib import Path

from sqlalchemy.orm import Session

from db.guides import approve, publish_demo, start_draft, withdraw_guide
from db.models import Approver, Guide, GuideVersion, Origin, Source, Statement
from ingestion.source_importer import add_sources, load_packets

PACKETS = load_packets()

# e2e/patient-guide.spec.ts reads this file too, and adds the same packet.
GALLBLADDER_SHEET = json.loads(
    (Path(__file__).parent / "fixtures" / "gallbladder_sheet.json").read_text(encoding="utf-8")
)
GALLBLADDER_GUIDE = GALLBLADDER_SHEET | {"packet": "keyhole_gallbladder_removal"}
APPROVER = {"name": "Dr. Ada Okafor", "role": "Surgeon"}


def draft_guide(session: Session, content: dict) -> GuideVersion:
    draft = start_draft(session, Guide(operation_name=content["operation_name"]))
    draft.daytime_phone = content["daytime_phone"]
    draft.after_hours_phone = content["after_hours_phone"]
    sources = {
        name: Source(**{"text": fields["title"], "fetched_on": date(2026, 12, 25)} | fields)
        for name, fields in content.get("sources", {}).items()
    }
    draft.sources = list(sources.values())
    statements = [_statement(line, sources) for line in content["lines"]]
    if "packet" in content:
        statements += _packet_statements(session, draft, content["packet"])
    for position, statement in enumerate(statements):
        statement.position = position
    draft.statements = statements
    session.flush()
    return draft


def demo_guide(session: Session, content: dict) -> GuideVersion:
    draft = draft_guide(session, content)
    publish_demo(session, draft)
    return draft


def approved_guide(session: Session, content: dict) -> GuideVersion:
    draft = draft_guide(session, content)
    approver = Approver(**APPROVER)
    session.add(approver)
    session.flush()
    approve(session, draft, approver.id)
    return draft


def withdraw(session: Session, version: GuideVersion) -> None:
    withdraw_guide(session, version.guide, withdrawn_by=APPROVER["name"])


def _statement(line: dict, sources: dict[str, Source]) -> Statement:
    fields = {"origin": Origin.clinic, **line}
    source = fields.pop("source", None)
    return Statement(source=sources[source] if source else None, **fields)


def _packet_statements(session: Session, draft: GuideVersion, packet_name: str) -> list[Statement]:
    """Every line the packet suggests, as if the reviewer had added them all."""
    packet = PACKETS[packet_name]
    add_sources(session, draft, packet)
    pages = {source.url: source for source in draft.sources}
    return [
        Statement(
            origin=Origin.source,
            topic=line.topic,
            text=line.text,
            quote=line.passage.text,
            source=pages[line.passage.source.url],
            option=line.option,
            action_level=line.action_level,
            first_day=line.first_day,
            last_day=line.last_day,
        )
        for line in packet.suggested_lines
    ]
