"""What a patient link shows: the approved lines, sorted for the patient page.

GET /api/patient-guides/{slug}
"""

from __future__ import annotations

import base64
import io
import logging
import os
from datetime import date
from enum import StrEnum, auto
from typing import Annotated, Iterator, Literal, Optional, Union

import qrcode
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from sqlalchemy.orm import Session

from core.avoid_rule import is_avoid_line
from core.licences import credit_for_line
from db.guides import WithdrawnGuide, open_patient_link
from db.models import (
    ActionLevel,
    GuideVersion,
    Option,
    Statement,
    Topic,
    VersionState,
    get_session,
)

logger = logging.getLogger(__name__)
router = APIRouter()


class LineGroup(StrEnum):
    """The heading a line goes under."""

    call_911 = auto()
    call_clinic = auto()
    normal = auto()
    do = auto()
    avoid = auto()
    medicines = auto()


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


class _PatientModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class LineOut(_PatientModel):
    text: str  # exactly as stored
    condition: Optional[str]  # set when the line is for some patients only
    group: LineGroup
    section: GuideSection
    first_day: Optional[int]
    last_day: Optional[int]


class OpenGuideOut(_PatientModel):
    status: Literal["open"] = "open"
    is_demo: bool
    operation_name: str
    version_number: int
    daytime_phone: str
    after_hours_phone: str
    lines: list[LineOut]
    credits: list[str]
    signed_by_name: str
    signed_by_role: Optional[str]
    signed_on: date
    patient_url: str
    qr_code: str  # an image of patient_url, as a data URL, so it prints without a request


class WithdrawnGuideOut(_PatientModel):
    status: Literal["withdrawn"] = "withdrawn"
    is_demo: bool
    daytime_phone: str
    after_hours_phone: str


PatientGuideOut = Annotated[Union[OpenGuideOut, WithdrawnGuideOut], Field(discriminator="status")]


def _session() -> Iterator[Session]:
    with get_session() as session:
        yield session


@router.get("/api/patient-guides/{slug}", response_model=PatientGuideOut)
def get_patient_guide(
    slug: str, session: Annotated[Session, Depends(_session)]
) -> OpenGuideOut | WithdrawnGuideOut:
    opened = open_patient_link(session, slug)
    if opened is None:
        raise HTTPException(status_code=404, detail="No guide has this link")
    if isinstance(opened, WithdrawnGuide):
        return _withdrawn_guide(opened)
    return _open_guide(opened)


def _withdrawn_guide(withdrawn: WithdrawnGuide) -> WithdrawnGuideOut:
    return WithdrawnGuideOut(
        is_demo=withdrawn.was_demo,
        daytime_phone=withdrawn.daytime_phone,
        after_hours_phone=withdrawn.after_hours_phone,
    )


def _open_guide(version: GuideVersion) -> OpenGuideOut:
    patient_url = _patient_url(version.patient_slug)
    return OpenGuideOut(
        is_demo=version.state is VersionState.demo,
        operation_name=version.guide.operation_name,
        version_number=version.number,
        daytime_phone=version.daytime_phone,
        after_hours_phone=version.after_hours_phone,
        lines=[_line(statement) for statement in version.statements],
        credits=credits_of(version),
        signed_by_name=version.signed_by_name,
        signed_by_role=version.signed_by_role,
        signed_on=version.signed_at.date(),
        patient_url=patient_url,
        qr_code=_qr_code(patient_url),
    )


def _line(statement: Statement) -> LineOut:
    return LineOut(
        text=statement.text,
        condition=CONDITION_OF_OPTION[statement.option] if statement.option else None,
        group=_group(statement),
        section=_section(statement),
        first_day=statement.first_day,
        last_day=statement.last_day,
    )


def _group(statement: Statement) -> LineGroup:
    if statement.action_level is not ActionLevel.none:
        return LineGroup(statement.action_level)
    if statement.topic is Topic.medicines:
        return LineGroup.medicines
    return LineGroup.avoid if is_avoid_line(statement.text) else LineGroup.do


def _section(statement: Statement) -> GuideSection:
    if statement.action_level in WARNING_LEVELS:
        return GuideSection.warning_signs
    return SECTION_OF_TOPIC[statement.topic]


def credits_of(version: GuideVersion) -> list[str]:
    """The credits the lines need, each once.

    Never adds a publisher's name: some licences forbid naming the publisher of
    reworded text, so only the credit itself may say whose text it is.
    """
    sourced = [statement for statement in version.statements if statement.source]
    return list(dict.fromkeys(_credit(statement) for statement in sourced))


def _credit(statement: Statement) -> str:
    source = statement.source
    try:
        return str(credit_for_line(source, statement.text, statement.quote))
    except Exception:
        # Whatever is wrong with a credit, the patient still needs the instructions.
        logger.exception("Statement %s shows its source's stored credit", statement.id)
        return source.credit


def _patient_url(slug: str) -> str:
    base_url = os.getenv("PUBLIC_BASE_URL", "http://localhost:3000")
    return f"{base_url.rstrip('/')}/h/{slug}"


def _qr_code(url: str) -> str:
    image = io.BytesIO()
    qrcode.make(url).save(image, format="PNG")
    return f"data:image/png;base64,{base64.b64encode(image.getvalue()).decode()}"
