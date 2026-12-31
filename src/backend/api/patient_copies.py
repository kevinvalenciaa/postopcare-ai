"""Fit an approved guide to one patient. Nothing is saved, and no AI model is asked.

GET  /api/guides/{id}/copy?code=   the copy that a code stands for, or the guide with every line
POST /api/guides/{id}/copy/code    the code for what staff chose
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ConfigDict, model_validator

from api.patient_guides import LineOut, OpenGuideOut, line_out, open_guide, patient_path
from api.shared import CamelModel, DatabaseSession
from core.patient_copies import (
    NO_CHOICES,
    Choices,
    Reader,
    choices_behind,
    code_for,
    lines_in_copy,
)
from core.teach_back import reasons_to_call_911, reasons_to_call_us, ruled_out_this_week
from db.ended_guides import end_of
from db.guides import latest_version, newest_open_version
from db.models import Guide, GuideVersion, Option, Statement

router = APIRouter(prefix="/api/guides/{public_id}/copy")


class ChoicesShown(CamelModel):
    """What staff said about the patient. An option in neither list is one nobody answered."""

    model_config = ConfigDict(extra="forbid")

    applying: list[Option]
    not_applying: list[Option]
    reader: Reader

    @model_validator(mode="after")
    def _has_one_answer_for_each_option(self) -> "ChoicesShown":
        if set(self.applying) & set(self.not_applying):
            raise ValueError("An option can't both apply and not apply")
        return self


class CodeIn(ChoicesShown):
    version_number: int  # the version whose lines staff saw while they chose


class CodeOut(CamelModel):
    code: Optional[str]  # empty: nothing was chosen, so the link needs none


class LineForSomeOut(LineOut):
    option: Option


class TeachBackOut(CamelModel):
    """What this copy answers to each question for the patient."""

    call_us: list[LineOut]
    call_911: list[LineOut]
    not_this_week: list[LineOut]


class CopyOut(CamelModel):
    code: Optional[str]
    is_code_unknown: bool  # it was asked for with a code of another version, or a damaged one
    choices: ChoicesShown
    # Every approved line for some patients only, each with its condition, whatever was chosen.
    lines_for_some: list[LineForSomeOut]
    guide: OpenGuideOut  # as the patient gets it
    patient_path: str
    teach_back: TeachBackOut
    ends_at: Optional[datetime]  # only a visitor's guide in the public demo ends


class OtherVersionOut(CamelModel):
    detail: str
    is_other_version: Literal[True] = True


class OtherVersionOpen(Exception):
    """Patients see another version than the one that staff made their choices for."""


def report_other_version(_request: Request, _error: OtherVersionOpen) -> JSONResponse:
    content = OtherVersionOut(
        detail="Another version was approved or withdrawn since you opened this page."
    )
    return JSONResponse(status_code=409, content=content.model_dump(by_alias=True))


def _version_patients_see(public_id: str, session: DatabaseSession) -> GuideVersion:
    latest = latest_version(session, public_id)
    version = newest_open_version(latest.guide) if latest else None
    if version is None:
        raise HTTPException(status_code=404, detail="No approved guide has this address")
    return version


OpenVersion = Annotated[GuideVersion, Depends(_version_patients_see)]


@router.get("", response_model=CopyOut)
def show_copy(version: OpenVersion, code: str = "") -> CopyOut:
    known = choices_behind(version.patient_slug, code)
    choices = known or NO_CHOICES
    lines = lines_in_copy(version.statements, choices)

    def shown(answers: list[Statement]) -> list[LineOut]:
        return [line_out(line, choices) for line in answers]

    return CopyOut(
        code=code_for(version.patient_slug, choices),
        is_code_unknown=bool(code) and known is None,
        choices=ChoicesShown(
            applying=_in_order(choices.applying),
            not_applying=_in_order(choices.not_applying),
            reader=choices.reader,
        ),
        lines_for_some=[_line_for_some(line) for line in version.statements if line.option],
        guide=open_guide(version, choices),
        patient_path=patient_path(version, choices),
        teach_back=TeachBackOut(
            call_us=shown(reasons_to_call_us(lines)),
            call_911=shown(reasons_to_call_911(lines)),
            not_this_week=shown(ruled_out_this_week(lines)),
        ),
        ends_at=_end_for_browsers(version.guide),
    )


@router.post("/code", response_model=CodeOut, responses={409: {"model": OtherVersionOut}})
def make_code(chosen: CodeIn, version: OpenVersion) -> CodeOut:
    if chosen.version_number != version.number:
        raise OtherVersionOpen
    choices = Choices(
        applying=frozenset(chosen.applying),
        not_applying=frozenset(chosen.not_applying),
        reader=chosen.reader,
    )
    return CodeOut(code=code_for(version.patient_slug, choices))


def _end_for_browsers(guide: Guide) -> Optional[datetime]:
    """Marked as UTC, or a browser would take it for its own time."""
    end = end_of(guide)
    return end.replace(tzinfo=timezone.utc) if end else None


def _in_order(options: frozenset[Option]) -> list[Option]:
    return [option for option in Option if option in options]


def _line_for_some(line: Statement) -> LineForSomeOut:
    shown = line_out(line, NO_CHOICES)
    return LineForSomeOut(option=line.option, **shown.model_dump(exclude={"is_timed_in_hours"}))
