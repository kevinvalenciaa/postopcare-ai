"""What the review screen shows: a draft with what is left to settle, or a published version."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from enum import StrEnum, auto
from typing import Annotated, Any, Iterable, Literal, Optional, Union

from pydantic import Field

from api.shared import CamelModel, DatedLine, day_or_month
from core.ai_check.record import Outcome, ai_check_of
from core.ai_check.shown import Heading, heading_of, seen_key
from core.avoid_rule import read_line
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
from core.checks.findings import LeftOut
from core.checks.guide import source_passage
from core.checks.mixed_sides import is_a_table, message_with_a_choice
from core.checks.subjects import subjects_of_topic
from core.drafting.faults import Fault
from core.drafting.pieces import cut
from core.drafting.record import drafting_of
from core.licences import Licence, credit_for_line, credit_for_quote, is_overdue_for_review
from core.llm_client import has_api_key
from core.public_demo import demo_rules
from core.review.confirmations import TopicStep
from core.review.decisions import kept_as, left_out_key, suggestion_key
from core.review.list_readings import readings_of, readings_of_bare_items
from core.review.state import Review, Suggestion, review_of
from core.sides import Side
from core.wording import quoted_parts
from db.example_addresses import is_example
from db.guides import (
    newest_open_version,
    open_links_have_other_phones,
    patient_address,
    wording_is_allowed,
)
from db.models import (
    ActionLevel,
    Choice,
    GuideVersion,
    Option,
    Origin,
    ReviewDecision,
    Source,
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


class ReviewLineOut(LineShown, DatedLine):
    id: int
    passage: Optional[PassageOut]  # what the line quotes, with the credit for the page's own words
    credit: Optional[str]  # the one patients see for the line, which may have other words


class NeedOut(CamelModel):
    id: str
    text: str


class BoxOut(CamelModel):
    asks_for: Amount


class LineToFillOut(CamelModel):
    line_id: int
    parts: list[Union[str, BoxOut]]


class FillInOut(CamelModel):
    lines: list[LineToFillOut]
    choices: list[str]


class MarkedLineOut(CamelModel):
    line_id: int
    heading: Heading  # the one that patients see it under
    words: str


class AiFindingOut(CamelModel):
    """The words that the AI check means, in each line and in what the line is based on."""

    lines: list[MarkedLineOut]
    basis_words: Optional[str]  # in the problem's only passage
    is_from_the_sheet: bool  # and not from a published page


class ReadingOut(CamelModel):
    """One of the two things that an unclear list can mean. A click makes it so."""

    side: Side
    text: str  # what patients will read


class LeftOutOut(CamelModel):
    """A passage that no line covers, to add as a line or to leave out."""

    key: str
    text: str  # what patients would read
    passages: list[PassageOut]  # the line quotes the first. The others say the same.


class ProblemOut(CamelModel):
    key: str
    kind: Kind
    message: str
    needs: list[NeedOut]
    line_ids: list[int]
    missing: Optional[str]
    missing_level: ActionLevel  # what a line about it has to tell patients to do
    passages: list[PassageOut]
    sheet_rows: Optional[str]  # of the clinic's own sheet, if a rule compared them
    suggestion_keys: list[str]
    left_out: list[LeftOutOut]  # each needs an answer
    fill_in: Optional[FillInOut]
    readings: list[ReadingOut]
    is_table: bool  # or the items of one, in plain advice, to be written out as several lines
    disagreement: Optional[str]
    ai_finding: Optional[AiFindingOut]  # empty: a rule found it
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


class DroppedOut(CamelModel):
    fault: Fault
    count: int


class UnusedPiecesOut(CamelModel):
    """What no drafted line uses, from one page."""

    title: str
    credit: str
    link: Optional[str]
    licence_notice: Optional[str]
    licence_link: Optional[str]
    pieces: list[str]


class DraftingOut(CamelModel):
    """How the lines were drafted from published pages."""

    page_count: int
    dropped: list[DroppedOut]
    unused: list[UnusedPiecesOut]


class AiCheckOut(CamelModel):
    outcome: Optional[Outcome]  # empty: nobody has asked for a check
    changed_lines: int  # new or changed since, so the check says nothing about them
    can_run: bool  # False when the API has no OpenAI key


class TopicStepOut(CamelModel):
    """All that is left to do on one topic of a drafted guide."""

    topic: Topic
    problem_keys: list[str]
    line_ids: list[int]  # the lines to confirm
    statement: str  # what the reviewer confirms about them
    decision_id: Optional[int]  # once confirmed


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
    left_out: list[str]  # from the clinic's sheet
    drafting: Optional[DraftingOut]  # empty: the lines come from a sheet
    ai_check: AiCheckOut
    is_live_ai_limited: bool  # in the public demo, where a check uses up a live guide
    steps: list[TopicStepOut]  # a drafted guide only
    problems: list[ProblemOut]  # the open ones, riskiest first
    suggestions: list[SuggestionOut]
    notes: list[NoteOut]


class PublishedOut(_VersionOut):
    status: Literal["published"] = "published"
    signed_by_name: str
    signed_on: date
    patient_path: str
    is_example: bool  # one that ships with the app, which only a copy can change


VersionShown = Union[DraftOut, PublishedOut]
ReviewOut = Annotated[VersionShown, Field(discriminator="status")]


def version_shown(version: GuideVersion, today: date) -> VersionShown:
    if version.state is VersionState.draft:
        return draft_shown(review_of(version, today), today)
    return PublishedOut(
        **_shared_fields(version, version.decisions),
        signed_by_name=version.signed_by_name,
        signed_on=version.signing_date,
        patient_path=f"/h/{patient_address(version)}",
        is_example=is_example(version.guide),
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
        lines=[_line(line, today) for line in draft.statements],
        left_out=[
            text
            for source in draft.sources
            if source.licence == Licence.clinic
            for text in source.left_out or []
        ],
        drafting=_drafting(draft),
        ai_check=_ai_check(draft),
        is_live_ai_limited=demo_rules() is not None,
        steps=[_step(step) for step in review.steps],
        problems=[_problem(problem, today) for problem in review.open_problems],
        suggestions=[_suggestion(suggestion, today) for suggestion in review.suggestions],
        notes=[_note(note) for note in review.findings.notes],
    )
    return shown.model_copy(update={"revision": _hash(shown, draft.ai_check)})


def _hash(shown: DraftOut, ai_check: Optional[dict]) -> str:
    """Without what the rules add. It follows from the rest, and some of it changes at midnight.

    What the AI check found is stored, so it counts.
    """
    from_the_checks = {"problems", "steps", "suggestions", "notes", "ai_check"}
    each_passage = {"__all__": {"passage"}}
    guide = shown.model_dump_json(
        exclude={**dict.fromkeys(from_the_checks, True), "lines": each_passage}
    )
    return hashlib.sha256((guide + json.dumps(ai_check)).encode()).hexdigest()


def _shared_fields(version: GuideVersion, decisions: Iterable[ReviewDecision]) -> dict[str, Any]:
    return {
        "operation_name": version.guide.operation_name,
        "version_number": version.number,
        "edits": [edit_shown(edit) for edit in version.edits],
        "decisions": [
            DecisionOut.model_validate(decision, from_attributes=True) for decision in decisions
        ],
    }


def line_shown(line: Statement) -> LineShown:
    return LineShown.model_validate(line, from_attributes=True)


def edit_shown(edit: StatementEdit) -> EditOut:
    return EditOut(
        id=edit.id,
        before=edit.before and LineShown.model_validate(edit.before),
        after=edit.after and LineShown.model_validate(edit.after),
    )


def _line(line: Statement, today: date) -> ReviewLineOut:
    return ReviewLineOut(
        id=line.id,
        text=line.text,
        topic=line.topic,
        action_level=line.action_level,
        option=line.option,
        first_day=line.first_day,
        last_day=line.last_day,
        passage=_quoted(line, today),
        credit=_credit_for(line),
    )


def _quoted(line: Statement, today: date) -> Optional[PassageOut]:
    """The parts that a line quotes, in the whole rows of the page around them."""
    if line.origin is not Origin.source or not line.quote:
        return None
    around = cut(line.source).around(line.quote)
    return _passage(SourcePassage(around, line.source, quoted_parts(line.quote)), today)


def _credit_for(line: Statement) -> Optional[str]:
    if line.origin is not Origin.source or not wording_is_allowed(line):
        return None
    return str(credit_for_line(line.source, line.text, line.quote))


def _drafting(draft: GuideVersion) -> Optional[DraftingOut]:
    drafting = drafting_of(draft)
    if drafting is None:
        return None
    return DraftingOut(
        page_count=drafting.page_count,
        dropped=[
            DroppedOut(fault=Fault(fault), count=count) for fault, count in drafting.dropped.items()
        ],
        unused=[_unused(source) for source in draft.sources if source.left_out],
    )


def _ai_check(draft: GuideVersion) -> AiCheckOut:
    check = ai_check_of(draft)
    checked = check.line_keys if check else ()
    return AiCheckOut(
        outcome=check.outcome if check else None,
        changed_lines=sum(seen_key(line) not in checked for line in draft.statements),
        can_run=has_api_key(),
    )


def _unused(source: Source) -> UnusedPiecesOut:
    credit = credit_for_quote(source)
    return UnusedPiecesOut(
        title=source.title,
        credit=credit.text,
        link=credit.link,
        licence_notice=credit.licence_notice,
        licence_link=credit.licence_link,
        pieces=source.left_out,
    )


def _step(step: TopicStep) -> TopicStepOut:
    return TopicStepOut(
        topic=step.topic,
        problem_keys=[problem.key for problem in step.problems],
        line_ids=_ids(step.lines),
        statement=step.statement,
        decision_id=step.confirmed.id if step.confirmed else None,
    )


def _problem(problem: Problem, today: date) -> ProblemOut:
    readings = _readings(problem)
    has_a_choice = readings and not problem.bare_items  # those have a message of their own
    message = message_with_a_choice(problem.lines[0].text) if has_a_choice else problem.message
    return ProblemOut(
        key=problem.key,
        kind=problem.kind,
        message=message,
        needs=[_need(need) for need in problem.needs],
        line_ids=_ids(problem.lines),
        missing=problem.missing,
        missing_level=problem.missing_level,
        passages=[_passage(passage, today) for passage in problem.passages],
        sheet_rows=problem.sheet_rows,
        suggestion_keys=[suggestion_key(line) for line in problem.suggested_lines],
        left_out=[_left_out(each, today) for each in problem.left_out],
        fill_in=_fill_in(problem.fill_in) if problem.fill_in else None,
        readings=readings,
        is_table=_is_table(problem),
        disagreement=problem.disagreement,
        ai_finding=_ai_finding(problem),
        keep_as=kept_as(problem),
    )


def _readings(problem: Problem) -> list[ReadingOut]:
    if problem.kind is not Kind.mixed_sides:
        return []
    line, *_same_words = problem.lines
    readings = (
        readings_of_bare_items(line.text, problem.bare_items)
        if problem.bare_items
        else readings_of(line)
    )
    return [ReadingOut(side=side, text=text) for side, text in readings]


def _is_table(problem: Problem) -> bool:
    if problem.kind is not Kind.mixed_sides:
        return False
    line, *_same_words = problem.lines
    has_several_items = len(problem.bare_items) > 1 or problem.has_open_rows
    may_say_several_things = has_several_items or not read_line(line.text).is_sure
    has_to_be_written_out = may_say_several_things or is_a_table(line.text)
    return line.action_level is ActionLevel.none and has_to_be_written_out


def _left_out(left_out: LeftOut, today: date) -> LeftOutOut:
    return LeftOutOut(
        key=left_out_key(left_out),
        text=left_out.text,
        passages=[_passage(passage, today) for passage in left_out.passages],
    )


def _ai_finding(problem: Problem) -> Optional[AiFindingOut]:
    finding = problem.ai_finding
    if finding is None:
        return None
    return AiFindingOut(
        lines=[
            MarkedLineOut(line_id=line.id, heading=heading_of(line), words=words)
            for line, words in zip(problem.lines, finding.words)
        ],
        basis_words=finding.basis_words,
        is_from_the_sheet=finding.is_from_the_sheet,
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
        last_reviewed_on=day_or_month(source.last_reviewed_on),
        fetched_on=source.fetched_on,
        is_overdue=is_overdue_for_review(source, today),
    )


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
