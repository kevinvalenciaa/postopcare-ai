"""Turn a clinic's sheet into a draft guide, and show what a clinician has to settle in it.

GET  /api/guides/options          what the start screen offers
POST /api/guides/sample           a draft of the sample sheet, without a model
POST /api/guides                  a draft of a pasted sheet
GET  /api/guides/{id}/review      the draft's lines and its problems

The pasted text may be about a patient by mistake. It must never be written to a log.
"""

from __future__ import annotations

import logging
import re
from datetime import date
from typing import Annotated, Iterable, Optional

import openai
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import AfterValidator, ConfigDict, StringConstraints
from pydantic_core import PydanticCustomError

from api.shared import CamelModel, DatabaseSession, DatedLine
from core.checks import Kind, Need, Note, NoteKind, Problem, SourcePassage, check_guide
from core.licences import credit_for_quote, is_overdue_for_review
from core.llm_client import RefusedError, UnusableReplyError, has_api_key
from core.patient_details import PatientDetail, find_patient_details, without_confirmed
from core.sheets.sorter import SortResult, sort_sheet
from db.guides import latest_draft
from db.models import ActionLevel, GuideVersion, Statement, Topic
from ingestion.sheet_importer import ClinicSheet, add_pasted_sheet, add_sample_sheet
from ingestion.source_importer import load_packets, packet_for

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/guides")

MAX_SHEET_LENGTH = 12_000  # characters, about four full pages
MIN_PHONE_DIGITS = 7

_EXTENSION = r"(?:[Ee]xt\.?|[Xx]|#)\s*\d+"


def _with_enough_digits(phone: str) -> str:
    number = re.sub(_EXTENSION, "", phone)
    if phone and sum(map(str.isdigit, number)) < MIN_PHONE_DIGITS:
        raise PydanticCustomError(
            "phone_too_short",
            "A phone number needs at least {digits} digits, not counting an extension.",
            {"digits": MIN_PHONE_DIGITS},
        )
    return phone


SurgeryName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
PhoneNumber = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        max_length=40,
        pattern=rf"^[\d\s().+-]*(?:{_EXTENSION})?$",
    ),
    AfterValidator(_with_enough_digits),
]
SheetText = Annotated[
    str, StringConstraints(max_length=MAX_SHEET_LENGTH, pattern=r"[A-Za-z]")  # not only symbols
]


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
    sheet: SheetText
    confirmed_details: tuple[PatientDetail, ...] = ()  # each one shown, and not about a patient


class NewGuideOut(CamelModel):
    id: str


class PatientDetailsOut(CamelModel):
    detail: str
    patient_details: tuple[PatientDetail, ...]


class ReviewLineOut(DatedLine):
    id: int
    topic: Topic
    action_level: ActionLevel


class NeedOut(CamelModel):
    id: str
    text: str


class PassageOut(CamelModel):
    text: str  # word for word
    title: str
    credit: str
    link: Optional[str]
    licence_notice: Optional[str]
    licence_link: Optional[str]
    is_overdue: bool  # past the date its publisher set for checking it again


class ProblemOut(CamelModel):
    key: str
    kind: Kind
    message: str
    needs: list[NeedOut]
    line_ids: list[int]
    missing: Optional[str]
    passages: list[PassageOut]


class NoteOut(CamelModel):
    kind: NoteKind
    message: str
    line_ids: list[int]


class ReviewOut(CamelModel):
    operation_name: str
    daytime_phone: str
    after_hours_phone: str
    lines: list[ReviewLineOut]
    left_out: list[str]
    problems: list[ProblemOut]  # riskiest first
    notes: list[NoteOut]


@router.get("/options", response_model=OptionsOut)
def get_options() -> OptionsOut:
    return OptionsOut(
        can_paste=has_api_key(),
        surgeries=[
            SurgeryOut.model_validate(packet, from_attributes=True)
            for packet in load_packets().values()
        ],
        max_sheet_length=MAX_SHEET_LENGTH,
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
def create_guide(pasted: PastedSheetIn, session: DatabaseSession) -> NewGuideOut | JSONResponse:
    unconfirmed = without_confirmed(_patient_details_in(pasted), pasted.confirmed_details)
    if unconfirmed:
        found = PatientDetailsOut(
            detail="This may be about a patient. Nothing was sent or saved.",
            patient_details=unconfirmed,
        )
        return JSONResponse(status_code=409, content=found.model_dump(mode="json", by_alias=True))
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


def _patient_details_in(pasted: PastedSheetIn) -> list[PatientDetail]:
    fields = (pasted.surgery, pasted.daytime_phone, pasted.after_hours_phone, pasted.sheet)
    return [detail for field in fields for detail in find_patient_details(field)]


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


@router.get("/{public_id}/review", response_model=ReviewOut)
def review_guide(public_id: str, session: DatabaseSession) -> ReviewOut:
    draft = latest_draft(session, public_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="No draft has this address")
    today = date.today()
    findings = check_guide(draft, packet_for(draft.guide.operation_name), today)
    return ReviewOut(
        operation_name=draft.guide.operation_name,
        daytime_phone=draft.daytime_phone or "",
        after_hours_phone=draft.after_hours_phone or "",
        lines=[
            ReviewLineOut.model_validate(line, from_attributes=True) for line in draft.statements
        ],
        left_out=_left_out(draft),
        problems=[_problem(problem, today) for problem in findings.problems],
        notes=[_note(note) for note in findings.notes],
    )


def _left_out(draft: GuideVersion) -> list[str]:
    return [text for source in draft.sources for text in source.left_out or []]


def _problem(problem: Problem, today: date) -> ProblemOut:
    return ProblemOut(
        key=problem.key,
        kind=problem.kind,
        message=problem.message,
        needs=[_need(need) for need in problem.needs],
        line_ids=_ids(problem.lines),
        missing=problem.missing,
        passages=[_passage(passage, today) for passage in problem.passages],
    )


def _need(need: Need) -> NeedOut:
    return NeedOut(id=need.name, text=need.value)


def _passage(passage: SourcePassage, today: date) -> PassageOut:
    credit = credit_for_quote(passage.source)
    return PassageOut(
        text=passage.text,
        title=passage.source.title,
        credit=credit.text,
        link=credit.link,
        licence_notice=credit.licence_notice,
        licence_link=credit.licence_link,
        is_overdue=is_overdue_for_review(passage.source, today),
    )


def _note(note: Note) -> NoteOut:
    return NoteOut(kind=note.kind, message=note.message, line_ids=_ids(note.lines))


def _ids(lines: Iterable[Statement]) -> list[int]:
    return [line.id for line in lines]
