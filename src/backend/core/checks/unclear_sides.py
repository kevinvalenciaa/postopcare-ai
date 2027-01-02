"""Lines that don't show whether patients may do what they name.

They mix what is OK with what isn't, or a reviewer wrote only the names of a table's items.
"""

from __future__ import annotations

from typing import Iterator, NamedTuple, Optional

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
    "say in each whether it is OK. Start what patients should do with “Please”."
)


class _Unclear(NamedTuple):
    message: Optional[str]  # empty: the line is clear
    bare_items: tuple[str, ...] = ()
    has_open_rows: bool = False


def check(guide: CheckedGuide) -> Iterator[Problem]:
    left_open = dict(_left_open(guide))
    for line in guide.lines:
        unclear = left_open.get(line) or _Unclear(what_is_mixed(line.text, line.level))
        if unclear.message:
            yield Problem(
                key=key_for(Kind.mixed_sides, words_key(line.text)),
                kind=Kind.mixed_sides,
                message=unclear.message,
                needs=(Need.one_side,),
                lines=(line.statement,),
                passages=guide.passages_about(line.text),
                bare_items=unclear.bare_items,
                has_open_rows=unclear.has_open_rows,
            )


def _left_open(guide: CheckedGuide) -> Iterator[tuple[Line, _Unclear]]:
    """The reviewer's lines that don't say of all they name whether it is OK."""
    unclear = [each.text for each in guide.replaced_lines if what_is_mixed(each.text, each.level)]
    for line in guide.reviewers_lines:
        if line.level is not ActionLevel.none:
            continue
        if items := bare_items_in(line.text, unclear):
            yield line, _Unclear(_ONLY_NAMES_THEM, bare_items=items)
        elif leaves_a_row_open(line.text, unclear):
            yield line, _Unclear(_LEAVES_A_ROW_OPEN, has_open_rows=True)
