"""What a patient link shows: the approved lines, sorted for the patient page.

GET /api/patient-guides/{slug}?code=   the code is for the copy that staff fitted to one patient
"""

from __future__ import annotations

import base64
import io
import logging
import os
from datetime import date
from enum import StrEnum, auto
from typing import Annotated, Literal, Optional, Union

import qrcode
from fastapi import APIRouter, HTTPException
from pydantic import Field

from api.shared import CamelModel, DatabaseSession, DatedLine
from core.licences import credit_for_line, note_below_line
from core.list_openings import opening_of
from core.own_conditions import says_whom_it_is_for
from core.patient_copies import (
    NO_CHOICES,
    Applies,
    Choices,
    Reader,
    choices_behind,
    code_for,
    lines_in_copy,
)
from core.patient_groups import LineGroup, group_of
from core.sheets.wording import introduction_of
from db.guides import (
    WithdrawnGuide,
    open_patient_link,
    patient_address,
    versions_at_the_address_of,
)
from db.models import ActionLevel, GuideVersion, Option, Statement, Topic, VersionState

logger = logging.getLogger(__name__)
router = APIRouter()


class GuideSection(StrEnum):
    """Where a line goes in the full guide."""

    warning_signs = auto()
    medicines = auto()
    wound = auto()
    activity = auto()
    food = auto()
    follow_up = auto()
    other = auto()


WARNING_LEVELS = {ActionLevel.call_911, ActionLevel.call_clinic}

SECTION_OF_TOPIC = {
    Topic.pain: GuideSection.medicines,
    Topic.medicines: GuideSection.medicines,
    Topic.nausea: GuideSection.food,
    Topic.bleeding: GuideSection.wound,
    Topic.infection: GuideSection.wound,
    Topic.clot_signs: GuideSection.activity,
    Topic.food: GuideSection.food,
    Topic.activity: GuideSection.activity,
    Topic.lifting: GuideSection.activity,
    Topic.showering: GuideSection.wound,
    Topic.wound_care: GuideSection.wound,
    Topic.driving: GuideSection.activity,
    Topic.work: GuideSection.activity,
    Topic.follow_up: GuideSection.follow_up,
    Topic.other: GuideSection.other,
}

CONDITION_OF_OPTION = {
    Option.drain: "If you have a drain:",
    Option.stitches: "If you have stitches to remove:",
    Option.blood_thinner: "If you take a blood thinner:",
    Option.opioid: "If you take opioid pain medicine:",
    Option.acetaminophen: "If you take acetaminophen:",
}


class QuotedFromOut(CamelModel):
    """Whose words a line is, to show right below it. The whole credit is in the guide's credits."""

    text: str
    link: Optional[str]
    hint: Optional[str]  # beside the link, not a part of it


class LineOut(DatedLine):
    introduction: Optional[str]  # the start of the text, if it introduces one item of a list
    opening: Optional[str]  # the first row of the text, if it opens a list in the rows below it
    # Set when the line is for some patients only, unless its own words say so, or staff said that
    # this is one of them.
    condition: Optional[str]
    quoted_from: Optional[QuotedFromOut]  # empty: reworded, or its source doesn't ask for it
    group: LineGroup
    section: GuideSection


class OpenGuideOut(CamelModel):
    status: Literal["open"] = "open"
    is_demo: bool
    operation_name: str
    reader: Reader
    version_number: int
    daytime_phone: str
    after_hours_phone: str
    lines: list[LineOut]
    credits: list[str]
    is_drafted_by_ai: bool  # from the sources in credits
    signed_by_name: str
    signed_by_role: Optional[str]
    signed_on: date
    patient_url: str
    qr_code: str  # an image of patient_url, as a data URL, so it prints without a request


class WithdrawnGuideOut(CamelModel):
    status: Literal["withdrawn"] = "withdrawn"
    is_demo: bool
    daytime_phone: str
    after_hours_phone: str


PatientGuideOut = Annotated[Union[OpenGuideOut, WithdrawnGuideOut], Field(discriminator="status")]


@router.get("/api/patient-guides/{slug}", response_model=PatientGuideOut)
def get_patient_guide(
    slug: str, session: DatabaseSession, code: str = ""
) -> OpenGuideOut | WithdrawnGuideOut:
    opened = open_patient_link(session, slug)
    if opened is None:
        raise HTTPException(status_code=404, detail="No guide has this link")
    if isinstance(opened, WithdrawnGuide):
        return _withdrawn_guide(opened)
    return open_guide(*_copy_behind(opened, code))


def _copy_behind(newest: GuideVersion, code: str) -> tuple[GuideVersion, Choices]:
    """A copy fitted before an example was updated stays the one that the patient was given."""
    for version in versions_at_the_address_of(newest):
        choices = choices_behind(version.patient_slug, code)
        if choices:
            return version, choices
    return newest, NO_CHOICES


def _withdrawn_guide(withdrawn: WithdrawnGuide) -> WithdrawnGuideOut:
    return WithdrawnGuideOut(
        is_demo=withdrawn.was_demo,
        daytime_phone=withdrawn.daytime_phone,
        after_hours_phone=withdrawn.after_hours_phone,
    )


def open_guide(version: GuideVersion, choices: Choices) -> OpenGuideOut:
    lines = lines_in_copy(version.statements, choices)
    patient_url = _patient_url(patient_path(version, choices))
    return OpenGuideOut(
        is_demo=version.state is VersionState.demo,
        operation_name=version.guide.operation_name,
        reader=choices.reader,
        version_number=version.number,
        daytime_phone=version.daytime_phone,
        after_hours_phone=version.after_hours_phone,
        lines=[line_out(line, choices) for line in lines],
        credits=credits_of(lines),
        is_drafted_by_ai=version.drafting is not None,
        signed_by_name=version.signed_by_name,
        signed_by_role=version.signed_by_role,
        signed_on=version.signing_date,
        patient_url=patient_url,
        qr_code=_qr_code(patient_url),
    )


def patient_path(version: GuideVersion, choices: Choices) -> str:
    """The page that reads the code is src/app/h/[slug]/page.tsx."""
    code = code_for(version.patient_slug, choices)
    return f"/h/{patient_address(version)}" + (f"?c={code}" if code else "")


def line_out(statement: Statement, choices: Choices) -> LineOut:
    return LineOut(
        text=statement.text,
        introduction=introduction_of(statement.text),
        opening=opening_of(statement.text),
        condition=_condition(statement, choices),
        quoted_from=_quoted_from(statement),
        group=group_of(statement),
        section=_section(statement),
        first_day=statement.first_day,
        last_day=statement.last_day,
    )


def _condition(statement: Statement, choices: Choices) -> Optional[str]:
    option = statement.option
    if option is None or choices.applies(option) is Applies.yes:
        return None
    if says_whom_it_is_for(statement.text, option):
        return None
    return CONDITION_OF_OPTION[option]


def _quoted_from(statement: Statement) -> Optional[QuotedFromOut]:
    source = statement.source
    note = note_below_line(source, statement.text, statement.quote) if source else None
    return QuotedFromOut(text=note.text, link=note.link, hint=note.hint) if note else None


def _section(statement: Statement) -> GuideSection:
    if statement.action_level in WARNING_LEVELS:
        return GuideSection.warning_signs
    return SECTION_OF_TOPIC[statement.topic]


def credits_of(lines: list[Statement]) -> list[str]:
    """The credits the lines need, each once.

    Never adds a publisher's name: some licences forbid naming the publisher of
    reworded text, so only the credit itself may say whose text it is.
    """
    return list(dict.fromkeys(_credit(line) for line in lines if line.source))


def _credit(statement: Statement) -> str:
    source = statement.source
    try:
        return str(credit_for_line(source, statement.text, statement.quote))
    except Exception:
        # Whatever is wrong with a credit, the patient still needs the instructions.
        logger.exception("Statement %s shows its source's stored credit", statement.id)
        return source.credit


def _patient_url(path: str) -> str:
    base_url = os.getenv("PUBLIC_BASE_URL", "http://localhost:3000")
    return base_url.rstrip("/") + path


def _qr_code(url: str) -> str:
    image = io.BytesIO()
    qrcode.make(url).save(image, format="PNG")
    return f"data:image/png;base64,{base64.b64encode(image.getvalue()).decode()}"
