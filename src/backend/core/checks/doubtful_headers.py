"""A row of the pasted sheet that was taken for a header or a heading, and that may be advice.

"Metallic Taste" can come back beside every page number because it stands in a list on each page. And
"Blurry Vision" above "Call us right away." is the reason to call.
"""

from __future__ import annotations

import re
from typing import Iterator

from core.action_words import says_it_is_normal
from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.licences import Licence
from core.list_headings import hints_at_a_limit
from core.page_details import is_a_name
from core.quantities import quantities
from core.surgeries.search import surely_named
from core.wording import content_words
from db.models import ActionLevel, Topic

_BOOKLET = re.compile(  # "booklet HB-12"
    r"\b(?:booklet|leaflet|handout|brochure|form)\b(?: (?:no\. ?|# ?)?(?:[a-z]{1,4}-)?\d[\d-]*(?!\S*\w))?",
    re.IGNORECASE,
)
_BETWEEN_NAMES = re.compile(r"[,;:|•·]|\s[-–—]\s")
_IS_A_CLINIC = re.compile(  # unlike "Sore Joint" and "Weight Bearing Group"
    r"\w.*\b(?:institute|center|centre|clinic|hospital|ortho|orthopa?edics|surgeons|physicians"
    r"|(?:medical|surgical|orthopa?edic) (?:group|associates|partners|specialists))",
    re.IGNORECASE,
)


def check(guide: CheckedGuide) -> Iterator[Problem]:
    # Reading a sheet needs our lists.
    from core.sheets.doubtful_heads import doubtful_heads, symptoms_taken_for_headings

    for source in guide.sources:
        if source.licence != Licence.clinic:
            continue
        taken_for = dict.fromkeys(symptoms_taken_for_headings(source.text), "a heading")
        taken_for |= dict.fromkeys(doubtful_heads(source.text), "a page header or footer")
        for row, what in taken_for.items():
            if not (_only_names_the_page(row) or _is_in_a_line(row, guide)):
                yield _problem(row, what)


def _only_names_the_page(row: str) -> bool:
    """ "Lakeshore Orthopedics, knee replacement", unlike "Lakeshore Orthopedics, fall risk"."""
    names = filter(None, map(str.strip, _BETWEEN_NAMES.split(_BOOKLET.sub(",", row))))
    return not hints_at_a_limit(row) and all(
        _names_a_clinic(name) or surely_named(name) is not None for name in names
    )


def _names_a_clinic(name: str) -> bool:
    return is_a_name(name) and _IS_A_CLINIC.fullmatch(name) is not None


def _is_in_a_line(row: str, guide: CheckedGuide) -> bool:
    # "Some swelling is normal." doesn't say to call about it.
    lines = (each for each in guide.lines if not says_it_is_normal(each.text))
    return any(line.is_for_everyone and _says_the_same(line.text, row) for line in lines)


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
