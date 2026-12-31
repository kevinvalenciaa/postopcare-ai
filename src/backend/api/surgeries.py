"""The list of surgeries, and what the app has for a name that someone types.

GET  /api/surgeries          every operation on the list
GET  /api/surgeries/{id}     one of them, with the published pages on it
POST /api/surgeries/search   what a typed name means

The search saves nothing. The name goes in the body, because an address ends up in logs.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal, Optional, Union

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy.orm import Session

from api.shared import CamelModel, DatabaseSession, day_or_month
from api.typed_text import SurgeryName
from core.drafting.drafter import pages_to_draft_from
from core.licences import Licence, credit_for_quote, is_overdue_for_review
from core.surgeries import (
    AskWhich,
    Match,
    NotAnOperation,
    Surgery,
    find_surgery,
    listed_surgeries,
    surgery_by_id,
)
from db.finished_guides import finished_guide_for
from ingestion.source_importer import PacketSource, SurgeryPacket, packet_for

router = APIRouter(prefix="/api/surgeries")


class SurgeryOut(CamelModel):
    id: str
    name: str
    medical_names: list[str]
    other_names: list[str]
    short_forms: list[str]
    specialty: str


class PageOut(CamelModel):
    """A published page, before anything is made from it."""

    title: str
    publisher: str
    link: Optional[str]  # empty for a drug label, whose address opens raw data
    licence: Licence
    last_reviewed_on: Optional[str]  # "2023-11" when the page gives only a month
    fetched_on: date
    is_overdue: bool  # past the date its publisher set for checking it again
    is_drafted_from: bool  # False: a sheet is only compared with it


class SurgeryWithPagesOut(CamelModel):
    surgery: SurgeryOut
    pages: list[PageOut]


class TypedNameIn(CamelModel):
    name: SurgeryName


class FinishedGuideOut(CamelModel):
    operation_name: str
    patient_slug: str
    is_example: bool
    review_id: Optional[str]  # an example's only: anyone may see how it was settled


class FoundSurgeryOut(CamelModel):
    result: Literal["ready", "can_be_drafted", "needs_your_sheet"]
    surgery: SurgeryOut
    guide: Optional[FinishedGuideOut]  # only if it is ready
    publishers: list[str]  # of the pages that a guide can be drafted from, if any


class AskWhichOut(CamelModel):
    """The name could mean any of these, or an operation that isn't on the list."""

    result: Literal["ask_which"] = "ask_which"
    choices: list[FoundSurgeryOut]


class NotAnOperationOut(CamelModel):
    result: Literal["not_an_operation"] = "not_an_operation"
    name: str


class UnknownNameOut(CamelModel):
    """Not on the list. The clinic can still paste its own sheet."""

    result: Literal["unknown"] = "unknown"


AnswerOut = Annotated[
    Union[FoundSurgeryOut, AskWhichOut, NotAnOperationOut, UnknownNameOut],
    Field(discriminator="result"),
]


@router.get("", response_model=list[SurgeryOut])
def list_surgeries() -> list[SurgeryOut]:
    return [_surgery(surgery) for surgery in listed_surgeries()]


@router.get("/{surgery_id}", response_model=SurgeryWithPagesOut)
def show_surgery(surgery_id: str) -> SurgeryWithPagesOut:
    surgery = surgery_by_id(surgery_id)
    if surgery is None:
        raise HTTPException(status_code=404, detail="This surgery isn’t on our list.")
    packet = packet_for(surgery.id)
    return SurgeryWithPagesOut(surgery=_surgery(surgery), pages=_pages(packet) if packet else [])


@router.post("/search", response_model=AnswerOut)
def search_surgeries(typed: TypedNameIn, session: DatabaseSession) -> AnswerOut:
    match find_surgery(typed.name):
        case Match(surgery):
            return _found(session, surgery)
        case AskWhich(choices):
            return AskWhichOut(choices=[_found(session, surgery) for surgery in choices])
        case NotAnOperation(name=name):
            return NotAnOperationOut(name=name)
        case _:
            return UnknownNameOut()


def _found(session: Session, surgery: Surgery) -> FoundSurgeryOut:
    guide = finished_guide_for(session, surgery.id)
    packet = packet_for(surgery.id)
    without_guide = "can_be_drafted" if packet else "needs_your_sheet"
    return FoundSurgeryOut(
        result="ready" if guide else without_guide,
        surgery=_surgery(surgery),
        guide=FinishedGuideOut.model_validate(guide, from_attributes=True) if guide else None,
        publishers=_publishers_to_draft_from(packet) if packet else [],
    )


def _publishers_to_draft_from(packet: SurgeryPacket) -> list[str]:
    return list(dict.fromkeys(page.publisher for page in pages_to_draft_from(packet)))


def _pages(packet: SurgeryPacket) -> list[PageOut]:
    drafted_from = pages_to_draft_from(packet)
    return [_page(page, is_drafted_from=page in drafted_from) for page in packet.sources]


def _page(page: PacketSource, is_drafted_from: bool) -> PageOut:
    return PageOut(
        title=page.title,
        publisher=page.publisher,
        link=credit_for_quote(page).link,
        licence=page.licence,
        last_reviewed_on=day_or_month(page.last_reviewed_on),
        fetched_on=page.fetched_on,
        is_overdue=is_overdue_for_review(page, date.today()),
        is_drafted_from=is_drafted_from,
    )


def _surgery(surgery: Surgery) -> SurgeryOut:
    return SurgeryOut.model_validate(surgery, from_attributes=True)
