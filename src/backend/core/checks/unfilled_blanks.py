"""A blank that nobody filled in, from the clinic's form or the app's own list of limits."""

from __future__ import annotations

from typing import Iterator

from core.blanks import blanks
from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.checks.number_boxes import boxes_for_a_limit
from db.models import Origin


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for line in guide.lines:
        if line.has_blank:
            is_our_limit = line.statement.origin is Origin.fixed_list
            yield Problem(
                key=key_for(Kind.blank, words_key(line.text)),
                kind=Kind.blank,
                message=_limit_to_set(line) if is_our_limit else _not_filled_in(line),
                needs=(Need.blank,),
                lines=(line.statement,),
                passages=guide.passages_about(line.text),
                fill_in=boxes_for_a_limit(line.statement) if is_our_limit else None,
                words=tuple(blanks(line.text)),
            )


def _limit_to_set(line: Line) -> str:
    return f"“{line.text}” is for the surgeon to fill in."


def _not_filled_in(line: Line) -> str:
    unfinished = " ".join(s for s in line.sentences if blanks(s))
    return f"“{unfinished}” has a blank that nobody filled in."
