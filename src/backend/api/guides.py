"""Start a draft guide, from a clinic's sheet or from published pages. api/reviews.py does the rest.

GET  /api/guides/options          what the start screen offers
POST /api/guides/sample           a draft of the sample sheet, without a model
POST /api/guides                  a draft of a pasted sheet
POST /api/guides/drafts           a draft from published pages, for a clinic without a sheet

The pasted text may be about a patient by mistake. It must never be written to a log.
"""

from __future__ import annotations

import logging
from typing import Callable, TypeVar

import openai
from fastapi import APIRouter, HTTPException
from pydantic import ConfigDict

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
from core.drafting.drafter import draft_guide
from core.llm_client import RefusedError, UnusableReplyError, has_api_key
from core.sheets.sorter import sort_sheet
from core.surgeries import surgery_by_id
from ingestion.draft_importer import add_drafted_guide
from ingestion.sheet_importer import ClinicSheet, add_pasted_sheet, add_sample_sheet
from ingestion.source_importer import load_packets, packet_for

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/guides")
Answer = TypeVar("Answer")


class CoveredSurgeryOut(CamelModel):
    """A surgery with published sources."""

    name: str
    publishers: list[str]


class OptionsOut(CamelModel):
    can_paste: bool  # False when the API has no OpenAI key
    surgeries: list[CoveredSurgeryOut]
    max_sheet_length: int


class PastedSheetIn(CamelModel):
    model_config = ConfigDict(extra="forbid")

    surgery: SurgeryName
    daytime_phone: PhoneNumber = ""
    after_hours_phone: PhoneNumber = ""
    sheet: TypedText
    confirmed_details: ConfirmedDetails = ()


class SurgeryIn(CamelModel):
    """An id from the list of surgeries, never free text, so nothing typed can reach the model."""

    model_config = ConfigDict(extra="forbid")

    surgery_id: str


class NewGuideOut(CamelModel):
    id: str


@router.get("/options", response_model=OptionsOut)
def get_options() -> OptionsOut:
    return OptionsOut(
        can_paste=has_api_key(),
        surgeries=[
            CoveredSurgeryOut.model_validate(packet, from_attributes=True)
            for packet in load_packets().values()
        ],
        max_sheet_length=MAX_TEXT_LENGTH,
    )


@router.post("/sample", status_code=201, response_model=NewGuideOut)
def create_sample_guide(session: DatabaseSession) -> NewGuideOut:
    guide = add_sample_sheet(session)
    session.commit()
    return NewGuideOut(id=guide.public_id)


@router.post(
    "",
    status_code=201,
    response_model=NewGuideOut,
    responses={409: {"model": PatientDetailsOut}},
)
def create_guide(pasted: PastedSheetIn, session: DatabaseSession) -> NewGuideOut:
    typed = (
        pasted.surgery,
        pasted.daytime_phone,
        pasted.after_hours_phone,
        pasted.sheet,
    )
    refuse_patient_details(typed, pasted.confirmed_details)
    if not has_api_key():
        raise HTTPException(
            status_code=503, detail="Pasting is off: the app has no OpenAI key."
        )

    guide = add_pasted_sheet(
        session,
        ClinicSheet(
            operation_name=pasted.surgery,
            daytime_phone=pasted.daytime_phone or None,
            after_hours_phone=pasted.after_hours_phone or None,
            text=pasted.sheet,
        ),
        _answer_from_the_model("sort a sheet", lambda: sort_sheet(pasted.sheet)),
    )
    session.commit()
    return NewGuideOut(id=guide.public_id)


@router.post("/drafts", status_code=201, response_model=NewGuideOut)
def draft_from_sources(chosen: SurgeryIn, session: DatabaseSession) -> NewGuideOut:
    """Refused before the model is asked, unless we have the surgery, pages on it and a key."""
    surgery = surgery_by_id(chosen.surgery_id)
    if surgery is None:
        raise HTTPException(status_code=404, detail="This surgery isn’t on our list.")
    packet = packet_for(surgery.id)
    if packet is None:
        raise HTTPException(
            status_code=409,
            detail="We have no published sources on this surgery to draft from.",
        )
    if not has_api_key():
        raise HTTPException(
            status_code=503, detail="Drafting is off: the app has no OpenAI key."
        )

    result = _answer_from_the_model("draft a guide", lambda: draft_guide(packet))
    guide = add_drafted_guide(session, surgery, packet, result)
    session.commit()
    return NewGuideOut(id=guide.public_id)


# The first match counts, so a kind of error comes before the kinds it belongs to.
_FAILURES: tuple[tuple[type[Exception], int, str], ...] = (
    (RefusedError, 502, "The AI model refused to do this."),
    (
        UnusableReplyError,
        502,
        "The AI model’s answer was empty, cut off or not usable.",
    ),
    (
        openai.APITimeoutError,
        504,
        "The AI model took longer than two minutes, so we stopped.",
    ),
    (openai.APIConnectionError, 503, "The app couldn’t reach the AI model."),
    (
        openai.RateLimitError,
        503,
        "The AI service is busy, or the account is out of credit.",
    ),
    (openai.AuthenticationError, 503, "The AI service didn’t accept the app’s key."),
    (openai.PermissionDeniedError, 503, "The AI service didn’t accept the app’s key."),
    (openai.OpenAIError, 502, "The AI service had a problem."),
)


def _answer_from_the_model(task: str, ask: Callable[[], Answer]) -> Answer:
    try:
        return ask()
    except (UnusableReplyError, openai.OpenAIError) as error:
        logger.warning("The model did not %s: %s", task, type(error).__name__)
        status_code, reason = next(
            (status_code, reason)
            for kind, status_code, reason in _FAILURES
            if isinstance(error, kind)
        )
        # Not chained: an error can quote the request.
        raise HTTPException(status_code=status_code, detail=reason) from None
