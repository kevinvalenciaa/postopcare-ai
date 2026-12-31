"""Lines that don't show whether patients may do what they name.

They mix what is OK with what isn't, or a reviewer wrote only the names of a table's items.
"""

from __future__ import annotations

from typing import Iterator, Optional, Sequence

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
    unclear = [each.text for each in guide.replaced_lines if what_is_mixed(each.text, each.level)]
    reviewers_lines = [line for line in guide.reviewers_lines if line.level is ActionLevel.none]
    for line in guide.lines:
        replaced = unclear if line in reviewers_lines else []
        items = bare_items_in(line.text, replaced)
        message = _ONLY_NAMES_THEM if items else _what_is_unclear(line, replaced)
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


def _what_is_unclear(line: Line, replaced: Sequence[str]) -> Optional[str]:
    leaves_one_open = bool(replaced) and leaves_a_row_open(line.text, replaced)
    return what_is_mixed(line.text, line.level) or (_LEAVES_A_ROW_OPEN if leaves_one_open else None)
