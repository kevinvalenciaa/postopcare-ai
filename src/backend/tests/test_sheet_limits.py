"""Pasted sheets with a heading that says when the rows below it count, in which case or for whom.

Whatever the model answers, each row keeps the heading or a reviewer sees both of them.
"""

from __future__ import annotations

from typing import Iterator

import pytest

from core.checks import Kind, Problem
from db.models import GuideVersion
from tests.pasted_sheets import guides_of_many_answers, problems_in, sorted_guides

_ROWS = ("Take a bath.", "Drive.", "Start your blood thinner again.")
_BULLET = "• "
_NO_BULLET = ""
_BULLETS = pytest.mark.parametrize("bullet", [_BULLET, _NO_BULLET], ids=["bullets", "no bullets"])
_LOOKS = pytest.mark.parametrize("look", ["{}", "{}:"], ids=["plain", "colon"])
_CAPITALS = pytest.mark.parametrize("cased", [str, str.upper], ids=["small", "capitals"])

_TIMES = [
    "Six weeks after surgery",
    "Second week",
    "Your second month",
    "Third month",
    "Week six",
    "After six weeks",
    "One month after surgery",
    "2nd week",
    "Goals for your third month",
    "After your first visit",
    "A sample day in your second week",
    "Before bed",
    "First shower",
    "While you are still in the hospital",
]
_CONDITIONS = [
    "If you have a drain",
    "If you take insulin",
    "With a cast",
    "On crutches",
    "Diabetes",
    "Constipation",
    "Open repair",
    "After an open repair",
    "Had an emergency C-section?",
]
_PEOPLE = [
    "For your family",
    "Questions to ask at your visit",
    "Parents",
    "For your physical therapist",
    "Give this to your dentist",
    "Instructions for your driver",
]


def sheet_below(heading: str, bullet: str) -> str:
    rows = "\n".join(bullet + row for row in _ROWS)
    return f"Keep the bandage clean.\n\n{heading}\n{rows}"


def rows_in_doubt(guide: GuideVersion, heading: str) -> list[str]:
    """The rows whose lines lack the heading, without a problem that shows both."""
    problems = problems_in(guide)
    return [
        line.text
        for line in guide.statements
        if any(row in line.text for row in _ROWS) and heading.rstrip(":") not in line.text
        if not any(line in problem.lines and shows(problem, heading) for problem in problems)
    ]


def shows(problem: Problem, words: str) -> bool:
    return words.rstrip(":") in (problem.sheet_rows or "")


@_CAPITALS
@_LOOKS
@_BULLETS
@pytest.mark.parametrize("heading", [*_TIMES, *_CONDITIONS, *_PEOPLE])
def test_no_row_loses_its_limit_in_silence(heading: str, bullet: str, look: str, cased):
    heading = look.format(cased(heading))
    guides = guides_of_many_answers(sheet_below(heading, bullet))
    assert [rows_in_doubt(guide, heading) for guide in guides] == [[]] * 5


@_BULLETS
@pytest.mark.parametrize("heading", [each.upper() for each in _TIMES[:8]])
def test_time_in_words_goes_with_each_row(heading: str, bullet: str):
    for guide in sorted_guides(sheet_below(heading, bullet)):
        assert texts_of(guide)[1:] == [f"{heading}: {row}" for row in _ROWS]


@_BULLETS
def test_time_in_words_gives_the_same_days_as_in_digits(bullet: str):
    in_words, in_digits = (
        [days_of(guide) for guide in sorted_guides(sheet_below(heading, bullet))]
        for heading in ("AFTER SIX WEEKS", "AFTER 6 WEEKS")
    )
    assert in_words == in_digits == [[(None, None)] + [(42, None)] * 3] * 2


def test_next_time_ends_the_one_above():
    sheet = "SECOND WEEK\n• Take a bath.\n\nTHIRD WEEK\n• Drive."
    for guide in sorted_guides(sheet):
        assert texts_of(guide) == ["SECOND WEEK: Take a bath.", "THIRD WEEK: Drive."]


def test_next_heading_ends_a_limit():
    sheet = "If you have a drain\n• Take a bath.\n\nDiet\n• Eat slowly."
    for guide in sorted_guides(sheet):
        [line] = [text for text in texts_of(guide) if "Eat slowly." in text]
        assert "drain" not in line


@pytest.mark.parametrize("limit", ["First week", "If you have a drain"])
def test_limit_above_a_list_of_donts_stays_with_them(limit: str):
    for guide in sorted_guides(f"{limit}\nDo not:\n• Drive\n• Swim"):
        assert all(limit in text and "Do not" in text for text in texts_of(guide))


def test_heading_that_names_today_is_not_copied():
    """The patient may read the line on any day."""
    for guide in sorted_guides("TODAY\n• Rest often.\n• Eat slowly."):
        assert not any("TODAY:" in text for text in texts_of(guide))


# Headings that limit nothing


@_CAPITALS
@_BULLETS
@pytest.mark.parametrize(
    "heading",
    ["Bathing", "Activity", "Wound care", "Diet", "Pain control", "Follow-up", "Every day"]
    + ["Recovery after surgery", "Your next visit", "Swelling and bruising"],
)
def test_harmless_heading_is_no_problem(heading: str, bullet: str, cased):
    heading = cased(heading)
    rows = "\n".join(bullet + row for row in ("Rest often.", "Eat slowly."))
    for problem in problems_about_rows(f"Keep the bandage clean.\n\n{heading}\n{rows}"):
        assert not shows(problem, heading)


def problems_about_rows(sheet: str) -> Iterator[Problem]:
    for guide in guides_of_many_answers(sheet):
        yield from (each for each in problems_in(guide) if each.kind is Kind.lost_words)


def texts_of(guide: GuideVersion) -> list[str]:
    return [line.text for line in guide.statements]


def days_of(guide: GuideVersion) -> list[tuple]:
    return [(line.first_day, line.last_day) for line in guide.statements]
