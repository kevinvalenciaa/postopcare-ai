"""Pasted sheets with a row in the middle of a sentence, and what a reviewer hears about them.

No "try not to" and no waiting time may get lost without a problem, whatever row stands there.
"""

from __future__ import annotations

import pytest

from core.checks import Kind
from core.checks.findings import Problem
from tests.pasted_sheets import problems_in, sorted_guides

_ABOUT_THE_SHEET = {Kind.lost_words, Kind.dropped_dont, Kind.mixed_sides}


def problems_about(sheet: str) -> list[list[Problem]]:
    """For each answer of the model, what is wrong with how the sheet became a guide."""
    return [
        [problem for problem in problems_in(guide) if problem.kind in _ABOUT_THE_SHEET]
        for guide in sorted_guides(sheet)
    ]


def shows(problem: Problem, words: str) -> bool:
    texts = [problem.sheet_rows or "", *(line.text for line in problem.lines)]
    return any(words in " ".join(text.split()) for text in texts)


def always_asks_about(sheet: str, *halves: str) -> bool:
    """Whether some problem shows both halves of a sentence, whatever the model answers."""
    return all(
        any(all(shows(problem, half) for half in halves) for problem in problems)
        for problems in problems_about(sheet)
    )


@pytest.mark.parametrize(
    "between",
    [
        "Your health is our mission",
        "Rivertown Ortho",
        "We care about you",
        "Caring for you every day",
        "Get well soon!",
        "Turn over",
        "Phone: 402-555-0136",
    ],
)
@pytest.mark.parametrize(
    "opening", ["Try not to", "Do not", "Never", "Rest at home and try not to"]
)
def test_unknown_row_in_a_dont_is_shown_with_both_halves(opening: str, between: str):
    rest = "put weight on your left leg."
    assert always_asks_about(f"{opening}\n{between}\n{rest}", opening, between, rest)


@pytest.mark.parametrize(
    "sheet",
    [
        "No\nRivertown Ortho\nlifting for 6 weeks.",
        "• No\nRivertown Ortho\nlifting for 6 weeks.",
        "Rest at home. No\nRivertown Ortho\nlifting for 6 weeks.",
        "Walk with a walker.\nNo\nRivertown Ortho\nPage 1 of 2\nlifting for 6 weeks.",
    ],
)
def test_unknown_row_below_a_no_is_shown_with_both_halves(sheet: str):
    assert always_asks_about(sheet, "No", "Rivertown Ortho", "lifting for 6 weeks.")


@pytest.mark.parametrize(
    "between",
    [
        "Caring for you every day",
        "Your health is our mission",
        "Questions? Call 555-0100",
        "Questions? Call 402-555-0136",
        "Phone: 402-555-0136",
    ],
)
def test_do_and_not_are_never_torn_apart_in_silence(between: str):
    rest = "not put cream on the wound."
    assert always_asks_about(f"Do\n{between}\n{rest}", "Do", rest)


def test_do_above_a_capital_not_is_a_problem():
    sheet = "Do\nYour health is our mission\nNot put cream on the wound."
    assert always_asks_about(sheet, "Do", "Not put cream on the wound.")


def test_number_below_an_unknown_row_is_a_problem():
    sheet = "You may drive after week\nRivertown Ortho\n6. You may shower after 2 days."
    assert always_asks_about(sheet, "You may drive after week", "6")


@pytest.mark.parametrize(
    ("heading", "items"),
    [
        ("Aspirin products", "Bayer\nExcedrin"),
        ("Your driver does the driving", "Lift a child"),
        ("Your driver does the driving", "Lift a child\nClimb ladders"),
        ("Take a rest from", "Mowing the lawn\nLifting the laundry"),
    ],
)
@pytest.mark.parametrize("layout", ["{}\n{}", "{}:\n{}"])
def test_heading_that_may_ban_its_items_stays_above_them(heading: str, items: str, layout: str):
    assert always_asks_about(layout.format(heading, items), heading, *items.split("\n"))


@pytest.mark.parametrize(
    "above",
    [
        "MEDICINES TO AVOID\n• Advil\n• Motrin\n\n",
        "Do not take these for 7 days:\n• Advil\n• Motrin\n\n",
        "Do not take for 7 days:\n• Advil\n• Motrin\n",
        "Do not take any aspirin for 7 days.\n",
        "Do not take any aspirin for 7 days.\n\n",
        "MEDICINES\n",
    ],
)
def test_list_above_a_heading_that_may_ban_its_items_does_not_matter(above: str):
    rows = ("Aspirin products", "Bayer", "Excedrin")
    assert always_asks_about(above + "\n".join(rows), *rows)


@pytest.mark.parametrize(
    "sheet",
    [
        "11. Keep it dry.\n12.\nDo not drive.",
        "11.\nKeep it dry.\n12.\nDo not drive.",
        "Rest at home.\n12.\nDo not drive.",
        "WHAT TO DO\n12.\nKeep it dry.",
        "Swimming\nDrive\nRun",
        "Walking\nSwimming\nHeavy lifting",
        "Your driver does the driving\nWalk every day",
    ],
)
def test_sheet_that_loses_nothing_raises_no_problem(sheet: str):
    assert problems_about(sheet) == [[], []]
