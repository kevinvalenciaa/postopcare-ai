"""Settle a draft's problems, change its lines and approve it.

GET    /api/guides/{id}/review             the draft and what is left to do, or the approved version
GET    /api/guides/{id}/status             only whether it is a draft or approved
PUT    /api/guides/{id}/phones             both phone numbers
POST   /api/guides/{id}/lines              a new line
PUT    /api/guides/{id}/lines              new wording, topic, group or readers for some lines
DELETE /api/guides/{id}/lines/{line}
POST   /api/guides/{id}/lines/{line}/write-out  several lines in the place of a table
POST   /api/guides/{id}/problems/keep      settle a problem without a change
POST   /api/guides/{id}/suggestions/add    put a suggested line in the guide
POST   /api/guides/{id}/suggestions/skip
POST   /api/guides/{id}/left-out/add       put a passage that no line covers in the guide
POST   /api/guides/{id}/left-out/confirm   leave it out on purpose
POST   /api/guides/{id}/topics/confirm     say that the drafted lines on a topic match their sources
DELETE /api/guides/{id}/edits/{edit}       undo a change to a line
DELETE /api/guides/{id}/decisions/{decision}  undo any answer that changed no line
POST   /api/guides/{id}/ai-check           let the AI model check the guide again
POST   /api/guides/{id}/approval           lock the draft and open its patient page
POST   /api/guides/{id}/draft              start a draft from the approved version, but not from
                                           an example's: api/guides.py copies those

Every change names the revision it was made on, in If-Match, and answers with the new review. It
is refused if the guide has changed since, so nobody changes or approves what they haven't seen.
A change to a line that is there also says what the page showed of it, and so does undoing one. An
id isn't enough: the page can hold a form for longer than the line stays as it was, and SQLite gives
the id of a deleted last line to the next new one.
A change to an unclear table or list is also refused if some of its items are then in no line, until
the reviewer says to leave them out.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Annotated, Iterable, Literal, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ConfigDict, Field, StringConstraints
from sqlalchemy.orm import Session

from api.live_ai import LiveAiToday
from api.model_answers import answer_from_the_model
from api.review_shown import (
    EditOut,
    LineShown,
    ReviewOut,
    VersionShown,
    draft_shown,
    edit_shown,
    line_shown,
    version_shown,
)
from api.shared import CamelModel, DatabaseSession, ReadingSession
from api.typed_text import ConfirmedDetails, PhoneNumber, TypedText, refuse_patient_details
from core.ai_check.checker import check_lines, with_earlier_findings
from core.ai_check.record import ai_check_of
from core.ai_check.shown import shown_guide
from core.checks import Kind
from core.checks.findings import LeftOut
from core.licences import RewordingNotAllowed
from core.llm_client import has_api_key
from core.patient_details import find_patient_details
from core.review import changes, confirmations, decisions
from core.review.audiences import Audience
from core.review.line_groups import GroupNotChosen
from core.review.listed_items import ItemsInNoLine, ListedItem, in_no_line, items_of
from core.review.state import Review, Suggestion, review_of
from core.review.written_out import lines_written
from db.guides import (
    DEMO_REVIEWER,
    ExampleIsFixed,
    begin_change,
    begin_change_if_unchanged,
    begin_reading,
    copy_to_draft,
    latest_version,
    newest_open_version,
    publish_demo,
    withdraw_guide,
)
from db.models import (
    ActionLevel,
    GuideVersion,
    Statement,
    StatementEdit,
    Topic,
    VersionState,
)

router = APIRouter(prefix="/api/guides/{public_id}")

LineText = Annotated[TypedText, StringConstraints(strip_whitespace=True)]


class _In(CamelModel):
    model_config = ConfigDict(extra="forbid")


class LineIn(_In):
    text: LineText
    topic: Topic
    action_level: Optional[ActionLevel] = None  # empty: the reviewer left the group alone
    audience: Optional[Audience] = None  # empty: the reviewer left alone whom it is for

    def written(self) -> changes.WrittenLine:
        return changes.WrittenLine(self.text, self.topic, self.action_level, self.audience)


class NewLineIn(LineIn):
    confirmed_details: ConfirmedDetails = ()


class ChangedLineIn(LineIn):
    id: int
    was: LineShown  # when the reviewer started on it


class LeavingOutIn(_In):
    left_out: tuple[str, ...] = ()  # items that the reviewer said to leave out


class DeletedLineIn(LeavingOutIn):
    was: LineShown


class ChangedLinesIn(LeavingOutIn):
    lines: Annotated[list[ChangedLineIn], Field(min_length=1)]
    confirmed_details: ConfirmedDetails = ()


class WrittenOutIn(LeavingOutIn):
    was: LineShown
    text: TypedText  # a tab at an end is an empty cell of a table
    topic: Topic
    confirmed_details: ConfirmedDetails = ()


class UndoneIn(_In):
    """The change to undo, as the page showed it."""

    before: Optional[LineShown]
    after: Optional[LineShown]


class PhonesIn(_In):
    daytime_phone: PhoneNumber
    after_hours_phone: PhoneNumber
    confirmed_details: ConfirmedDetails = ()


class KeyIn(_In):
    key: str


class TopicIn(_In):
    topic: Topic


class ApprovalIn(_In):
    close_older_links: bool = False
    # Where the reviewer is, such as -300 in New York. It decides the day they signed on.
    utc_offset_minutes: Annotated[int, Field(ge=-12 * 60, le=14 * 60)] = 0


class StatusOut(CamelModel):
    status: Literal["draft", "published"]  # as in ReviewOut


class RefusalOut(CamelModel):
    detail: str
    review: ReviewOut


class ChangeRefused(Exception):
    """The guide isn't in a state that allows the change. The answer shows the state it is in."""

    def __init__(self, status_code: int, detail: str, review: VersionShown) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.refusal = RefusalOut(detail=detail, review=review)


def report_refusal(_request: Request, error: ChangeRefused) -> JSONResponse:
    content = error.refusal.model_dump(mode="json", by_alias=True)
    return JSONResponse(status_code=error.status_code, content=content)


def report_wording_not_allowed(_request: Request, _error: RewordingNotAllowed) -> JSONResponse:
    detail = "This source’s terms don’t allow other words. Use its exact words, or write your own."
    return JSONResponse(status_code=409, content={"detail": detail})


def report_group_not_chosen(_request: Request, _error: GroupNotChosen) -> JSONResponse:
    detail = (
        "It isn’t clear from the new words whether patients should get help. "
        "Choose a group for the line."
    )
    return JSONResponse(status_code=409, content={"detail": detail, "isGroupMissing": True})


def report_example_is_fixed(_request: Request, _error: ExampleIsFixed) -> JSONResponse:
    detail = "This is an example guide, so nobody can change it. Start a copy of it instead."
    return JSONResponse(status_code=409, content={"detail": detail})


class ItemsInNoLineOut(CamelModel):
    detail: str
    items_in_no_line: tuple[str, ...]


def report_items_in_no_line(_request: Request, found: ItemsInNoLine) -> JSONResponse:
    content = ItemsInNoLineOut(
        detail="Some items are in no line. Nothing was saved.", items_in_no_line=found.items
    )
    return JSONResponse(status_code=409, content=content.model_dump(mode="json", by_alias=True))


def _latest(public_id: str, session: Session) -> GuideVersion:
    version = latest_version(session, public_id)
    if version is None:
        raise HTTPException(status_code=404, detail="No guide has this address")
    return version


def _latest_to_show(public_id: str, session: ReadingSession) -> GuideVersion:
    return _latest(public_id, session)


def _draft(public_id: str, session: Session) -> GuideVersion:
    version = _latest(public_id, session)
    if version.state is not VersionState.draft:
        shown = version_shown(version, date.today())
        raise ChangeRefused(409, "This version is approved, so it can’t be changed.", shown)
    return version


def _review_on_screen(
    public_id: str, session: DatabaseSession, if_match: Annotated[str, Header()]
) -> Review:
    """The draft, held for one change. Refused unless it is what the page shows.

    The rules take their time, so they run before anyone else is kept from saving. If someone saved
    something in this guide until then, they run again on that.
    """
    today = date.today()
    while True:
        begin_reading(session)
        review = review_of(_draft(public_id, session), today)
        shown = draft_shown(review, today)
        if shown.revision != if_match:
            raise ChangeRefused(412, "This guide has changed since you opened this page.", shown)
        if begin_change_if_unchanged(session, review.draft):
            return review
        session.rollback()


LatestVersion = Annotated[GuideVersion, Depends(_latest_to_show)]
ReviewOnScreen = Annotated[Review, Depends(_review_on_screen)]


@router.get("/review", response_model=ReviewOut)
def show_review(version: LatestVersion) -> VersionShown:
    return version_shown(version, date.today())


@router.get("/status", response_model=StatusOut)
def show_status(version: LatestVersion) -> StatusOut:
    is_draft = version.state is VersionState.draft
    return StatusOut(status="draft" if is_draft else "published")


@router.put("/phones", response_model=ReviewOut)
def change_phones(
    phones: PhonesIn, review: ReviewOnScreen, session: DatabaseSession
) -> VersionShown:
    draft = review.draft
    _refuse_new_patient_details(
        [phones.daytime_phone, phones.after_hours_phone],
        [draft.daytime_phone or "", draft.after_hours_phone or ""],
        phones.confirmed_details,
    )
    draft.daytime_phone = phones.daytime_phone or None
    draft.after_hours_phone = phones.after_hours_phone or None
    return _saved(session, draft)


@router.post("/lines", response_model=ReviewOut)
def add_line(line: NewLineIn, review: ReviewOnScreen, session: DatabaseSession) -> VersionShown:
    refuse_patient_details([line.text], line.confirmed_details)
    changes.add_line(session, review.draft, line.written())
    return _saved(session, review.draft)


@router.put("/lines", response_model=ReviewOut)
def change_lines(
    changed: ChangedLinesIn, review: ReviewOnScreen, session: DatabaseSession
) -> VersionShown:
    rows = [(_line_as_shown(review, line.id, line.was), line) for line in changed.lines]
    _refuse_new_patient_details(
        [line.text for line in changed.lines],
        [row.text for row, _ in rows],
        changed.confirmed_details,
    )
    items = _items_to_keep(review, [row for row, _ in rows])
    for row, line in rows:
        changes.change_line(session, row, line.written())
    _refuse_to_lose(items, review.draft, changed.left_out)
    return _saved(session, review.draft)


@router.delete("/lines/{line_id}", response_model=ReviewOut)
def delete_line(
    line_id: int, deleted: DeletedLineIn, review: ReviewOnScreen, session: DatabaseSession
) -> VersionShown:
    row = _line_as_shown(review, line_id, deleted.was)
    items = _items_to_keep(review, [row])
    changes.delete_line(session, row)
    _refuse_to_lose(items, review.draft, deleted.left_out)
    return _saved(session, review.draft)


@router.post("/lines/{line_id}/write-out", response_model=ReviewOut)
def write_out_line(
    line_id: int, written: WrittenOutIn, review: ReviewOnScreen, session: DatabaseSession
) -> VersionShown:
    row = _line_as_shown(review, line_id, written.was)
    _refuse_new_patient_details([written.text], [row.text], written.confirmed_details)
    items = _items_to_keep(review, [row])
    changes.write_out(session, row, lines_written(written.text), written.topic)
    _refuse_to_lose(items, review.draft, written.left_out)
    return _saved(session, review.draft)


@router.post("/problems/keep", response_model=ReviewOut)
def keep_problem(kept: KeyIn, review: ReviewOnScreen, session: DatabaseSession) -> VersionShown:
    problem = _with_key(review.open_problems, kept.key)
    if decisions.kept_as(problem) is None:
        raise HTTPException(status_code=409, detail="Only a change can settle this problem.")
    decisions.keep(review.draft, problem)
    return _saved(session, review.draft)


@router.post("/suggestions/add", response_model=ReviewOut)
def add_suggested_line(
    added: KeyIn, review: ReviewOnScreen, session: DatabaseSession
) -> VersionShown:
    suggestion: Suggestion = _with_key(review.suggestions, added.key)
    if suggestion.added_as is None:
        decisions.withdraw_decision(review.draft, suggestion.key)
        changes.add_suggested_line(session, review.draft, suggestion.line)
    return _saved(session, review.draft)


@router.post("/suggestions/skip", response_model=ReviewOut)
def skip_suggested_line(
    skipped: KeyIn, review: ReviewOnScreen, session: DatabaseSession
) -> VersionShown:
    suggestion: Suggestion = _with_key(review.suggestions, skipped.key)
    if suggestion.added_as:
        raise HTTPException(status_code=409, detail="This line is in the guide. Delete it instead.")
    decisions.skip(review.draft, suggestion.line)
    return _saved(session, review.draft)


@router.post("/left-out/add", response_model=ReviewOut)
def add_left_out(added: KeyIn, review: ReviewOnScreen, session: DatabaseSession) -> VersionShown:
    changes.add_left_out(session, review.draft, _left_out(review, added.key))
    return _saved(session, review.draft)


@router.post("/left-out/confirm", response_model=ReviewOut)
def leave_out(kept_out: KeyIn, review: ReviewOnScreen, session: DatabaseSession) -> VersionShown:
    decisions.leave_out(review.draft, _left_out(review, kept_out.key))
    return _saved(session, review.draft)


@router.post("/topics/confirm", response_model=ReviewOut)
def confirm_topic(
    confirmed: TopicIn, review: ReviewOnScreen, session: DatabaseSession
) -> VersionShown:
    step = _found(next((each for each in review.steps if each.topic is confirmed.topic), None))
    if not step.lines:
        raise HTTPException(status_code=409, detail="No line on this topic needs confirming.")
    confirmations.confirm(review.draft, step)
    return _saved(session, review.draft)


@router.delete("/edits/{edit_id}", response_model=ReviewOut)
def undo_edit(
    edit_id: int, undone: UndoneIn, review: ReviewOnScreen, session: DatabaseSession
) -> VersionShown:
    changes.undo(session, _edit_as_shown(review, edit_id, undone))
    return _saved(session, review.draft)


@router.delete("/decisions/{decision_id}", response_model=ReviewOut)
def undo_decision(
    decision_id: int, review: ReviewOnScreen, session: DatabaseSession
) -> VersionShown:
    review.draft.decisions.remove(_found(_with_id(review.draft.decisions, decision_id)))
    return _saved(session, review.draft)


@router.post("/ai-check", response_model=ReviewOut)
def check_with_ai(
    public_id: str, review: ReviewOnScreen, session: DatabaseSession, live_ai: LiveAiToday
) -> VersionShown:
    """The findings of the last check stay, whether or not the model gives an answer."""
    if not has_api_key():
        raise HTTPException(
            status_code=503, detail="The AI check is off: the app has no OpenAI key."
        )
    guide = shown_guide(review.draft)
    session.rollback()  # the guide can change while the model works
    live_ai.count_one()
    check = answer_from_the_model("check a guide", lambda: check_lines(guide))
    begin_change(session)
    draft = _draft(public_id, session)
    draft.ai_check = with_earlier_findings(check, ai_check_of(draft)).to_store()
    return _saved(session, draft)


@router.post("/approval", response_model=ReviewOut)
def approve(approval: ApprovalIn, review: ReviewOnScreen, session: DatabaseSession) -> VersionShown:
    draft = review.draft
    if not review.is_settled:
        what_is_left = (
            "Settle every problem before you approve."
            if review.open_problems
            else "Confirm the lines on every topic before you approve."
        )
        raise ChangeRefused(409, what_is_left, draft_shown(review, date.today()))
    draft.decisions = list(review.decisions)  # the others settle nothing any more
    if approval.close_older_links and newest_open_version(draft.guide):
        withdraw_guide(session, draft.guide, withdrawn_by=DEMO_REVIEWER)
    publish_demo(session, draft, timedelta(minutes=approval.utc_offset_minutes))
    return _saved(session, draft)


@router.post("/draft", response_model=ReviewOut)
def start_new_draft(public_id: str, session: DatabaseSession) -> VersionShown:
    """Asked twice, it gives the same draft."""
    begin_change(session)
    version = _latest(public_id, session)
    is_draft = version.state is VersionState.draft
    return _saved(session, version if is_draft else copy_to_draft(session, version))


def _saved(session: Session, version: GuideVersion) -> VersionShown:
    session.commit()
    begin_reading(session)
    return version_shown(version, date.today())


def _refuse_new_patient_details(
    typed: Iterable[str], replaced: Iterable[str], confirmed: ConfirmedDetails
) -> None:
    """What the guide already said was looked at when the sheet came in."""
    known = [detail for text in replaced for detail in find_patient_details(text)]
    refuse_patient_details(typed, [*confirmed, *known])


def _items_to_keep(review: Review, rows: list[Statement]) -> list[ListedItem]:
    """What the unclear tables and lists in these lines name."""
    return [
        ListedItem(item, row.option)
        for problem in review.open_problems
        if problem.kind is Kind.mixed_sides
        for row in problem.lines
        if row in rows
        for item in problem.bare_items or items_of(row.text)
    ]


def _refuse_to_lose(
    items: Iterable[ListedItem], draft: GuideVersion, left_out: Iterable[str]
) -> None:
    lost = in_no_line(items, draft.statements)
    unanswered = tuple(item for item in lost if item not in left_out)
    if unanswered:
        raise ItemsInNoLine(unanswered)


def _left_out(review: Review, key: str) -> LeftOut:
    asked = (each for problem in review.open_problems for each in problem.left_out)
    return _found(next((each for each in asked if decisions.left_out_key(each) == key), None))


def _line_as_shown(review: Review, line_id: int, was: LineShown) -> Statement:
    line = _with_id(review.draft.statements, line_id)
    if line is None or line_shown(line) != was:
        detail = "This line has changed or was deleted since you started on it."
        raise ChangeRefused(412, detail, draft_shown(review, date.today()))
    return line


def _edit_as_shown(review: Review, edit_id: int, undone: UndoneIn) -> StatementEdit:
    edit = _with_id(review.draft.edits, edit_id)
    if edit is None or not _is_same_edit(edit_shown(edit), undone):
        detail = "This change isn’t what it was when you opened this page."
        raise ChangeRefused(412, detail, draft_shown(review, date.today()))
    return edit


def _is_same_edit(edit: EditOut, undone: UndoneIn) -> bool:
    return (edit.before, edit.after) == (undone.before, undone.after)


def _with_id(rows: Iterable, id: int):
    return next((row for row in rows if row.id == id), None)


def _with_key(items: Iterable, key: str):
    return _found(next((item for item in items if item.key == key), None))


def _found(item: Optional[object]):
    if item is None:
        raise HTTPException(status_code=404, detail="The guide has nothing with this id")
    return item
