"""Lines that don't show whether patients may do what they name.

They mix what is OK with what isn't, or a reviewer wrote only the names of a table's items.
"""

from __future__ import annotations

from typing import Iterator

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.checks.mixed_sides import what_is_mixed
from core.review.bare_items import bare_items_in
from db.models import ActionLevel

_ONLY_NAMES_THEM = (
    "This line names things without saying whether they are OK. Say which it is, or write a line "
    "for each of them. If patients should do all of it, just start the line with “Please”."
)


def check(guide: CheckedGuide) -> Iterator[Problem]:
    bare_items = dict(_bare_items(guide))
    for line in guide.lines:
        items = bare_items.get(line, ())
        message = _ONLY_NAMES_THEM if items else what_is_mixed(line.text, line.level)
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


def _bare_items(guide: CheckedGuide) -> Iterator[tuple[Line, tuple[str, ...]]]:
    """What the reviewer's lines name, if they say no more about it than the table before them."""
    unclear = [each.text for each in guide.replaced_lines if what_is_mixed(each.text, each.level)]
    for line in guide.reviewers_lines:
        if line.level is ActionLevel.none:
            yield line, bare_items_in(line.text, unclear)
