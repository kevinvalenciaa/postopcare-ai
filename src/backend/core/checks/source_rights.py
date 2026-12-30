"""What a source's terms allow: a licence we accept, a credit, and exact words if required."""

from __future__ import annotations

from typing import Iterator

from core.checks.findings import Kind, Need, Note, NoteKind, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line, quoted_passage_first
from core.licences import (
    Licence,
    covers_page,
    is_overdue_for_review,
    is_unchanged,
    line_quoting,
    may_reword,
)


def check_licence(line: Line, guide: CheckedGuide) -> Iterator[Problem]:
    """A line without a usable licence can't be shown at all."""
    source = line.statement.source
    if source is None:
        return  # reported as a line without a quote
    if source.licence not in set(Licence) or not covers_page(
        source.licence, source.url or ""
    ):
        yield _problem(line, guide, f"We have no licence to use “{source.title}”.")
    elif not source.credit:
        yield _problem(
            line, guide, f"“{source.title}” has no credit to show with this line."
        )


def check_exact_words(line: Line, guide: CheckedGuide) -> Iterator[Problem]:
    source, quote = line.statement.source, line.statement.quote
    if may_reword(source.licence) or is_unchanged(source, line.text, quote):
        return
    yield _problem(
        line,
        guide,
        f"“{source.title}” may only be used word for word. This line has to read: "
        f"{line_quoting(source, quote)}",
    )


def overdue_notes(guide: CheckedGuide) -> Iterator[Note]:
    """One note for each source that has passed its own review date, with the lines that use it."""
    lines_by_url: dict[str, list[Line]] = {}
    for line in guide.source_lines:
        source = line.statement.source
        if source is not None and is_overdue_for_review(source, guide.today):
            lines_by_url.setdefault(source.url, []).append(line)
    for lines in lines_by_url.values():
        source = lines[0].statement.source
        due = f"{source.review_due_on:%B} {source.review_due_on.day}, {source.review_due_on.year}"
        yield Note(
            kind=NoteKind.source_overdue,
            message=f"“{source.title}” was due for review by its publisher on {due}.",
            lines=tuple(line.statement for line in lines),
        )


def _problem(line: Line, guide: CheckedGuide, message: str) -> Problem:
    return Problem(
        key=key_for(Kind.source_rights, words_key(line.text)),
        kind=Kind.source_rights,
        message=message,
        needs=(Need.exact_words,),
        lines=(line.statement,),
        passages=quoted_passage_first(line, guide),
    )
