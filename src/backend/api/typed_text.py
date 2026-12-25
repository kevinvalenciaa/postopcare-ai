"""What a clinician types: how long it may be, and a stop when it may be about a patient.

The text must never be written to a log.
"""

from __future__ import annotations

from typing import Annotated, Iterable

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import StringConstraints

from api.shared import CamelModel
from core.patient_details import PatientDetail, find_patient_details, without_confirmed

MAX_TEXT_LENGTH = 12_000  # characters, about four full pages

PhoneNumber = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        max_length=40,
        pattern=r"^[\d\s().+-]*(?:(?:[Ee]xt\.?|[Xx]|#)\s*\d+)?$",
    ),
]
TypedText = Annotated[
    str, StringConstraints(max_length=MAX_TEXT_LENGTH, pattern=r"[A-Za-z]")  # not only symbols
]
ConfirmedDetails = tuple[PatientDetail, ...]  # each one shown, and not about a patient


class PatientDetailsOut(CamelModel):
    detail: str
    patient_details: tuple[PatientDetail, ...]


class PatientDetailsFound(Exception):
    def __init__(self, details: tuple[PatientDetail, ...]) -> None:
        super().__init__("Typed text may be about a patient")
        self.details = details


def refuse_patient_details(texts: Iterable[str], confirmed: Iterable[PatientDetail]) -> None:
    """Stop at the first sign of a patient, unless a person has said that it isn't one."""
    found = [detail for text in texts for detail in find_patient_details(text)]
    unconfirmed = without_confirmed(found, confirmed)
    if unconfirmed:
        raise PatientDetailsFound(unconfirmed)


def report_patient_details(_request: Request, found: PatientDetailsFound) -> JSONResponse:
    content = PatientDetailsOut(
        detail="This may be about a patient. Nothing was sent or saved.",
        patient_details=found.details,
    )
    return JSONResponse(status_code=409, content=content.model_dump(mode="json", by_alias=True))
