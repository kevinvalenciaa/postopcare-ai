"""Move guide versions between states, and open them by patient link.

    draft -> demo or approved -> withdrawn

Every function flushes but none commits, so a caller can group several in one
transaction. The database refuses a change that breaks a rule by raising
sqlalchemy.exc.IntegrityError; the rules are in db/migrations/versions/0002_guides.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import chain
from typing import Any, Optional

from sqlalchemy import func, inspect, select, text
from sqlalchemy.orm import Session

from core.licences import RewordingNotAllowed, is_unchanged, may_reword
from db.ended_guides import refuse_ended
from db.example_addresses import EXAMPLE_ADDRESSES, is_example
from db.models import Approver, Guide, GuideVersion, Statement, VersionState, utc_now
from db.random_ids import random_id

DEMO_REVIEWER = "Demo reviewer"
OPEN_STATES = (VersionState.demo, VersionState.approved)


@dataclass(frozen=True)
class Phones:
    """The clinic's numbers for patients to call. Empty until someone gives them."""

    daytime: Optional[str]
    after_hours: Optional[str]


@dataclass(frozen=True)
class WithdrawnGuide:
    """All a withdrawn link may show. It leaves out the content on purpose."""

    daytime_phone: str
    after_hours_phone: str
    withdrawn_at: datetime
    was_demo: bool


class ExampleIsFixed(Exception):
    """Every visitor shares the examples, so nobody can change one or close its link."""


def begin_reading(session: Session) -> None:
    """Read one state of the database from here on, whatever others save in the meantime.

    SQLite would otherwise give each query the newest state, so an answer could mix two of them.
    It refuses to save from a state that is no longer the newest, so roll back before a change.
    """
    session.execute(text("BEGIN"))


def begin_change(session: Session) -> None:
    """Take the database's write lock now, so nothing read from here on changes before the commit.

    SQLite would otherwise take it at the first write, after the reads that decided on it.
    """
    session.execute(text("BEGIN IMMEDIATE"))


def begin_change_if_unchanged(session: Session, version: GuideVersion) -> bool:
    """Take the write lock, and tell whether the version is still stored as this session read it.

    Only then does what was worked out from it before the lock, such as its problems, still count.
    """
    as_read = _stored_state(version)
    session.rollback()  # ends the reading, so that all of it is read again under the lock
    begin_change(session)
    return _stored_state(version) == as_read


def _stored_state(version: GuideVersion) -> list[tuple[Any, ...]]:
    """All that the review page and its rules read from the database."""
    guide = version.guide
    parts = (guide.versions, version.sources, version.statements, version.edits, version.decisions)
    return [_values(row) for row in chain([guide], *parts)]


def _values(row: Any) -> tuple[Any, ...]:
    return tuple(getattr(row, name) for name in columns_of(row))


def start_draft(
    session: Session,
    guide: Guide,
    model_version: Optional[str] = None,
    prompt_version: Optional[str] = None,
) -> GuideVersion:
    """Add an empty draft to a guide, new or existing."""
    session.add(guide)
    session.flush()
    last_number = session.scalar(
        select(func.max(GuideVersion.number)).where(GuideVersion.guide_id == guide.id)
    )
    draft = GuideVersion(
        guide=guide,
        number=(last_number or 0) + 1,
        model_version=model_version,
        prompt_version=prompt_version,
    )
    session.add(draft)
    session.flush()
    return draft


def copy_to_draft(session: Session, version: GuideVersion) -> GuideVersion:
    """Start a draft with a version's content. This is how a published guide is changed."""
    _refuse_example(version.guide)
    return _copy_into(session, version.guide, version)


def copy_to_new_guide(session: Session, version: GuideVersion) -> GuideVersion:
    """Start another guide with a version's content, at an address of its own."""
    guide = Guide(
        operation_name=version.guide.operation_name, surgery_id=version.guide.surgery_id
    )
    return _copy_into(session, guide, version)


def _copy_into(session: Session, guide: Guide, version: GuideVersion) -> GuideVersion:
    """What the reviewer decided comes along. Their edits don't: they are part of the content now."""
    draft = start_draft(session, guide, version.model_version, version.prompt_version)
    draft.daytime_phone = version.daytime_phone
    draft.after_hours_phone = version.after_hours_phone
    draft.drafting = version.drafting
    draft.ai_check = version.ai_check
    copied_sources = {source.id: _copy(source) for source in version.sources}
    draft.sources = list(copied_sources.values())
    draft.statements = [
        _copy(statement, source=copied_sources.get(statement.source_id))
        for statement in version.statements
    ]
    draft.decisions = [_copy(decision) for decision in version.decisions]
    session.flush()
    return draft


def publish_demo(
    session: Session, version: GuideVersion, utc_offset: timedelta = timedelta()
) -> None:
    """Freeze a draft and give it a patient link, marked as not reviewed by a clinician.

    The offset is the reviewer's, so that the date is the one on their own calendar.
    """
    _publish(
        session, version, VersionState.demo, signed_by_name=DEMO_REVIEWER, utc_offset=utc_offset
    )


def publish_example(session: Session, version: GuideVersion, signed_at: datetime) -> None:
    """Publish a guide that ships with the app as it was signed.

    Only its first version can have the example's address as its own link, because the database
    keeps a published link. `open_patient_link` leads from the address to the newest version.
    """
    is_first = version.number == 1
    _publish(
        session,
        version,
        VersionState.demo,
        signed_by_name=DEMO_REVIEWER,
        patient_slug=version.guide.public_id if is_first else None,
        signed_at=signed_at,
    )


def approve(session: Session, version: GuideVersion, approver_id: int) -> None:
    """Freeze a draft and give it a patient link, signed by a clinician on record."""
    approver = session.get_one(Approver, approver_id)
    _publish(
        session,
        version,
        VersionState.approved,
        approver_id=approver.id,
        signed_by_name=approver.name,
        signed_by_role=approver.role,
    )


def latest_version(session: Session, public_id: str) -> Optional[GuideVersion]:
    """The version behind a guide's address: its draft, or the last one published.

    Raises:
        GuideHasEnded: It was a visitor's, in the public demo.
    """
    version = session.scalar(
        select(GuideVersion)
        .join(Guide)
        .where(Guide.public_id == public_id)
        .order_by(GuideVersion.number.desc())
        .limit(1)
    )
    if version:
        refuse_ended(version.guide)
    return version


def newest_open_version(guide: Guide) -> Optional[GuideVersion]:
    """The newest version that patients can open."""
    return max(open_versions(guide), key=_number, default=None)


def open_versions(guide: Guide) -> list[GuideVersion]:
    return [version for version in guide.versions if version.state in OPEN_STATES]


def open_links_have_other_phones(draft: GuideVersion) -> bool:
    """Whether a link that stays open sends patients to a number the draft has changed."""
    return any(_phones(version) != _phones(draft) for version in open_versions(draft.guide))


def wording_is_allowed(statement: Statement) -> bool:
    """Whether the terms of a line's source allow its wording. If not, it has no credit to show."""
    source = statement.source
    return (
        source is None
        or is_unchanged(source, statement.text, statement.quote)
        or may_reword(source.licence)
    )


def require_allowed_wording(statement: Statement) -> None:
    if not wording_is_allowed(statement):
        raise RewordingNotAllowed(f"“{statement.source.title}” may only be quoted word for word")


def withdraw_guide(session: Session, guide: Guide, withdrawn_by: str) -> None:
    """Close every patient link the guide has, older versions included. Drafts stay."""
    _refuse_example(guide)
    open_versions = session.scalars(
        select(GuideVersion).where(
            GuideVersion.guide_id == guide.id, GuideVersion.state.in_(OPEN_STATES)
        )
    ).all()
    if not open_versions:
        raise ValueError("This guide has no open patient link to withdraw")
    for version in open_versions:
        version.state = VersionState.withdrawn
        version.withdrawn_by = withdrawn_by
        version.withdrawn_at = utc_now()
    session.flush()


def open_patient_link(session: Session, slug: str) -> GuideVersion | WithdrawnGuide | None:
    """Find what a patient link shows. None means no such link.

    A closed link gives the phone numbers of the newest version, since its own may be out of use.

    Raises:
        GuideHasEnded: It was a visitor's, in the public demo.
    """
    version = _version_behind(session, slug)
    if version is None:
        return None
    refuse_ended(version.guide)
    if version.state in OPEN_STATES:
        return version
    published = [each for each in version.guide.versions if each.state is not VersionState.draft]
    daytime_phone, after_hours_phone = _phones(max(published, key=_number))
    return WithdrawnGuide(
        daytime_phone=daytime_phone,
        after_hours_phone=after_hours_phone,
        withdrawn_at=version.withdrawn_at,
        was_demo=version.approver_id is None,
    )


def _version_behind(session: Session, slug: str) -> Optional[GuideVersion]:
    if slug in EXAMPLE_ADDRESSES.values():
        example = session.scalar(select(Guide).where(Guide.public_id == slug))
        return newest_open_version(example) if example else None
    # Drafts are left out by state too: their slug is NULL, so an empty slug would match one.
    return session.scalar(
        select(GuideVersion).where(
            GuideVersion.patient_slug == slug, GuideVersion.state != VersionState.draft
        )
    )


def patient_address(version: GuideVersion) -> str:
    """What a patient link ends with. All versions of an example share one."""
    return version.guide.public_id if is_example(version.guide) else version.patient_slug


def versions_at_the_address_of(version: GuideVersion) -> list[GuideVersion]:
    """The newest first, which is the one that opens without a code."""
    if not is_example(version.guide):
        return [version]
    return sorted(open_versions(version.guide), key=_number, reverse=True)


def _publish(
    session: Session,
    version: GuideVersion,
    state: VersionState,
    signed_by_name: str,
    signed_by_role: Optional[str] = None,
    approver_id: Optional[int] = None,
    utc_offset: timedelta = timedelta(),
    patient_slug: Optional[str] = None,
    signed_at: Optional[datetime] = None,
) -> None:
    for statement in version.statements:
        require_allowed_wording(statement)
    # Unsaved statements and sources have to go in while the version is still a draft.
    session.flush()
    version.state = state
    version.patient_slug = patient_slug or random_id()
    version.approver_id = approver_id
    version.signed_by_name = signed_by_name
    version.signed_by_role = signed_by_role
    version.signed_at = signed_at or utc_now()
    version.signed_on = (version.signed_at + utc_offset).date()
    session.flush()


def _refuse_example(guide: Guide) -> None:
    if is_example(guide):
        raise ExampleIsFixed(f"“{guide.operation_name}” is an example, so nobody can change it")


def _number(version: GuideVersion) -> int:
    return version.number


def _phones(version: GuideVersion) -> tuple[Optional[str], Optional[str]]:
    return version.daytime_phone, version.after_hours_phone


def _copy(row: Any, **links: Any) -> Any:
    not_copied = {"id", "version_id", "source_id"}
    values = {name: getattr(row, name) for name in columns_of(row) if name not in not_copied}
    return type(row)(**values, **links)


def columns_of(row: Any) -> list[str]:
    return inspect(type(row)).column_attrs.keys()
