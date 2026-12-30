"""Store a drafted guide, with a copy of every page and the pieces that no line uses."""

from __future__ import annotations

from sqlalchemy.orm import Session

from core.blanks import blanks
from core.drafting.assembly import DraftedLine
from core.drafting.drafter import DraftResult
from core.drafting.record import Drafting, line_key
from core.surgeries import Surgery
from db.guides import Phones, start_draft
from db.models import Guide, Source, Statement
from ingestion.source_importer import Packet, to_row


def add_drafted_guide(
    session: Session, surgery: Surgery, packet: Packet, result: DraftResult, phones: Phones
) -> Guide:
    guide = Guide(operation_name=surgery.name, surgery_id=surgery.id)
    draft = start_draft(session, guide, result.model_version, result.prompt_version)
    draft.daytime_phone = phones.daytime
    draft.after_hours_phone = phones.after_hours
    pages = {source.url: to_row(source) for source in packet.sources}
    for unused in result.draft.unused:
        pages[unused.source.url].left_out = list(unused.texts)
    draft.sources = list(pages.values())
    draft.statements = [
        _statement(line, position, pages) for position, line in enumerate(result.draft.lines)
    ]
    draft.drafting = Drafting(
        page_count=len(result.draft.unused),
        dropped=dict(result.draft.dropped),
        line_keys=[line_key(line.text) for line in result.draft.lines if not blanks(line.text)],
    ).to_store()
    session.flush()
    return guide


def _statement(line: DraftedLine, position: int, pages: dict[str, Source]) -> Statement:
    return Statement(
        position=position,
        topic=line.topic,
        text=line.text,
        action_level=line.action_level,
        first_day=line.days.first,
        last_day=line.days.last,
        origin=line.origin,
        source=pages[line.source.url] if line.source else None,
        quote=line.quote,
    )
