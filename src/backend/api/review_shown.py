"""What the review screen shows: a draft with what is left to settle, or a published version."""

from __future__ import annotations

import hashlib
from datetime import date
from enum import StrEnum, auto
from typing import Annotated, Any, Iterable, Literal, Optional, Union

from pydantic import Field

from api.shared import CamelModel
from core.checks import (
    Amount,
    FillIn,
    Kind,
    LineToFill,
    Need,
    Note,
    NoteKind,
    Problem,
    SourcePassage,
)
from core.checks.guide import source_passage
from core.checks.subjects import subjects_of_topic
from core.licences import credit_for_quote, is_overdue_for_review
from core.review.decisions import kept_as, suggestion_key
from core.review.state import Review, Suggestion, review_of
from db.guides import newest_open_version, open_links_have_other_phones
from db.models import (
    ActionLevel,
    Choice,
    GuideVersion,
    Option,
    ReviewDecision,
    Statement,
    StatementEdit,
    Topic,
    VersionState,
)


class LineShown(CamelModel):
    text: str
    topic: Topic
    action_level: ActionLevel
    option: Optional[Option]  # set when the line is for some patients only


class ReviewLineOut(LineShown):
    id: int
    first_day: Optional[int]
    last_day: Optional[int]


class NeedOut(CamelModel):
    id: str
    text: str


class PassageOut(CamelModel):
    text: str  # word for word
    excerpt: list[str]  # the parts of the text about the subject, or all of it
    title: str
    credit: str
    link: Optional[str]
    licence_notice: Optional[str]
    licence_link: Optional[str]
    last_reviewed_on: Optional[str]  # "2023-11" when the page gives only a month
    fetched_on: date
    is_overdue: bool  # past the date its publisher set for checking it again


class BoxOut(CamelModel):
    asks_for: Amount


class LineToFillOut(CamelModel):
    line_id: int
    parts: list[Union[str, BoxOut]]


class FillInOut(CamelModel):
    lines: list[LineToFillOut]
    choices: list[str]


class ProblemOut(CamelModel):
    key: str
    kind: Kind
    message: str
    needs: list[NeedOut]
    line_ids: list[int]
    missing: Optional[str]
    missing_level: ActionLevel  # what a line about it has to tell patients to do
    passages: list[PassageOut]
    suggestion_keys: list[str]
    fill_in: Optional[FillInOut]
    disagreement: Optional[str]
    keep_as: Optional[Choice]  # empty: only a change settles it


class NoteOut(CamelModel):
    kind: NoteKind
    message: str
    line_ids: list[int]


class Answer(StrEnum):
    unanswered = auto()
    added = auto()
    skipped = auto()


class SuggestionOut(LineShown):
    key: str
    passage: PassageOut
    answer: Answer
    line_id: Optional[int]  # once added
    decision_id: Optional[int]  # once skipped


class EditOut(CamelModel):
    id: int
    before: Optional[LineShown]  # empty: the line was added
    after: Optional[LineShown]  # empty: the line was deleted


class DecisionOut(CamelModel):
    id: int
    choice: Choice
    about: str


class _VersionOut(CamelModel):
    operation_name: str
    version_number: int
    edits: list[EditOut]
    decisions: list[DecisionOut]


class DraftOut(_VersionOut):
    status: Literal["draft"] = "draft"
    revision: str = ""  # changes when the guide does. A change has to send it back.
    open_version: Optional[int]  # what patients see until this one is approved
    open_links_have_other_phones: bool
    daytime_phone: str
    after_hours_phone: str
    lines: list[ReviewLineOut]
    left_out: list[str]
    problems: list[ProblemOut]  # the open ones, riskiest first
    suggestions: list[SuggestionOut]
    notes: list[NoteOut]


class PublishedOut(_VersionOut):
    status: Literal["published"] = "published"
    signed_by_name: str
    signed_on: date
    patient_path: str


VersionShown = Union[DraftOut, PublishedOut]
ReviewOut = Annotated[VersionShown, Field(discriminator="status")]


def version_shown(version: GuideVersion, today: date) -> VersionShown:
    if version.state is VersionState.draft:
        return draft_shown(review_of(version, today), today)
    return PublishedOut(
        **_shared_fields(version, version.decisions),
        signed_by_name=version.signed_by_name,
        signed_on=version.signing_date,
        patient_path=f"/h/{version.patient_slug}",
    )


def draft_shown(review: Review, today: date) -> DraftOut:
    draft = review.draft
    open_version = newest_open_version(draft.guide)
    shown = DraftOut(
        **_shared_fields(draft, review.decisions),
        open_version=open_version.number if open_version else None,
        open_links_have_other_phones=open_links_have_other_phones(draft),
        daytime_phone=draft.daytime_phone or "",
        after_hours_phone=draft.after_hours_phone or "",
        lines=[
            ReviewLineOut.model_validate(line, from_attributes=True) for line in draft.statements
        ],
        left_out=[text for source in draft.sources for text in source.left_out or []],
        problems=[_problem(problem, today) for problem in review.open_problems],
        suggestions=[_suggestion(suggestion, today) for suggestion in review.suggestions],
        notes=[_note(note) for note in review.findings.notes],
    )
    return shown.model_copy(update={"revision": _hash(shown)})


def _hash(shown: DraftOut) -> str:
    """Without what the checks add. It follows from the rest, and some of it changes at midnight."""
    guide = shown.model_dump_json(exclude={"problems", "suggestions", "notes"})
    return hashlib.sha256(guide.encode()).hexdigest()


def _shared_fields(version: GuideVersion, decisions: Iterable[ReviewDecision]) -> dict[str, Any]:
    return {
        "operation_name": version.guide.operation_name,
        "version_number": version.number,
        "edits": [_edit(edit) for edit in version.edits],
        "decisions": [
            DecisionOut.model_validate(decision, from_attributes=True) for decision in decisions
        ],
    }


def _edit(edit: StatementEdit) -> EditOut:
    return EditOut(
        id=edit.id,
        before=edit.before and LineShown.model_validate(edit.before),
        after=edit.after and LineShown.model_validate(edit.after),
    )


def _problem(problem: Problem, today: date) -> ProblemOut:
    return ProblemOut(
        key=problem.key,
        kind=problem.kind,
        message=problem.message,
        needs=[_need(need) for need in problem.needs],
        line_ids=_ids(problem.lines),
        missing=problem.missing,
        missing_level=problem.missing_level,
        passages=[_passage(passage, today) for passage in problem.passages],
        suggestion_keys=[suggestion_key(line) for line in problem.suggested_lines],
        fill_in=_fill_in(problem.fill_in) if problem.fill_in else None,
        disagreement=problem.disagreement,
        keep_as=kept_as(problem),
    )


def _need(need: Need) -> NeedOut:
    return NeedOut(id=need.name, text=need.value)


def _passage(passage: SourcePassage, today: date) -> PassageOut:
    source, credit = passage.source, credit_for_quote(passage.source)
    return PassageOut(
        text=passage.text,
        excerpt=list(passage.excerpt),
        title=source.title,
        credit=credit.text,
        link=credit.link,
        licence_notice=credit.licence_notice,
        licence_link=credit.licence_link,
        last_reviewed_on=_day_or_month(source.last_reviewed_on),
        fetched_on=source.fetched_on,
        is_overdue=is_overdue_for_review(source, today),
    )


def _day_or_month(reviewed_on: Optional[date]) -> Optional[str]:
    """A source packet has the first of the month when the page gives only a month."""
    if reviewed_on is None:
        return None
    return f"{reviewed_on:%Y-%m}" if reviewed_on.day == 1 else reviewed_on.isoformat()


def _fill_in(fill_in: FillIn) -> FillInOut:
    return FillInOut(
        lines=[_line_to_fill(line) for line in fill_in.lines], choices=list(fill_in.choices)
    )


def _line_to_fill(line: LineToFill) -> LineToFillOut:
    parts = [
        part if isinstance(part, str) else BoxOut(asks_for=part.asks_for) for part in line.parts
    ]
    return LineToFillOut(line_id=line.line.id, parts=parts)


def _suggestion(suggestion: Suggestion, today: date) -> SuggestionOut:
    line = suggestion.line
    passage = source_passage(line.passage, subjects_of_topic(line.topic), line.text)
    return SuggestionOut(
        key=suggestion.key,
        text=line.text,
        topic=line.topic,
        action_level=line.action_level,
        option=line.option,
        passage=_passage(passage, today),
        answer=_answer(suggestion),
        line_id=suggestion.added_as.id if suggestion.added_as else None,
        decision_id=suggestion.skipped.id if suggestion.skipped else None,
    )


def _answer(suggestion: Suggestion) -> Answer:
    if suggestion.added_as:
        return Answer.added
    return Answer.skipped if suggestion.skipped else Answer.unanswered


def _note(note: Note) -> NoteOut:
    return NoteOut(kind=note.kind, message=note.message, line_ids=_ids(note.lines))


def _ids(lines: Iterable[Statement]) -> list[int]:
    return [line.id for line in lines]
