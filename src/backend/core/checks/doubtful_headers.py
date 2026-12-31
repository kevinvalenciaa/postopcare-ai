"""A row of the pasted sheet that was taken for a page's header, and that may be advice.

"Racing Heart" can come back beside every page number because it stands in a list on each page.
"""

from __future__ import annotations

from typing import Iterator

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.licences import Licence
from core.quantities import quantities
from core.wording import content_words
from db.models import ActionLevel, Topic


def check(guide: CheckedGuide) -> Iterator[Problem]:
    # Reading a sheet needs our lists.
    from core.sheets.doubtful_heads import doubtful_heads, symptoms_taken_for_headings

    for source in guide.sources:
        if source.licence != Licence.clinic:
            continue
        taken_for = {row: "a heading" for row in symptoms_taken_for_headings(source.text)}
        taken_for |= {row: "a page header or footer" for row in doubtful_heads(source.text)}
        for row, what in taken_for.items():
            if not _is_in_a_line(row, guide):
                yield _problem(row, what)


def _is_in_a_line(row: str, guide: CheckedGuide) -> bool:
    return any(line.is_for_everyone and _says_the_same(line.text, row) for line in guide.lines)


def _says_the_same(line: str, row: str) -> bool:
    """ "Use up to 2 pillows" for "Up to 2 pillows", unlike "Use 4" or "at least 2 pillows"."""
    return content_words(row) <= content_words(line) and _amounts_in(row) <= _amounts_in(line)


def _amounts_in(text: str) -> set[tuple]:
    return {(each.measure, each.low, each.high, each.bound) for each in quantities(text)}


def _problem(row: str, taken_for: str) -> Problem:
    return Problem(
        key=key_for(Kind.missing, "page_header", words_key(row)),
        kind=Kind.missing,
        message=(
            f"“{row}” is in no line. We took it for {taken_for} in your sheet. Do patients need it?"
        ),
        needs=(Need.line,),
        missing=Topic.other,
        missing_level=ActionLevel.none,
    )
