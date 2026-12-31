"""Change a draft's lines, and keep one record for each: its fields before the review and now."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Sequence

from sqlalchemy.orm import Session

from core.checks.findings import LeftOut
from core.guide_days import days_in
from core.licences import is_unchanged, may_reword
from core.review.audiences import Audience, option_after_edit, option_for
from core.review.line_groups import (
    GroupNotChosen,
    group_after_edit,
    group_for,
    groups_to_choose_from,
    must_choose_group,
)
from core.wording import same_words
from db.guides import require_allowed_wording
from db.models import (
    ActionLevel,
    GuideVersion,
    Option,
    Origin,
    Source,
    Statement,
    StatementEdit,
    Topic,
    utc_now,
)
from ingestion.source_importer import PacketSource, SuggestedLine, to_row

Fields = dict[str, Any]


@dataclass(frozen=True)
class WrittenLine:
    """What the reviewer fills in. The days come from the text."""

    text: str
    topic: Topic
    action_level: Optional[ActionLevel]  # empty: nobody chose a group
    audience: Optional[Audience] = None  # empty: nobody chose whom it is for


def add_line(session: Session, draft: GuideVersion, written: WrittenLine) -> Statement:
    group = group_for(written.text, written.action_level)
    option = option_for(written.text, written.audience)
    line = Statement(origin=Origin.clinician, action_level=group, option=option)
    _write(line, written)
    return _add_last(session, draft, line)


def add_suggested_line(
    session: Session, draft: GuideVersion, suggested: SuggestedLine
) -> Statement:
    line = Statement(
        topic=suggested.topic,
        text=suggested.text,
        action_level=suggested.action_level,
        first_day=suggested.first_day,
        last_day=suggested.last_day,
        origin=Origin.source,
        source=_source_in(draft, suggested.passage.source),
        quote=suggested.passage.text,
        option=suggested.option,
    )
    return _add_last(session, draft, line)


def add_left_out(session: Session, draft: GuideVersion, left_out: LeftOut) -> Statement:
    quoted = left_out.passages[0]
    days = days_in(left_out.text, left_out.topic)
    line = Statement(
        topic=left_out.topic,
        text=left_out.text,
        action_level=group_for(left_out.text, chosen=None),
        first_day=days.first,
        last_day=days.last,
        origin=Origin.source,
        source=quoted.source,  # the draft's own copy of the page
        quote=quoted.text,
        option=option_for(left_out.text, chosen=None),
    )
    return _add_last(session, draft, line)


def change_line(session: Session, line: Statement, written: WrittenLine) -> None:
    """New words are the reviewer's own. The first words bring back the source."""
    before, record = _fields(line), _record_of(line)
    first = (record.before or record.added_as) if record else before
    same = next((each for each in (first, before) if same_words(each["text"], written.text)), None)
    _credit(line, same or _in_new_words(line))
    line.action_level = _group_after(line, written)
    line.option = _option_after(line, written)
    if (line.text, line.topic) != (written.text, written.topic):
        _write(line, written)
    require_allowed_wording(line)
    _keep_record(line, before)
    session.flush()


def _in_new_words(line: Statement) -> Fields:
    """The line loses its source, unless it was a quote: reworded, that still needs a credit."""
    was_reworded_before = line.origin is Origin.clinician
    source = line.source if was_reworded_before or _is_quote_to_reword(line) else None
    return {
        "origin": Origin.clinician,
        "source_id": source.id if source else None,
        "quote": None,
    }


def _is_quote_to_reword(line: Statement) -> bool:
    return (
        line.source is not None
        and may_reword(line.source.licence)
        and is_unchanged(line.source, line.text, line.quote)
    )


def write_out(session: Session, line: Statement, texts: Sequence[str], topic: Topic) -> None:
    """Put several lines in the place of one, for the same patients."""
    first, *others = (WrittenLine(text, topic, action_level=None) for text in texts)
    for written in others:
        added = Statement(origin=Origin.clinician, position=line.position)
        added.action_level = _group_after(line, written)
        added.option = _option_after(line, written)
        _write(added, written)
        _add(session, line.version, added)
    change_line(session, line, first)


def delete_line(session: Session, line: Statement) -> None:
    draft, record = line.version, _record_of(line)
    if record is None:
        draft.edits.append(StatementEdit(before=_fields(line)))
    elif record.before is None:  # added in this review, so nothing is left of it
        draft.edits.remove(record)
    else:
        record.statement, record.after, record.edited_at = None, None, utc_now()
    draft.statements.remove(line)
    session.flush()


def undo(session: Session, edit: StatementEdit) -> None:
    """Put a line back as it was before the review."""
    draft, line = edit.version, edit.statement
    if edit.before is None:
        draft.statements.remove(line)
    else:
        if line is None:
            line = Statement()
            draft.statements.append(line)
        _restore(line, edit.before)
    draft.edits.remove(edit)
    session.flush()


def _add_last(session: Session, draft: GuideVersion, line: Statement) -> Statement:
    line.position = max((other.position for other in draft.statements), default=-1) + 1
    return _add(session, draft, line)


def _add(session: Session, draft: GuideVersion, line: Statement) -> Statement:
    require_allowed_wording(line)
    draft.statements.append(line)
    session.flush()  # gives a new source its id
    fields = _fields(line)
    draft.edits.append(StatementEdit(statement=line, added_as=fields, after=fields))
    session.flush()
    return line


def _group_after(line: Statement, written: WrittenLine) -> ActionLevel:
    """A group that the words rule out was chosen for other words, so it is no choice."""
    if written.action_level in groups_to_choose_from(written.text):
        return written.action_level
    if must_choose_group(line.text, line.action_level, written.text):
        raise GroupNotChosen
    return group_after_edit(line.text, line.action_level, written.text)


def _option_after(line: Statement, written: WrittenLine) -> Optional[Option]:
    if written.audience is None:
        return option_after_edit(line.text, line.option, written.text)
    return option_for(written.text, written.audience)


def _write(line: Statement, written: WrittenLine) -> None:
    line.text = written.text
    line.topic = written.topic
    line.first_day, line.last_day = days_in(written.text, written.topic)


def _credit(line: Statement, fields: Fields) -> None:
    line.origin = Origin(fields["origin"])
    line.source = next(
        (source for source in line.version.sources if source.id == fields["source_id"]), None
    )
    line.quote = fields["quote"]


def _restore(line: Statement, fields: Fields) -> None:
    _credit(line, fields)
    line.position = fields["position"]
    line.topic = Topic(fields["topic"])
    line.text = fields["text"]
    line.action_level = group_for(fields["text"], ActionLevel(fields["action_level"]))
    line.first_day = fields["first_day"]
    line.last_day = fields["last_day"]
    line.option = Option(fields["option"]) if fields["option"] else None


def _fields(line: Statement) -> Fields:
    return {
        "position": line.position,
        "topic": line.topic,
        "text": line.text,
        "action_level": line.action_level,
        "first_day": line.first_day,
        "last_day": line.last_day,
        "origin": line.origin,
        "source_id": line.source.id if line.source else None,
        "quote": line.quote,
        "option": line.option,
    }


def _record_of(line: Statement) -> Optional[StatementEdit]:
    return next((edit for edit in line.version.edits if edit.statement is line), None)


def _keep_record(line: Statement, before: Fields) -> None:
    """A line that is back to what it was needs no record."""
    record, now = _record_of(line), _fields(line)
    if record is None and now != before:
        line.version.edits.append(StatementEdit(statement=line, before=before, after=now))
    elif record and now == record.before:
        line.version.edits.remove(record)
    elif record:
        record.after, record.edited_at = now, utc_now()


def _source_in(draft: GuideVersion, source: PacketSource) -> Source:
    """The draft's own copy of a page. A draft made before the page was loaded gets one now."""
    copy = next((own for own in draft.sources if own.url == source.url), None)
    if copy is None:
        copy = to_row(source)
        draft.sources.append(copy)
    return copy
