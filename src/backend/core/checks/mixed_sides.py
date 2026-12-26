"""A line that mixes what is OK with what isn't, such as a table.

The patient page would file the whole line under one of the two.
"""

from __future__ import annotations

from typing import Iterator, Optional

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.columns import has_columns
from core.sides import has_both_marks, is_below_both_headings

_NEEDS_ITS_COLUMNS = (
    "Patients can’t read this table as it is. Write a line for each row that says what is OK "
    "or what isn’t."
)
_LOST_ITS_COLUMNS = (
    "This table lost its columns when it was pasted. Write out what is OK and what isn’t, "
    "or paste it again one column at a time."
)
_BOTH_MARKS = (
    "This line has both a ✓ and a ✗. Write out what is OK and what isn’t in lines of their own."
)


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for line in guide.lines:
        message = _what_is_mixed(line.text)
        if message:
            yield Problem(
                key=key_for(Kind.mixed_sides, words_key(line.text)),
                kind=Kind.mixed_sides,
                message=message,
                needs=(Need.one_side,),
                lines=(line.statement,),
                passages=guide.passages_about(line.text),
            )


def _what_is_mixed(text: str) -> Optional[str]:
    if has_columns(text):
        return _NEEDS_ITS_COLUMNS
    if is_below_both_headings(text):
        return _LOST_ITS_COLUMNS
    return _BOTH_MARKS if has_both_marks(text) else None
