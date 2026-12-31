"""Items of a flat list that look like the heading of the rows below them, and surely are none.

"• Constipation" above "• Take Miralax" may say for whom that is. Above "• Take a stool softener"
it doesn't matter, for those words say themselves what it is for.
"""

from __future__ import annotations

import re
from typing import Optional, Sequence

from core.checks.medicines import names_a_medicine
from core.checks.sheet_rows import Row, cells_of
from core.checks.subjects import Subject, subjects_in
from core.limiting_headings import asks_for_help

_CONSTIPATION = re.compile(r"constipation\W*", re.IGNORECASE)
_SAYS_IT_IS_FOR_CONSTIPATION = re.compile(
    r"(?:take|use|try) (?:an? |your |the )?stool softeners?"
    r"(?: (?:(?:once|twice|\d times) a day|every (?:day|night|morning)|daily|at bedtime))?\W*",
    re.IGNORECASE,
)
_WITH_FOOD = re.compile(
    r"(?:always )?with (?:some )?(?:food|a meal|meals|a snack)\W*", re.IGNORECASE
)
_PAINKILLER = r"(?:ibuprofen|advil|motrin|naproxen|aleve|aspirin)"
# Nobody forbids these only with food, for that is how they are taken.
_FORBIDS_A_PAINKILLER = re.compile(
    rf"(?:do not|don['’]t|never) take (?:any )?{_PAINKILLER}(?:(?:,|,? or|,? and) {_PAINKILLER})*\W*",
    re.IGNORECASE,
)
_TIME_OF_DAY = re.compile(
    r"(?:in the (?:morning|afternoon|evening)|at (?:noon|night|bedtime)|before bed)\W*",
    re.IGNORECASE,
)
_MEDICINE = r"take (?:your |the |all )*(?:\w+ )?(?:pills?|medicines?|medications?)"
_ASKS_WHEN_TO_TAKE_THEM = re.compile(  # "Take your pills:", unlike the order "Take all your pills."
    rf"(?:how|when) to {_MEDICINE}\W*|{_MEDICINE}\s*:",
    re.IGNORECASE,
)
_IS_A_BAN = re.compile(r"(?:do not|don['’]t|never|no)\b", re.IGNORECASE)
_NAMES_MEDICINE = re.compile(r"\b(?:take|taking|pills?|medicines?|medications?)\b", re.IGNORECASE)
# What the time for a pill, food and constipation have nothing to do with.
_OTHER_SUBJECTS = frozenset(
    {
        Subject.alcohol,
        Subject.bandage,
        Subject.bathing,
        Subject.crossing_legs,
        Subject.desk_work,
        Subject.driving,
        Subject.flying,
        Subject.getting_wet,
        Subject.kneeling,
        Subject.lifting,
        Subject.moving,
        Subject.physical_work,
        Subject.sling,
        Subject.smoking,
        Subject.stairs,
        Subject.stitches,
        Subject.stockings,
        Subject.visit,
        Subject.walking_aid,
        Subject.work,
    }
)


def is_surely_an_item(row: Row, rows: list[str], below: Sequence[str]) -> bool:
    """Whether no text below can need what a row of the same list says."""
    if not (row.mark and below and cells_of(rows, row.index + 1)[0].style == row.style):
        return False
    if _says_when_to_take_them(row, rows):
        return all(map(_is_about_something_else, below))
    needs_no_heading = _what_needs_no_heading(row.text)
    if needs_no_heading is None or not needs_no_heading.fullmatch(below[0]):
        return False
    return all(needs_no_heading.fullmatch(text) or _is_about_something_else(text) for text in below)


def _what_needs_no_heading(item: str) -> Optional[re.Pattern[str]]:
    if _CONSTIPATION.fullmatch(item):
        return _SAYS_IT_IS_FOR_CONSTIPATION
    return _FORBIDS_A_PAINKILLER if _WITH_FOOD.fullmatch(item) else None


def _says_when_to_take_them(row: Row, rows: list[str]) -> bool:
    """ "• At noon" below "• In the morning" and "Take your pills:"."""
    for index in range(row.index, -1, -1):
        above = cells_of(rows, index)[0]
        if above.style != row.style:
            return _ASKS_WHEN_TO_TAKE_THEM.fullmatch(above.text) is not None
        if not (_TIME_OF_DAY.fullmatch(above.text) or _WITH_FOOD.fullmatch(above.text)):
            return False
    return False


def _is_about_something_else(text: str) -> bool:
    if asks_for_help(text) or _FORBIDS_A_PAINKILLER.fullmatch(text):
        return True
    subjects = subjects_in(text)
    names_medicine = names_a_medicine(text) or _NAMES_MEDICINE.search(text) is not None
    is_apart = _IS_A_BAN.match(text) is not None or not names_medicine
    return bool(subjects) and subjects <= _OTHER_SUBJECTS and is_apart
