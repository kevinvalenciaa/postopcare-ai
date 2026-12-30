"""A row of the pasted sheet that was taken for a page's header, and that may be advice.

"Racing Heart" can come back beside every page number because it stands in a list on each page.
"""

from __future__ import annotations

from typing import Iterator

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.licences import Licence
from core.wording import content_words
from db.models import ActionLevel, Topic


def check(guide: CheckedGuide) -> Iterator[Problem]:
    from core.sheets.doubtful_heads import doubtful_heads  # reading a sheet needs our lists

    for source in guide.sources:
        if source.licence != Licence.clinic:
            continue
        for row in doubtful_heads(source.text):
            if not _is_in_a_line(row, guide):
                yield _problem(row)


def _is_in_a_line(row: str, guide: CheckedGuide) -> bool:
    return any(content_words(row) <= content_words(line.text) for line in guide.lines)


def _problem(row: str) -> Problem:
    return Problem(
        key=key_for(Kind.missing, "page_header", words_key(row)),
        kind=Kind.missing,
        message=(
            f"“{row}” is in no line. We took it for a page header or footer in your sheet. "
            "Do patients need it?"
        ),
        needs=(Need.line,),
        missing=Topic.other,
        missing_level=ActionLevel.none,
    )
