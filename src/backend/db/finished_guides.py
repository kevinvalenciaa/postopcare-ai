"""Which surgeries have a finished guide that everyone may be shown.

A guide made on the demo's own pages is never one: any visitor can make those, so its state is
"demo". Only a guide that a clinician on record approved counts, or an example that ships with
the app.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.ended_guides import has_ended
from db.example_addresses import EXAMPLE_ADDRESSES
from db.guides import open_patient_link, patient_address
from db.models import Guide, GuideVersion, VersionState


@dataclass(frozen=True)
class FinishedGuide:
    operation_name: str  # in the clinic's own words
    patient_slug: str
    is_example: bool
    review_id: Optional[str]  # examples only: nobody can change those from their review page


def finished_guide_for(session: Session, surgery_id: str) -> Optional[FinishedGuide]:
    approved = _newest_approved_version(session, surgery_id)
    if approved and not has_ended(approved.guide):
        return _finished(approved, is_example=False)
    return _example_for(session, surgery_id)


def example_guides(session: Session) -> list[FinishedGuide]:
    found = (_example_for(session, surgery_id) for surgery_id in EXAMPLE_ADDRESSES)
    return [example for example in found if example]


def _example_for(session: Session, surgery_id: str) -> Optional[FinishedGuide]:
    if surgery_id not in EXAMPLE_ADDRESSES:
        return None
    example = open_patient_link(session, EXAMPLE_ADDRESSES[surgery_id])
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
        patient_slug=patient_address(version),
        is_example=is_example,
        review_id=version.guide.public_id if is_example else None,
    )
