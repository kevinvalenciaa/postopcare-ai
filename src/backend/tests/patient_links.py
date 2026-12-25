"""Publish a guide written as plain data, for tests of what a patient sees."""

import json
from datetime import date
from pathlib import Path

from sqlalchemy.orm import Session

from db.guides import approve, publish_demo, start_draft, withdraw_guide
from db.models import Approver, Guide, GuideVersion, Origin, Source, Statement

# e2e/patient-guide.spec.ts reads this file too.
GALLBLADDER_GUIDE = json.loads(
    (Path(__file__).parent / "fixtures" / "gallbladder_guide.json").read_text(encoding="utf-8")
)
APPROVER = {"name": "Dr. Ada Okafor", "role": "Surgeon"}


def draft_guide(session: Session, content: dict) -> GuideVersion:
    draft = start_draft(session, Guide(operation_name=content["operation_name"]))
    draft.daytime_phone = content["daytime_phone"]
    draft.after_hours_phone = content["after_hours_phone"]
    sources = {
        name: Source(text=fields["title"], fetched_on=date(2026, 12, 25), **fields)
        for name, fields in content.get("sources", {}).items()
    }
    draft.sources = list(sources.values())
    draft.statements = [
        _statement(position, line, sources) for position, line in enumerate(content["lines"])
    ]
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


def _statement(position: int, line: dict, sources: dict[str, Source]) -> Statement:
    fields = {"origin": Origin.clinic, **line}
    source = fields.pop("source", None)
    return Statement(position=position, source=sources[source] if source else None, **fields)
