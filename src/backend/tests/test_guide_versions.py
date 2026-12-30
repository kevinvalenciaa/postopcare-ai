from datetime import date, datetime
from typing import Callable

import pytest
from sqlalchemy import delete, insert, literal_column, select, update
from sqlalchemy.exc import IntegrityError, NoResultFound, StatementError
from sqlalchemy.orm import Session

from core.licences import Licence, RewordingNotAllowed
from db.guides import (
    DEMO_REVIEWER,
    WithdrawnGuide,
    approve,
    copy_to_draft,
    latest_version,
    newest_open_version,
    open_patient_link,
    publish_demo,
    start_draft,
    withdraw_guide,
)
from db.models import (
    Approver,
    Choice,
    Guide,
    GuideVersion,
    Origin,
    ReviewDecision,
    Source,
    Statement,
    StatementEdit,
    Topic,
    VersionState,
    utc_now,
)

CONTENT_TABLES = [Source, Statement, StatementEdit, ReviewDecision]
CHANGED_BY_WITHDRAWAL = {"state", "withdrawn_by", "withdrawn_at"}
WITHDRAWAL = {
    "state": VersionState.withdrawn,
    "withdrawn_by": "x",
    "withdrawn_at": datetime(2026, 12, 25),
}
CHANGED = literal_column("12345")
FROZEN_COLUMNS = [
    column.name
    for column in GuideVersion.__table__.columns
    if column.name not in CHANGED_BY_WITHDRAWAL
]


def make_source() -> Source:
    return Source(
        publisher="Your clinic",
        title="After gallbladder surgery",
        licence="clinic",
        credit="Your clinic",
        text="No lifting over 10 lb.",
        fetched_on=date(2026, 12, 25),
    )


def make_statement() -> Statement:
    return Statement(
        position=1,
        topic=Topic.lifting,
        text="Don't lift more than 10 lb.",
        origin=Origin.clinic,
        quote="No lifting over 10 lb.",
        numbers=[{"value": 10, "unit": "lb"}],
    )


def make_edit() -> StatementEdit:
    return StatementEdit(before={"text": "No heavy lifting."}, after={"text": "10 lb"})


def make_decision() -> ReviewDecision:
    return ReviewDecision(
        key="missing:work",
        choice=Choice.not_needed,
        about="No line is about going back to work.",
    )


def approval_by(approver_id: int | None) -> dict:
    """What approve() writes, for tests that go around it."""
    return {
        "state": VersionState.approved,
        "patient_slug": "abc",
        "approver_id": approver_id,
        "signed_by_name": "x",
        "signed_by_role": "x",
        "signed_at": utc_now(),
    }


@pytest.fixture
def approver(session: Session) -> Approver:
    approver = Approver(name="Dr. Ada Okafor", role="Surgeon")
    session.add(approver)
    session.flush()
    return approver


@pytest.fixture
def draft(session: Session) -> GuideVersion:
    guide = Guide(operation_name="Gallbladder removal")
    draft = start_draft(
        session, guide, model_version="model-1", prompt_version="prompt-1"
    )
    draft.daytime_phone = "555-0100"
    draft.after_hours_phone = "555-0199"
    draft.sources = [make_source()]
    draft.statements = [make_statement()]
    draft.statements[0].source = draft.sources[0]
    draft.edits = [make_edit()]
    draft.decisions = [make_decision()]
    session.flush()
    return draft


@pytest.fixture(params=["demo", "approved"])
def published(
    request: pytest.FixtureRequest,
    session: Session,
    draft: GuideVersion,
    approver: Approver,
) -> GuideVersion:
    if request.param == "demo":
        publish_demo(session, draft)
    else:
        approve(session, draft, approver.id)
    return draft


# Drafts


def test_new_version_starts_as_a_draft(draft: GuideVersion):
    assert draft.state is VersionState.draft


@pytest.mark.parametrize("state", ["demo", "approved", "withdrawn"])
def test_version_cannot_be_created_past_draft(
    session: Session, draft: GuideVersion, state: str
):
    with pytest.raises(IntegrityError, match="must start as a draft"):
        session.execute(
            insert(GuideVersion).values(guide_id=draft.guide_id, number=2, state=state)
        )


def test_versions_are_numbered_within_their_guide(
    session: Session, draft: GuideVersion
):
    assert (draft.number, start_draft(session, draft.guide).number) == (1, 2)


def test_draft_content_can_be_edited(session: Session, draft: GuideVersion):
    draft.statements[0].text = "Don't lift more than 15 lb."
    session.flush()


def test_draft_can_be_deleted_with_its_content(session: Session, draft: GuideVersion):
    session.delete(draft)
    session.flush()
    assert session.scalars(select(Statement)).all() == []


def test_statement_cannot_quote_a_source_from_another_version(
    session: Session, draft: GuideVersion
):
    other = start_draft(session, draft.guide)
    other.statements = [make_statement()]
    other.statements[0].source = draft.sources[0]
    with pytest.raises(IntegrityError, match="FOREIGN KEY"):
        session.flush()


def test_unknown_topic_is_refused(session: Session, draft: GuideVersion):
    draft.statements[0].topic = "gardening"
    with pytest.raises(
        StatementError, match="'gardening' is not among the defined enum values"
    ):
        session.flush()


def test_unknown_option_is_refused(session: Session, draft: GuideVersion):
    draft.statements[0].option = "crutches"
    with pytest.raises(
        StatementError, match="'crutches' is not among the defined enum values"
    ):
        session.flush()


# Patient links


def test_draft_has_no_patient_link(draft: GuideVersion):
    assert draft.patient_slug is None


def test_draft_cannot_be_given_a_patient_link(session: Session, draft: GuideVersion):
    draft.patient_slug = "abc"
    with pytest.raises(IntegrityError, match="only_drafts_have_no_link"):
        session.flush()


def test_looking_up_a_drafts_link_finds_nothing(session: Session, draft: GuideVersion):
    assert open_patient_link(session, draft.patient_slug) is None


def test_unknown_link_finds_nothing(session: Session, published: GuideVersion):
    assert open_patient_link(session, "no-such-link") is None


def test_published_link_opens_its_version(session: Session, published: GuideVersion):
    assert open_patient_link(session, published.patient_slug) is published


# Demo and approval


def test_demo_is_signed_as_the_demo_reviewer(session: Session, draft: GuideVersion):
    publish_demo(session, draft)
    assert (draft.state, draft.signed_by_name) == (VersionState.demo, DEMO_REVIEWER)


def test_approval_needs_an_approver_on_record(session: Session, draft: GuideVersion):
    with pytest.raises(NoResultFound):
        approve(session, draft, approver_id=1)


def test_database_refuses_approval_without_an_approver(
    session: Session, draft: GuideVersion
):
    with pytest.raises(IntegrityError, match="approved_needs_an_approver"):
        session.execute(update(GuideVersion).values(approval_by(None)))


def test_database_refuses_approval_by_an_unknown_approver(
    session: Session, draft: GuideVersion
):
    with pytest.raises(IntegrityError, match="FOREIGN KEY"):
        session.execute(update(GuideVersion).values(approval_by(1)))


@pytest.mark.parametrize("missing", ["signed_by_name", "signed_by_role", "signed_at"])
def test_database_refuses_approval_with_part_of_the_signature_missing(
    session: Session, draft: GuideVersion, approver: Approver, missing: str
):
    with pytest.raises(
        IntegrityError, match="only_drafts_are_unsigned|approver_has_a_role"
    ):
        session.execute(
            update(GuideVersion).values({**approval_by(approver.id), missing: None})
        )


def test_demo_cannot_become_approved(
    session: Session, draft: GuideVersion, approver: Approver
):
    publish_demo(session, draft)
    with pytest.raises(IntegrityError, match="A published version|change of state"):
        approve(session, draft, approver.id)


def test_new_database_has_no_approvers(session: Session):
    assert session.scalars(select(Approver)).all() == []


@pytest.mark.parametrize("phone", ["daytime_phone", "after_hours_phone"])
@pytest.mark.parametrize("missing", [None, ""])
def test_publishing_needs_both_phone_numbers(
    session: Session, draft: GuideVersion, phone: str, missing: str | None
):
    setattr(draft, phone, missing)
    with pytest.raises(IntegrityError, match="published_needs_phone_numbers"):
        publish_demo(session, draft)


def test_reworded_line_is_not_published_if_its_source_forbids_it(
    session: Session, draft: GuideVersion
):
    draft.sources[0].licence = Licence.ahrq
    with pytest.raises(RewordingNotAllowed, match="word for word"):
        publish_demo(session, draft)


def test_unsaved_statements_are_published_too(session: Session, draft: GuideVersion):
    draft.statements.append(make_statement())
    publish_demo(session, draft)
    assert len(session.scalars(select(Statement)).all()) == 2


def test_approval_is_kept(session: Session, draft: GuideVersion, approver: Approver):
    before = utc_now()
    approve(session, draft, approver.id)
    session.commit()

    assert (draft.signed_by_name, draft.signed_by_role) == ("Dr. Ada Okafor", "Surgeon")
    assert before <= draft.signed_at <= utc_now()
    assert (draft.model_version, draft.prompt_version) == ("model-1", "prompt-1")
    assert [source.title for source in draft.sources] == ["After gallbladder surgery"]
    assert [edit.before for edit in draft.edits] == [{"text": "No heavy lifting."}]


def test_approval_keeps_the_name_it_was_signed_with(
    session: Session, draft: GuideVersion, approver: Approver
):
    approve(session, draft, approver.id)
    approver.name = "Dr. Ada Lee"
    session.commit()
    assert draft.signed_by_name == "Dr. Ada Okafor"


# Frozen once published. Bulk statements skip the ORM, so these show the database refusing.


@pytest.mark.parametrize("column", FROZEN_COLUMNS)
def test_published_version_cannot_be_edited(
    session: Session, published: GuideVersion, column: str
):
    with pytest.raises(IntegrityError, match="cannot be edited"):
        session.execute(update(GuideVersion).values({column: CHANGED}))


@pytest.mark.parametrize("column", FROZEN_COLUMNS)
def test_withdrawal_cannot_edit_anything_else(
    session: Session, published: GuideVersion, column: str
):
    with pytest.raises(IntegrityError, match="cannot be edited"):
        session.execute(update(GuideVersion).values({column: CHANGED, **WITHDRAWAL}))


def test_record_of_a_withdrawal_cannot_be_edited(
    session: Session, published: GuideVersion
):
    withdraw_guide(session, published.guide, withdrawn_by="Dr. Ada Okafor")
    published.withdrawn_by = "Someone else"
    with pytest.raises(IntegrityError, match="cannot be edited"):
        session.flush()


def test_published_version_cannot_return_to_draft(
    session: Session, published: GuideVersion
):
    published.state = VersionState.draft
    with pytest.raises(IntegrityError, match="cannot make this change of state"):
        session.flush()


def test_published_version_cannot_be_deleted(session: Session, published: GuideVersion):
    with pytest.raises(IntegrityError, match="cannot be deleted"):
        session.execute(delete(GuideVersion))


def test_published_guide_cannot_be_linked_to_another_surgery(
    session: Session, published: GuideVersion
):
    published.guide.surgery_id = "hip-replacement"
    with pytest.raises(IntegrityError, match="surgery of a published guide"):
        session.flush()


def test_published_operation_cannot_be_renamed(
    session: Session, published: GuideVersion
):
    published.guide.operation_name = "Hernia repair"
    with pytest.raises(IntegrityError, match="operation of a published guide"):
        session.flush()


@pytest.mark.parametrize("table", CONTENT_TABLES)
def test_published_content_cannot_be_edited(
    session: Session, published: GuideVersion, table: type
):
    with pytest.raises(IntegrityError, match="cannot be edited"):
        session.execute(update(table).values(version_id=published.id))


@pytest.mark.parametrize("table", CONTENT_TABLES)
def test_published_content_cannot_be_deleted(
    session: Session, published: GuideVersion, table: type
):
    with pytest.raises(IntegrityError, match="cannot be edited"):
        session.execute(delete(table))


def test_published_version_cannot_be_replaced(
    session: Session, published: GuideVersion
):
    draft = {
        "id": published.id,
        "guide_id": published.guide_id,
        "number": 2,
        "state": "draft",
    }
    with pytest.raises(IntegrityError, match="cannot be deleted"):
        session.execute(insert(GuideVersion).prefix_with("OR REPLACE").values(draft))


@pytest.mark.parametrize("content", ["sources", "statements", "edits", "decisions"])
def test_published_content_cannot_be_replaced_by_draft_content(
    session: Session, published: GuideVersion, content: str
):
    draft = start_draft(session, published.guide)
    row = getattr(published, content)[0]
    table = type(row).__table__
    values = {column.name: getattr(row, column.name) for column in table.columns}
    values |= {"version_id": draft.id}
    if content == "statements":
        values |= {"source_id": None}
    with pytest.raises(IntegrityError, match="cannot be edited"):
        session.execute(insert(table).prefix_with("OR REPLACE").values(values))


@pytest.mark.parametrize(
    "make_row", [make_source, make_statement, make_edit, make_decision]
)
def test_content_cannot_be_added_to_a_published_version(
    session: Session, published: GuideVersion, make_row: Callable
):
    row = make_row()
    row.version_id = published.id
    session.add(row)
    with pytest.raises(IntegrityError, match="cannot be edited"):
        session.flush()


@pytest.mark.parametrize("table", CONTENT_TABLES)
def test_draft_content_cannot_be_moved_into_a_published_version(
    session: Session, published: GuideVersion, table: type
):
    draft = copy_to_draft(session, published)
    draft.edits = [make_edit()]
    session.flush()
    with pytest.raises(IntegrityError, match="cannot be edited"):
        session.execute(
            update(table)
            .where(table.version_id == draft.id)
            .values(version_id=published.id)
        )


# Changing a published guide


def test_copy_of_a_published_version_is_a_draft(
    session: Session, published: GuideVersion
):
    copy = copy_to_draft(session, published)
    assert (copy.state, copy.number, copy.patient_slug) == (VersionState.draft, 2, None)


def test_copied_statement_quotes_the_copied_source(
    session: Session, published: GuideVersion
):
    copy = copy_to_draft(session, published)
    assert copy.statements[0].source is copy.sources[0]
    assert copy.sources[0] is not published.sources[0]


def test_copy_keeps_every_statement_field(session: Session, published: GuideVersion):
    copy = copy_to_draft(session, published)
    assert _content(copy.statements[0]) == _content(published.statements[0])


def _content(statement: Statement) -> dict:
    return {
        column.name: getattr(statement, column.name)
        for column in Statement.__table__.columns
        if column.name not in {"id", "version_id", "source_id"}
    }


def test_copy_keeps_what_stayed_out_of_the_sheet(session: Session, draft: GuideVersion):
    draft.sources[0].left_out = ["Page 1 of 2"]
    session.flush()
    assert copy_to_draft(session, draft).sources[0].left_out == ["Page 1 of 2"]


def test_copy_keeps_what_the_reviewer_decided(
    session: Session, published: GuideVersion
):
    [decision] = copy_to_draft(session, published).decisions
    assert (decision.key, decision.choice) == ("missing:work", Choice.not_needed)


def test_copy_starts_without_edits(session: Session, published: GuideVersion):
    assert copy_to_draft(session, published).edits == []


def test_address_finds_the_published_version(session: Session, published: GuideVersion):
    assert latest_version(session, published.guide.public_id) is published


def test_address_finds_the_draft_of_a_published_guide(
    session: Session, published: GuideVersion
):
    draft = copy_to_draft(session, published)
    assert latest_version(session, published.guide.public_id) is draft


def test_unknown_address_finds_nothing(session: Session, draft: GuideVersion):
    assert latest_version(session, "no-such-guide") is None


def test_patients_keep_the_published_version_beside_a_draft(
    session: Session, published: GuideVersion
):
    draft = copy_to_draft(session, published)
    session.refresh(draft.guide)
    assert newest_open_version(draft.guide) is published


def test_draft_is_not_open_to_patients(draft: GuideVersion):
    assert newest_open_version(draft.guide) is None


# Withdrawal


def test_withdrawal_is_recorded(session: Session, published: GuideVersion):
    before = utc_now()
    withdraw_guide(session, published.guide, withdrawn_by="Dr. Ada Okafor")
    assert (published.state, published.withdrawn_by) == (
        VersionState.withdrawn,
        "Dr. Ada Okafor",
    )
    assert before <= published.withdrawn_at <= utc_now()


@pytest.mark.parametrize("missing", ["withdrawn_by", "withdrawn_at"])
def test_withdrawal_cannot_go_unrecorded(
    session: Session, published: GuideVersion, missing: str
):
    with pytest.raises(IntegrityError, match="withdrawal_is_recorded"):
        session.execute(update(GuideVersion).values({**WITHDRAWAL, missing: None}))


def test_withdrawn_link_shows_no_content(session: Session, published: GuideVersion):
    was_demo = published.state is VersionState.demo
    withdraw_guide(session, published.guide, withdrawn_by="Dr. Ada Okafor")
    assert open_patient_link(session, published.patient_slug) == WithdrawnGuide(
        daytime_phone="555-0100",
        after_hours_phone="555-0199",
        withdrawn_at=published.withdrawn_at,
        was_demo=was_demo,
    )


def test_closed_link_ignores_the_numbers_of_a_draft(
    session: Session, published: GuideVersion
):
    copy_to_draft(session, published).daytime_phone = "555-0142"
    withdraw_guide(session, published.guide, withdrawn_by="Dr. Ada Okafor")
    assert (
        open_patient_link(session, published.patient_slug).daytime_phone == "555-0100"
    )


def test_version_signed_before_its_day_was_kept_shows_the_utc_day():
    version = GuideVersion(signed_at=datetime(2026, 12, 26, 1, 30))
    assert version.signing_date == date(2026, 12, 26)


def test_withdrawal_keeps_the_signature(session: Session, published: GuideVersion):
    signature = (
        published.signed_by_name,
        published.signed_by_role,
        published.signed_at,
    )
    withdraw_guide(session, published.guide, withdrawn_by="Dr. Ada Okafor")
    session.commit()
    assert (
        published.signed_by_name,
        published.signed_by_role,
        published.signed_at,
    ) == signature


def test_withdrawal_closes_older_versions_too(
    session: Session, published: GuideVersion
):
    publish_demo(session, copy_to_draft(session, published))
    withdraw_guide(session, published.guide, withdrawn_by="Dr. Ada Okafor")
    assert {version.state for version in published.guide.versions} == {
        VersionState.withdrawn
    }


def test_withdrawal_leaves_drafts_alone(session: Session, published: GuideVersion):
    draft = copy_to_draft(session, published)
    withdraw_guide(session, published.guide, withdrawn_by="Dr. Ada Okafor")
    assert draft.state is VersionState.draft


def test_withdrawing_a_guide_with_no_open_link_fails(
    session: Session, draft: GuideVersion
):
    with pytest.raises(ValueError, match="no open patient link"):
        withdraw_guide(session, draft.guide, withdrawn_by="Dr. Ada Okafor")


def test_draft_cannot_be_withdrawn(session: Session, draft: GuideVersion):
    draft.state = VersionState.withdrawn
    with pytest.raises(IntegrityError, match="cannot make this change of state"):
        session.flush()


def test_withdrawn_version_cannot_be_reopened(
    session: Session, published: GuideVersion
):
    reopened = published.state
    withdraw_guide(session, published.guide, withdrawn_by="Dr. Ada Okafor")
    published.state = reopened
    with pytest.raises(IntegrityError, match="cannot make this change of state"):
        session.flush()
