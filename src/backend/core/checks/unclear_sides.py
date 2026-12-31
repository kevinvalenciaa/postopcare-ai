"""Lines that don't show whether patients may do what they name.

They mix what is OK with what isn't, or a reviewer wrote only the names of a table's items.
"""

from __future__ import annotations

from typing import Iterator

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.checks.mixed_sides import what_is_mixed
from core.review.bare_items import bare_items_in, leaves_a_row_open
from db.models import ActionLevel

_ONLY_NAMES_THEM = (
    "This line names things without saying whether they are OK. Say which it is, or write a line "
    "for each of them. If patients should do all of it, start each part with “Please”."
)
_LEAVES_A_ROW_OPEN = (
    "This line says that something is OK, but not that all of it is. Write a line for each part, and "
    "say in each whether it is OK."
)


def check(guide: CheckedGuide) -> Iterator[Problem]:
    left_open = dict(_left_open(guide))
    for line in guide.lines:
        message, items = left_open.get(line) or (what_is_mixed(line.text, line.level), ())
        if message:
            yield Problem(
                key=key_for(Kind.mixed_sides, words_key(line.text)),
                kind=Kind.mixed_sides,
                message=message,
                needs=(Need.one_side,),
                lines=(line.statement,),
                passages=guide.passages_about(line.text),
                bare_items=items,
            )


def _left_open(guide: CheckedGuide) -> Iterator[tuple[Line, tuple[str, tuple[str, ...]]]]:
    """The reviewer's lines that don't say of all they name whether it is OK, and why.

    With the items, if a line says no more about them than the table before it.
    """
    unclear = [each.text for each in guide.replaced_lines if what_is_mixed(each.text, each.level)]
    for line in guide.reviewers_lines:
        if line.level is not ActionLevel.none:
            continue
        if items := bare_items_in(line.text, unclear):
            yield line, (_ONLY_NAMES_THEM, items)
        elif leaves_a_row_open(line.text, unclear):
            yield line, (_LEAVES_A_ROW_OPEN, ())
