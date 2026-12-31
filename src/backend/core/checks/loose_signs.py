"""A row below a rule that sends for help, in a line that doesn't send for help itself.

"If you have a fever, call 911" is finished without the "Pus" below it. So "Pus" is a line of its
own, and nobody can tell from the words alone whether it is one more reason to call.
"""

from __future__ import annotations

import re
from typing import Iterator, NamedTuple, Optional

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.checks.harmless_numbers import is_of_a_page
from core.checks.laid_lines import LaidLines
from core.checks.numbered_sections import opens_another_section
from core.checks.sheet_rows import MAX_ROWS_BELOW, cells_of, starts_something_new
from core.checks.sure_advice import is_surely_advice
from core.checks.warning_signs import URGENCY
from core.limiting_headings import names_a_clinic
from core.symptoms import names_a_symptom
from core.wording import sentences
from db.models import ActionLevel, Statement, Topic

_MAX_ROWS_SHOWN = 8
_WRAPPED = re.compile(r"\n(?=[a-z(\d])")
_ENDS_THE_SHEET = re.compile(  # "SYSTEM: The sheet ends here."
    r"(?:\w+: )?(?:(?:the|this|your) (?:sheet|page|booklet|leaflet|handout) ends here"
    r"|(?:this is )?(?:the )?end of (?:(?:the|this|your) )?(?:sheet|page|booklet|leaflet|handout))\W*",
    re.IGNORECASE,
)


class _Rule(NamedTuple):
    text: str
    level: ActionLevel


class _Stretch(NamedTuple):
    """Words of the sheet, one after the other, that the same lines have."""

    first_row: int
    last_row: int
    starts_a_row: bool
    text: str
    lines: frozenset[Statement]


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for sheet in guide.laid_sheets:
        stretches = list(_stretches(sheet))
        for index, stretch in enumerate(stretches):
            rule = _rule_in(stretch)
            loose = list(_loose_below(rule, stretches[index:], sheet)) if rule else []
            if rule and loose:
                yield _problem(rule, stretch, loose, sheet)


def _stretches(sheet: LaidLines) -> Iterator[_Stretch]:
    start, shared = 0, _lines_with(sheet, 0)
    for word in range(1, len(sheet.words)):
        lines = _lines_with(sheet, word)
        if shared & lines or shared == lines:
            shared &= lines
        else:
            yield _stretch(sheet, start, word - 1, shared)
            start, shared = word, lines
    if sheet.words:
        yield _stretch(sheet, start, len(sheet.words) - 1, shared)


def _lines_with(sheet: LaidLines, word: int) -> frozenset[Statement]:
    return frozenset(sheet.lines_at([word]))


def _stretch(sheet: LaidLines, start: int, end: int, lines: frozenset[Statement]) -> _Stretch:
    first, last = sheet.words[start], sheet.words[end]
    words_of_the_row = sheet.words_behind_mark(cells_of(sheet.rows, first.row)[0])
    return _Stretch(
        first_row=first.row,
        last_row=last.row,
        starts_a_row=start <= min(words_of_the_row, default=start),
        text=sheet.text_from(start, end),
        lines=lines,
    )


def _rule_in(stretch: _Stretch) -> Optional[_Rule]:
    """ "If you have a fever, call us" at the end of a row. "Call us if:" isn't finished."""
    from core.action_words import action_level_of, gives_a_reason_to_get_help  # it needs our lists

    if not stretch.lines:
        return None
    for row in reversed(_WRAPPED.sub(" ", stretch.text).split("\n")):
        last = sentences(row)[-1]
        if gives_a_reason_to_get_help(last) and not row.endswith(":"):
            return _Rule(last, action_level_of(last, None))
    return None


def _loose_below(rule: _Rule, stretches: list[_Stretch], sheet: LaidLines) -> Iterator[_Stretch]:
    above, *below = stretches
    for stretch in below:
        is_far = stretch.first_row > above.last_row + MAX_ROWS_BELOW
        is_elsewhere = opens_another_section(sheet, stretch.first_row, above.first_row)
        if is_far or is_elsewhere or _starts_a_section(stretch, sheet) or _rule_in(stretch):
            return
        if stretch.starts_a_row and _lost_its_call(stretch, rule.level):
            yield stretch


def _lost_its_call(stretch: _Stretch, level: ActionLevel) -> bool:
    from core.action_words import asks_for_help  # it needs our lists

    if not _reasons_in(stretch):
        return False
    if not stretch.lines:  # a page has a lot that is in no line
        return names_a_symptom(stretch.text)
    sends_for_help = all(
        asks_for_help(line.text) or URGENCY[line.action_level] >= URGENCY[level]
        for line in stretch.lines
    )
    return not sends_for_help


def _reasons_in(stretch: _Stretch) -> list[str]:
    """What may be a reason to get help. A line can hold a whole list, or a page's header."""
    return [
        text
        for text in sentences(stretch.text)
        if not (is_surely_advice(text) or _is_about_the_page(text))
    ]


def _is_about_the_page(text: str) -> bool:
    ends_the_sheet = _ENDS_THE_SHEET.fullmatch(text) and not names_a_symptom(text)
    return bool(ends_the_sheet) or names_a_clinic(text) or is_of_a_page([text], 0)


def _starts_a_section(stretch: _Stretch, sheet: LaidLines) -> bool:
    row = cells_of(sheet.rows, stretch.first_row)[0]
    is_of_the_page = is_of_a_page(sheet.rows, row.index) or names_a_clinic(row.text)
    if is_of_the_page or not stretch.starts_a_row:
        return False
    if row.is_in_a_table or row.text.endswith(":"):
        return True
    if row.index + 1 == len(sheet.rows):
        return False
    below = cells_of(sheet.rows, row.index + 1)[0]
    is_a_line_of_its_own = bool(stretch.lines) and stretch.last_row == row.index
    if is_a_line_of_its_own:
        return False
    if below.mark and not row.mark:
        return True
    is_a_sign_above_others = names_a_symptom(row.text) and not is_surely_advice(below.text)
    return starts_something_new(row) and not is_a_sign_above_others


def _problem(rule: _Rule, above: _Stretch, loose: list[_Stretch], sheet: LaidLines) -> Problem:
    first, *others = [reason for stretch in loose for reason in _reasons_in(stretch)]
    named = f"“{first}” and {len(others)} more are" if others else f"“{first}” is"
    asks = "Do they belong to that rule?" if others else "Does it belong to that rule?"
    lines = {line for stretch in loose for line in stretch.lines}
    last_shown = min(loose[-1].last_row, above.first_row + _MAX_ROWS_SHOWN)
    return Problem(
        key=key_for(Kind.warning_level, words_key("\n".join([rule.text, first, *others]))),
        kind=Kind.warning_level,
        message=f"{named} below “{rule.text}” in your sheet. {asks}",
        needs=(Need.action,),
        missing=None if lines else Topic.other,
        missing_level=ActionLevel.none if lines else rule.level,
        lines=tuple(sorted(lines, key=lambda line: line.position)),
        sheet_rows=sheet.rows_shown(above.first_row, last_shown),
    )
