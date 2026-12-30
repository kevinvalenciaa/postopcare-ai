"""Every number in a line from a source has to be the source's number."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Iterator, Optional

from core.checks import medicines
from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line, quoted_passage_first
from core.checks.subjects import subjects_in
from core.licences import line_quoting, may_reword
from core.quantities import Measure, Quantity, quantities
from core.wording import content_words, sentences


def check(line: Line, guide: CheckedGuide) -> Iterator[Problem]:
    in_source = quantities(_source_text(line))
    for amount in _own_amounts(line):
        message = _difference(amount, line, in_source)
        if message:
            problem = _problem(line, guide, amount.words, message)
            yield replace(problem, words=(amount.words,), source_words=_alike(amount, in_source))
            return  # one gap: the source's numbers settle them all
    limit = lost_limit(line)
    if limit:
        problem = _problem(
            line,
            guide,
            f"no {limit.words}",
            f"The source says “{limit.words}”. The line gives no time.",
        )
        yield replace(problem, source_words=(limit.words,))


def lost_limit(line: Line) -> Optional[Quantity]:
    """The source's time limit on what the line is about, when the line gives no time at all."""
    if not line.has_quote or any(q.measure is Measure.time for q in line.quantities):
        return None
    for sentence in sentences(_source_text(line)):
        limit = next((q for q in quantities(sentence) if q.is_time_limit), None)
        if limit and _shares_a_subject(sentence, line.text):
            return limit
    return None


def _shares_a_subject(one: str, other: str) -> bool:
    """A line may use one bullet of a passage and leave out the time in another."""
    return bool(subjects_in(one) & subjects_in(other) or content_words(one) & content_words(other))


def _source_text(line: Line) -> str:
    return line_quoting(line.statement.source, line.statement.quote)


def _own_amounts(line: Line) -> list[Quantity]:
    """The line's amounts, without a dose or schedule that is already a problem of its own."""
    reported = " ".join(medicines.mentions(line))
    return [amount for amount in line.quantities if amount.words not in reported]


def _difference(amount: Quantity, line: Line, in_source: tuple[Quantity, ...]) -> Optional[str]:
    same = [other for other in in_source if amount.same_amount(other)]
    if not same:
        said = " and ".join(f"“{words}”" for words in _alike(amount, in_source))
        return f"The line says “{amount.words}”. Its source " + (
            f"says {said}." if said else "doesn't give that number."
        )
    if all(amount.contradicts_bound(other) for other in same):
        return (
            f"The line and its source use “{amount.words}” in opposite ways: one as the least, "
            "the other as the most."
        )
    if all(_is_about_something_else(amount, line, other, in_source) for other in same):
        return f"“{amount.words}” is in the source, but about something else."
    return None


def _alike(amount: Quantity, in_source: tuple[Quantity, ...]) -> tuple[str, ...]:
    """The source's amounts that the line's one could stand for."""
    alike = [other.words for other in in_source if other.measure is amount.measure]
    return tuple(dict.fromkeys(alike))


def _is_about_something_else(
    amount: Quantity, line: Line, same: Quantity, in_source: tuple[Quantity, ...]
) -> bool:
    """Whether two of the source's numbers were swapped.

    True only if the words after the number match another number's and none of its own.
    """
    source_text = _source_text(line)
    own_words = _words_after(amount, line.text, line.quantities)
    same_words = _words_after(same, source_text, in_source)
    others = [
        _words_after(other, source_text, in_source)
        for other in in_source
        if other.measure is amount.measure and not other.same_amount(amount)
    ]
    return any(
        own_words & (other_words - same_words) and not own_words & (same_words - other_words)
        for other_words in others
    )


def _words_after(amount: Quantity, text: str, amounts: tuple[Quantity, ...]) -> set[str]:
    """The words from one amount to the next one of its kind, or to the end of the sentence."""
    next_start = min(
        (q.start for q in amounts if q.start > amount.start and q.measure is amount.measure),
        default=len(text),
    )
    return content_words(re.split(r"[.!?](?:\s|$)|\n", text[amount.end : next_start])[0])


def _problem(line: Line, guide: CheckedGuide, amount: str, message: str) -> Problem:
    can_reword = may_reword(line.statement.source.licence)
    return Problem(
        key=key_for(Kind.changed_number, words_key(line.statement.quote), words_key(amount)),
        kind=Kind.changed_number,
        message=message,
        needs=(Need.source_wording if can_reword else Need.exact_words,),
        lines=(line.statement,),
        passages=quoted_passage_first(line, guide),
    )
