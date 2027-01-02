"""What a clinician types: how much of it we read, and a stop when it may be about a patient.

The text must never be written to a log.
"""

from __future__ import annotations

import re
from typing import Annotated, Iterable

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import AfterValidator, StringConstraints
from pydantic_core import PydanticCustomError

from api.shared import CamelModel
from core.patient_details import PatientDetail, find_patient_details, without_confirmed
from core.sheets.limits import why_it_is_not_read

MAX_TEXT_LENGTH = 12_000  # characters, about four full pages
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


class TextNotRead(Exception):
    """Reading the text would keep the server busy. Says why, for the person who typed it.

    It is no ValueError, or Pydantic would put the reason in a list of errors for programmers.
    """


def _that_can_be_read(text: str) -> str:
    if reason := why_it_is_not_read(text):
        raise TextNotRead(reason)
    return text


def report_text_not_read(_request: Request, error: TextNotRead) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(error), "isTextNotRead": True})


PhoneNumber = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        max_length=40,
        pattern=rf"^[\d\s().+-]*(?:{_EXTENSION})?$",
    ),
    AfterValidator(_with_enough_digits),
]
# Our rules read any text that comes in as one of the next three. Phone numbers and names are short.
_READABLE = AfterValidator(_that_can_be_read)
_WITH_LETTERS = r"[A-Za-z]"  # not only symbols
ReadableText = Annotated[str, StringConstraints(max_length=MAX_TEXT_LENGTH), _READABLE]
TypedText = Annotated[
    str, StringConstraints(max_length=MAX_TEXT_LENGTH, pattern=_WITH_LETTERS), _READABLE
]
TypedLine = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=MAX_TEXT_LENGTH, pattern=_WITH_LETTERS),
    _READABLE,
]
SurgeryName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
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
