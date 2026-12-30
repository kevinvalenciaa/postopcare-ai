"""Which surgeries have a finished guide that everyone may be shown.

A guide made on the demo's own pages is never one: any visitor can make those, so its state is
"demo". Only a guide that a clinician on record approved counts, or an example that ships with
the app.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.guides import open_patient_link
from db.models import Guide, GuideVersion, VersionState

# The patient link of each example guide that ships with the app, by surgery id. None yet.
EXAMPLE_GUIDES: Mapping[str, str] = {}


@dataclass(frozen=True)
class FinishedGuide:
    operation_name: str  # in the clinic's own words
    patient_slug: str
    is_example: bool


def finished_guide_for(session: Session, surgery_id: str) -> Optional[FinishedGuide]:
    approved = _newest_approved_version(session, surgery_id)
    if approved:
        return _finished(approved, is_example=False)
    if surgery_id not in EXAMPLE_GUIDES:
        return None
    example = open_patient_link(session, EXAMPLE_GUIDES[surgery_id])
    return _finished(example, is_example=True) if isinstance(example, GuideVersion) else None


def _newest_approved_version(session: Session, surgery_id: str) -> Optional[GuideVersion]:
    return session.scalar(
        select(GuideVersion)
        .join(Guide)
        .where(Guide.surgery_id == surgery_id, GuideVersion.state == VersionState.approved)
        .order_by(GuideVersion.signed_at.desc(), GuideVersion.id.desc())
        .limit(1)
    )


def _finished(version: GuideVersion, is_example: bool) -> FinishedGuide:
    return FinishedGuide(
        operation_name=version.guide.operation_name,
        patient_slug=version.patient_slug,
        is_example=is_example,
    )
