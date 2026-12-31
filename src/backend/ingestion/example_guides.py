"""The finished guides that ship with the app: one file each in demo/examples.

Each was drafted from published pages by the model, settled on the review page like any other
guide, and written to its file by ingestion/example_exporter.py. ingestion/example_updater.py puts
them into the database when the app starts, so they need no key and no model. demo/examples/README.md
says how to make one again.

A file names each page by its id in the surgery's source packet, which has the page's text.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from db.example_addresses import EXAMPLE_ADDRESSES
from db.guides import publish_example, start_draft
from db.models import (
    ActionLevel,
    Choice,
    Guide,
    GuideVersion,
    Option,
    Origin,
    ReviewDecision,
    Source,
    Statement,
    StatementEdit,
    Topic,
)
from ingestion.source_importer import packet_for, to_row

EXAMPLES_DIR = Path(__file__).parents[1] / "demo" / "examples"

Pages = dict[str, Source]  # a version's own copies, by the id in the packet


class _Part(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ExamplePage(_Part):
    id: str
    left_out: Optional[list[str]]  # what no line of the draft used


class ExampleLine(_Part):
    """One line, or what it was before the review. `position` tells the lines apart."""

    position: int
    topic: Topic
    text: str
    action_level: ActionLevel
    first_day: Optional[int]
    last_day: Optional[int]
    origin: Origin
    page: Optional[str]
    quote: Optional[str]
    option: Optional[Option]


class ExampleEdit(_Part):
    line: Optional[int]  # the position of the line. Empty: it was deleted
    before: Optional[ExampleLine]  # empty: it was added
    added_as: Optional[ExampleLine]


class ExampleDecision(_Part):
    key: str
    choice: Choice
    about: str
    confirmed_lines: Optional[list[str]]


class ExampleGuide(_Part):
    operation_name: str
    signed_at: datetime  # UTC, without a timezone
    model_version: str
    prompt_version: str
    drafting: dict[str, Any]
    ai_check: dict[str, Any]
    daytime_phone: str
    after_hours_phone: str
    pages: list[ExamplePage]
    lines: list[ExampleLine]
    edits: list[ExampleEdit]
    decisions: list[ExampleDecision]


def file_of(surgery_id: str) -> Path:
    return EXAMPLES_DIR / f"{surgery_id.replace('-', '_')}.json"


def shipped_examples() -> dict[str, ExampleGuide]:
    """By surgery id, as their files are now."""
    return {
        surgery_id: ExampleGuide.model_validate_json(
            file_of(surgery_id).read_text(encoding="utf-8")
        )
        for surgery_id in EXAMPLE_ADDRESSES
    }


def add_version(session: Session, guide: Guide, example: ExampleGuide) -> GuideVersion:
    """Publish an example as the next version of its guide, which can be a new one."""
    version = start_draft(session, guide, example.model_version, example.prompt_version)
    version.drafting = example.drafting
    version.ai_check = example.ai_check
    version.daytime_phone = example.daytime_phone
    version.after_hours_phone = example.after_hours_phone
    pages = copy_pages(guide.surgery_id, example.pages)
    version.sources = list(pages.values())
    session.flush()  # gives the pages the ids that the edits name
    lines = {line.position: _statement(line, pages) for line in example.lines}
    version.statements = list(lines.values())
    version.edits = [_edit(edit, example, lines, pages) for edit in example.edits]
    version.decisions = [
        ReviewDecision(**decision.model_dump(), decided_at=example.signed_at)
        for decision in example.decisions
    ]
    publish_example(session, version, signed_at=example.signed_at)
    return version


def copy_pages(surgery_id: str, pages: list[ExamplePage]) -> Pages:
    """Not yet saved."""
    in_packet = {source.id: source for source in packet_for(surgery_id).sources}
    copies = {page.id: to_row(in_packet[page.id]) for page in pages}
    for page in pages:
        copies[page.id].left_out = page.left_out
    return copies


def _statement(line: ExampleLine, pages: Pages) -> Statement:
    return Statement(**line.model_dump(exclude={"page"}), source=pages.get(line.page))


def _edit(
    edit: ExampleEdit, example: ExampleGuide, lines: dict[int, Statement], pages: Pages
) -> StatementEdit:
    now = next((line for line in example.lines if line.position == edit.line), None)
    return StatementEdit(
        statement=lines.get(edit.line),
        before=_fields(edit.before, pages),
        after=_fields(now, pages),
        added_as=_fields(edit.added_as, pages),
        edited_at=example.signed_at,
    )


def _fields(line: Optional[ExampleLine], pages: Pages) -> Optional[dict[str, Any]]:
    """As core.review.changes keeps them."""
    if line is None:
        return None
    source = pages.get(line.page)
    return line.model_dump(exclude={"page"}) | {"source_id": source.id if source else None}
