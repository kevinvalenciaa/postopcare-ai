"""A line from a source must quote one of the source's passages, whole and word for word."""

from __future__ import annotations

from typing import Iterator

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.wording import is_word_for_word


def check(line: Line, guide: CheckedGuide) -> Iterator[Problem]:
    message = _what_is_wrong(line, guide)
    if message:
        yield Problem(
            key=key_for(Kind.quote, words_key(line.statement.quote or line.text)),
            kind=Kind.quote,
            message=message,
            needs=(Need.source_wording,),
            lines=(line.statement,),
            passages=guide.passages_about(line.text),
        )


def _what_is_wrong(line: Line, guide: CheckedGuide) -> str | None:
    quote, source = line.statement.quote, line.statement.source
    if source is None or not (quote or "").strip():
        return "This line is marked as coming from a source, but it quotes none."
    if not is_word_for_word(quote, source.text):
        return f"The quote for this line isn't in its source, “{source.title}”."
    # Shortening a quote can turn "do not drive" into "drive", so part of a passage won't do.
    if guide.packet and not guide.is_a_passage(quote, source.url):
        return f"The quote for this line isn't a whole passage of its source, “{source.title}”."
    return None
