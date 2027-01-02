"""A row of the clinic's sheet that lost the heading that says when it counts, or for whom.

"Take a bath" below "Six weeks after surgery" is wrong on the first day. It doesn't matter here how
the sheet was read: each row has the heading in its line, or the clinician decides. Only a heading
that surely limits nothing, such as "Bathing", can stay behind.
"""

from __future__ import annotations

from typing import Iterator

from core.allowed_rows import allows_one_thing, is_surely_apart_from
from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.checks.laid_lines import LaidLines, words_in
from core.checks.limited_rows import Part, limited_lists
from core.checks.sheet_rows import Row
from core.limiting_headings import asks_for_help, is_only_right_today, names_a_limit
from core.list_headings import starts_at_once
from core.permissions import says_what_to_expect
from core.quantities import quantities
from db.models import Origin, Statement

_SAYS_LITTLE = frozenset(
    "a an the your our and or of to for in on at is are be you surgery operation procedure"
    " recovery home".split()
)
_MAX_ROWS_SHOWN = 8


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for sheet in guide.laid_sheets:
        for heading, parts in _lists(sheet):
            yield _problem(heading, parts, sheet)


def words_told(sheet: LaidLines) -> set[int]:
    """The words of headings that no other rule needs to ask about."""
    return {index for heading, _ in _lists(sheet) for index in sheet.words_in_cell(heading)}


def _lists(sheet: LaidLines) -> Iterator[tuple[Row, list[Part]]]:
    """Each heading with the parts below it whose lines don't have it."""
    for heading, parts in limited_lists(sheet):
        with_heading = _lines_with(heading, sheet)
        needing_it = [part for part in parts if _needs(heading, part)]
        lost = [part for part in needing_it if _has_words_apart(part, with_heading, sheet)]
        if lost:
            yield heading, lost


def _lines_with(heading: Row, sheet: LaidLines) -> frozenset[Statement]:
    """Those with all that it says. "First week" has only a half of "Second week"."""
    words = sheet.words_behind_mark(heading)
    telling = [index for index in words if sheet.words[index].text not in _SAYS_LITTLE]
    return sheet.lines_with_all(telling or words)


def _has_words_apart(part: Part, with_heading: frozenset[Statement], sheet: LaidLines) -> bool:
    """Whether a line has "Drive" without the heading, even if another has "Take a bath" with it."""
    lines_of_each_word = (sheet.lines_at([index]) for index in part.words)
    return any(
        lines and not any(line in with_heading or _was_given_a_limit(line, part) for line in lines)
        for lines in lines_of_each_word
    )


def _needs(heading: Row, part: Part) -> bool:
    if allows_one_thing(heading.text) and is_surely_apart_from(heading.text, part.text):
        return False
    can_stay = starts_at_once(heading.text) and _can_stay(part.text)
    return not (can_stay or asks_for_help(part.text))


def _can_stay(text: str) -> bool:
    """ "Do not drive for 24 hours" and "You may feel sleepy", which can lose "TODAY"."""
    has_its_own_end = any(amount.is_time_limit for amount in quantities(text))
    return has_its_own_end or is_only_right_today(text) or says_what_to_expect(text)


def _was_given_a_limit(line: Statement, part: Part) -> bool:
    """Whether a reviewer wrote "Take a bath from week 6 on"."""
    if line.origin is not Origin.clinician:
        return False
    own = {word.text for word in words_in(part.text)}
    added = " ".join(word.text for word in words_in(line.text) if word.text not in own)
    return names_a_limit(added)


def _problem(heading: Row, parts: list[Part], sheet: LaidLines) -> Problem:
    last_shown = min(parts[-1].row, heading.index + _MAX_ROWS_SHOWN)
    texts = [heading.text, *(part.text for part in parts)]
    with_heading = _lines_with(heading, sheet)
    lines = sheet.lines_at(index for part in parts for index in part.words)
    return Problem(
        key=key_for(Kind.lost_words, words_key("\n".join(texts))),
        kind=Kind.lost_words,
        message=(
            f"{_named(parts)} below “{heading.text}” in your sheet, but the guide doesn’t say so."
        ),
        needs=(Need.limit,),
        lines=tuple(line for line in lines if line not in with_heading),
        sheet_rows=sheet.rows_shown(heading.index, last_shown),
    )


def _named(parts: list[Part]) -> str:
    first, *others = parts
    return f"“{first.text}” and {len(others)} more are" if others else f"“{first.text}” is"
