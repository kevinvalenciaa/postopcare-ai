"""The list of surgeries, and what the app has for a name that someone types.

GET  /api/surgeries          every operation on the list
POST /api/surgeries/search   what a typed name means

The search saves nothing. The name goes in the body, because an address ends up in logs.
"""

from __future__ import annotations

from typing import Annotated, Literal, Optional, Union

from fastapi import APIRouter
from pydantic import Field
from sqlalchemy.orm import Session

from api.shared import CamelModel, DatabaseSession
from api.typed_text import SurgeryName
from core.surgeries import (
    AskWhich,
    Match,
    NotAnOperation,
    Surgery,
    find_surgery,
    listed_surgeries,
)
from db.finished_guides import finished_guide_for
from ingestion.source_importer import packet_for

router = APIRouter(prefix="/api/surgeries")


class SurgeryOut(CamelModel):
    id: str
    name: str
    medical_names: list[str]
    other_names: list[str]
    short_forms: list[str]
    specialty: str


class TypedNameIn(CamelModel):
    name: SurgeryName


class FinishedGuideOut(CamelModel):
    operation_name: str
    patient_slug: str
    is_example: bool


class FoundSurgeryOut(CamelModel):
    result: Literal["ready", "can_be_drafted", "needs_your_sheet"]
    surgery: SurgeryOut
    guide: Optional[FinishedGuideOut]  # only if it is ready
    publishers: list[str]  # of the loaded sources, if any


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


@router.post("/search", response_model=AnswerOut)
def search_surgeries(typed: TypedNameIn, session: DatabaseSession) -> AnswerOut:
    match find_surgery(typed.name):
        case Match(surgery):
            return _found(session, surgery)
        case AskWhich(choices):
            return AskWhichOut(
                choices=[_found(session, surgery) for surgery in choices]
            )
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
        guide=FinishedGuideOut.model_validate(guide, from_attributes=True)
        if guide
        else None,
        publishers=packet.publishers if packet else [],
    )


def _surgery(surgery: Surgery) -> SurgeryOut:
    return SurgeryOut.model_validate(surgery, from_attributes=True)
