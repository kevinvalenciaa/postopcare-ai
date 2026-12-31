"""Start a draft guide, from a clinic's sheet or from published pages. api/reviews.py does the rest.

GET  /api/guides/options          what the start pages need to know
POST /api/guides/sample           a draft of the sample sheet, without a model
POST /api/guides                  a draft of a pasted sheet, checked by AI
POST /api/guides/drafts           a draft from published pages, checked by AI
POST /api/guides/example-copies   a draft with the content of an example guide, without a model

No endpoint lists the guides. There is no sign-in, so a list would show everyone's to everyone.
The pasted text may be about a patient by mistake. It must never be written to a log.
"""

from __future__ import annotations

from typing import Literal, Union

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ConfigDict
from sqlalchemy.orm import Session

from api.model_answers import answer_from_the_model
from api.shared import CamelModel, DatabaseSession
from api.typed_text import (
    MAX_TEXT_LENGTH,
    ConfirmedDetails,
    PatientDetailsOut,
    PhoneNumber,
    SurgeryName,
    TypedText,
    refuse_patient_details,
)
from core.ai_check.checker import check_or_say_why_not
from core.ai_check.shown import shown_guide
from core.drafting.drafter import draft_guide
from core.llm_client import has_api_key
from core.sheets.limits import why_it_is_not_read
from core.sheets.recognizer import is_surely_something_else
from core.sheets.sorter import sort_sheet
from core.surgeries import surgery_by_id
from db.example_addresses import is_example
from db.guides import Phones, copy_to_new_guide, latest_version
from db.models import Guide
from ingestion.draft_importer import add_drafted_guide
from ingestion.sheet_importer import ClinicSheet, add_pasted_sheet, add_sample_sheet
from ingestion.source_importer import packet_for

router = APIRouter(prefix="/api/guides")


class OptionsOut(CamelModel):
    can_ask_model: bool  # False when the API has no OpenAI key: no pasting and no drafting
    max_sheet_length: int


class _NewGuideIn(CamelModel):
    model_config = ConfigDict(extra="forbid")

    daytime_phone: PhoneNumber = ""
    after_hours_phone: PhoneNumber = ""
    confirmed_details: ConfirmedDetails = ()

    @property
    def phones(self) -> Phones:
        return Phones(self.daytime_phone or None, self.after_hours_phone or None)


class PastedSheetIn(_NewGuideIn):
    surgery: SurgeryName
    sheet: TypedText
    is_confirmed_sheet: bool = False  # a person says that it is one, whatever the model thinks


class DraftIn(_NewGuideIn):
    """An id from the list of surgeries, never free text, so nothing typed can reach the model."""

    surgery_id: str


class ExampleIn(CamelModel):
    model_config = ConfigDict(extra="forbid")

    example_id: str


class NewGuideOut(CamelModel):
    id: str
    operation_name: str


class NoRecoverySheetOut(CamelModel):
    detail: str
    is_no_recovery_sheet: Literal[True] = True


class NoRecoverySheet(Exception):
    """The model is sure that the pasted text is something else."""


def report_no_recovery_sheet(_request: Request, _error: NoRecoverySheet) -> JSONResponse:
    content = NoRecoverySheetOut(
        detail="This doesn’t look like a recovery sheet. Nothing was saved."
    )
    return JSONResponse(status_code=409, content=content.model_dump(by_alias=True))


@router.get("/options", response_model=OptionsOut)
def get_options() -> OptionsOut:
    return OptionsOut(
        can_ask_model=has_api_key(),
        max_sheet_length=MAX_TEXT_LENGTH,
    )


@router.post("/sample", status_code=201, response_model=NewGuideOut)
def create_sample_guide(session: DatabaseSession) -> NewGuideOut:
    guide = add_sample_sheet(session)
    session.commit()
    return _new_guide(guide)


@router.post(
    "",
    status_code=201,
    response_model=NewGuideOut,
    responses={409: {"model": Union[PatientDetailsOut, NoRecoverySheetOut]}},
)
def create_guide(pasted: PastedSheetIn, session: DatabaseSession) -> NewGuideOut:
    if reason := why_it_is_not_read(pasted.sheet):
        raise HTTPException(status_code=422, detail=reason)
    typed = (pasted.surgery, pasted.daytime_phone, pasted.after_hours_phone, pasted.sheet)
    refuse_patient_details(typed, pasted.confirmed_details)
    if not has_api_key():
        raise HTTPException(status_code=503, detail="Pasting is off: the app has no OpenAI key.")
    if not pasted.is_confirmed_sheet and is_surely_something_else(pasted.sheet):
        raise NoRecoverySheet

    guide = add_pasted_sheet(
        session,
        ClinicSheet(operation_name=pasted.surgery, phones=pasted.phones, text=pasted.sheet),
        answer_from_the_model("sort a sheet", lambda: sort_sheet(pasted.sheet)),
    )
    return _saved_and_checked(session, guide)


@router.post(
    "/drafts",
    status_code=201,
    response_model=NewGuideOut,
    responses={409: {"model": PatientDetailsOut}},
)
def draft_from_sources(chosen: DraftIn, session: DatabaseSession) -> NewGuideOut:
    """Refused before the model is asked, unless we have the surgery, pages on it and a key."""
    surgery = surgery_by_id(chosen.surgery_id)
    if surgery is None:
        raise HTTPException(status_code=404, detail="This surgery isn’t on our list.")
    packet = packet_for(surgery.id)
    if packet is None:
        raise HTTPException(
            status_code=409, detail="We have no published sources on this surgery to draft from."
        )
    refuse_patient_details(
        (chosen.daytime_phone, chosen.after_hours_phone), chosen.confirmed_details
    )
    if not has_api_key():
        raise HTTPException(status_code=503, detail="Drafting is off: the app has no OpenAI key.")

    result = answer_from_the_model("draft a guide", lambda: draft_guide(packet))
    guide = add_drafted_guide(session, surgery, packet, result, chosen.phones)
    return _saved_and_checked(session, guide)


@router.post("/example-copies", status_code=201, response_model=NewGuideOut)
def copy_example(chosen: ExampleIn, session: DatabaseSession) -> NewGuideOut:
    """How an example is changed: nobody can change the one that everyone sees."""
    example = latest_version(session, chosen.example_id)
    if example is None or not is_example(example.guide):
        raise HTTPException(status_code=404, detail="No example guide has this address.")
    copy = copy_to_new_guide(session, example)
    session.commit()
    return _new_guide(copy.guide)


def _saved_and_checked(session: Session, guide: Guide) -> NewGuideOut:
    """The guide is saved first, so nothing that goes wrong with the AI check can lose it."""
    session.commit()
    [draft] = guide.versions
    draft.ai_check = check_or_say_why_not(shown_guide(draft)).to_store()
    session.commit()
    return _new_guide(guide)


def _new_guide(guide: Guide) -> NewGuideOut:
    return NewGuideOut(id=guide.public_id, operation_name=guide.operation_name)
