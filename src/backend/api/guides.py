"""Turn a clinic's sheet into a draft guide. api/reviews.py takes it from there.

GET  /api/guides/options          what the start screen offers
POST /api/guides/sample           a draft of the sample sheet, without a model
POST /api/guides                  a draft of a pasted sheet

The pasted text may be about a patient by mistake. It must never be written to a log.
"""

from __future__ import annotations

import logging
from typing import Annotated

import openai
from fastapi import APIRouter, HTTPException
from pydantic import ConfigDict, StringConstraints

from api.shared import CamelModel, DatabaseSession
from api.typed_text import (
    MAX_TEXT_LENGTH,
    ConfirmedDetails,
    PatientDetailsOut,
    PhoneNumber,
    TypedText,
    refuse_patient_details,
)
from core.llm_client import RefusedError, UnusableReplyError, has_api_key
from core.sheets.sorter import SortResult, sort_sheet
from ingestion.sheet_importer import ClinicSheet, add_pasted_sheet, add_sample_sheet
from ingestion.source_importer import load_packets

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/guides")

SurgeryName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class SurgeryOut(CamelModel):
    name: str
    other_names: list[str]
    publishers: list[str]


class OptionsOut(CamelModel):
    can_paste: bool  # False when the API has no OpenAI key
    surgeries: list[SurgeryOut]  # the ones with published sources
    max_sheet_length: int


class PastedSheetIn(CamelModel):
    model_config = ConfigDict(extra="forbid")

    surgery: SurgeryName
    daytime_phone: PhoneNumber = ""
    after_hours_phone: PhoneNumber = ""
    sheet: TypedText
    confirmed_details: ConfirmedDetails = ()


class NewGuideOut(CamelModel):
    id: str


@router.get("/options", response_model=OptionsOut)
def get_options() -> OptionsOut:
    return OptionsOut(
        can_paste=has_api_key(),
        surgeries=[
            SurgeryOut.model_validate(packet, from_attributes=True)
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
    typed = (pasted.surgery, pasted.daytime_phone, pasted.after_hours_phone, pasted.sheet)
    refuse_patient_details(typed, pasted.confirmed_details)
    if not has_api_key():
        raise HTTPException(status_code=503, detail="Pasting is off: the app has no OpenAI key.")

    guide = add_pasted_sheet(
        session,
        ClinicSheet(
            operation_name=pasted.surgery,
            daytime_phone=pasted.daytime_phone or None,
            after_hours_phone=pasted.after_hours_phone or None,
            text=pasted.sheet,
        ),
        _sort(pasted.sheet),
    )
    session.commit()
    return NewGuideOut(id=guide.public_id)


# The first match counts, so a kind of error comes before the kinds it belongs to.
_FAILURES: tuple[tuple[type[Exception], int, str], ...] = (
    (RefusedError, 502, "The AI model refused to sort this sheet."),
    (UnusableReplyError, 502, "The AI model’s answer was empty, cut off or not usable."),
    (openai.APITimeoutError, 504, "The AI model took longer than a minute, so we stopped."),
    (openai.APIConnectionError, 503, "The app couldn’t reach the AI model."),
    (openai.RateLimitError, 503, "The AI service is busy, or the account is out of credit."),
    (openai.AuthenticationError, 503, "The AI service didn’t accept the app’s key."),
    (openai.PermissionDeniedError, 503, "The AI service didn’t accept the app’s key."),
    (openai.OpenAIError, 502, "The AI service had a problem."),
)


def _sort(sheet: str) -> SortResult:
    try:
        return sort_sheet(sheet)
    except (UnusableReplyError, openai.OpenAIError) as error:
        logger.warning("A sheet was not sorted: %s", type(error).__name__)
        status_code, reason = next(
            (status_code, reason)
            for kind, status_code, reason in _FAILURES
            if isinstance(error, kind)
        )
        # Not chained: an error can quote the request.
        raise HTTPException(status_code=status_code, detail=reason) from None
