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
        "Please turn over",
        "please turn over",
        "\nPlease turn over\n",
        "Please see the other side",
        "Your health is our mission",
        "Please turn over\nPage 1 of 2",
        "Please turn over\n\nPage 2 of 2\nHarbor Joint Institute\n",
        "Rivertown Ortho",
        "We care about you",
        "Get well soon!",
    ],
)
@pytest.mark.parametrize("rest", ["put weight on your left leg.", "Put weight on your left leg."])
def test_try_not_to_is_never_lost_in_silence(between: str, rest: str):
    assert always_asks_about(f"Try not to\n{between}\n{rest}", "Try not to", rest)


@pytest.mark.parametrize(
    ("opening", "rest"),
    [
        ("Be careful not to", "put weight on your left leg."),
        ("You should try not to", "put weight on your left leg."),
        ("Try to avoid", "putting weight on your left leg."),
        ("Rest at home and try not to", "put weight on your left leg."),
        ("Try not to", "Lift a child."),
        ("Try not to", "lift."),
        ("Try not to", "lift anything heavy."),
    ],
)
def test_no_opening_of_a_dont_is_lost_in_silence(opening: str, rest: str):
    assert always_asks_about(f"{opening}\nPlease turn over\n{rest}", opening, rest)


@pytest.mark.parametrize(
    "sheet",
    [
        "{}\nRest often.",
        "1. Keep the cut dry.\n2. {}\n3. Rest.",
        "• Keep the cut dry.\n• {}\n• Rest.",
    ],
)
def test_layout_around_a_cut_dont_does_not_matter(sheet: str):
    rest = "put weight on your left leg."
    cut = sheet.format(f"Try not to\nPlease turn over\n{rest}")
    assert always_asks_about(cut, "Try not to", rest)


@pytest.mark.parametrize(
    "sheet",
    [
        "Do\nPlease turn over\nnot put cream on the wound.",
        "Do\nCaring for you every day\nnot put cream on the wound.",
        "Do\nYour health is our mission\nnot put cream on the wound.",
        "Do\nQuestions? Call 555-0100\nnot put cream on the wound.",
        "Do\nPhone: 402-555-0136\nnot put cream on the wound.",
        "Keep it dry. Do\nPlease turn over\nnot put cream on the wound.",
    ],
)
def test_do_and_not_are_never_torn_apart_in_silence(sheet: str):
    assert always_asks_about(sheet, "Do", "not put cream on the wound.")


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("You may drive after week", "6. You may shower after 2 days."),
        ("You may drive after week", "6.\nYou may shower after 2 days."),
        ("You may drive after week", "6\nYou may shower after 2 days."),
        ("You may drive again after week", "12.\nCall us with questions."),
        ("Keep the cut dry for 2 days. You may drive after week", "6. Call us with questions."),
        ("You can go back to sports after week", "12. Ask us first."),
        ("Start your Eliquis again on day", "5.\nCall us with questions."),
        ("Remove the bandage on day", "3.\nKeep the cut dry."),
        ("Wear the sling until week", "6.\nKeep the cut dry."),
        ("Wear the sling until week", "6. Keep the cut dry."),
        ("Take your temperature every day until day", "10.\nRest at home."),
        ("Your follow-up visit is on December", "12.\nBring this sheet."),
        ("You may lift up to", "10.\nRest at home."),
        ("Do not drive until week", "6. You may shower after 2 days."),
        ("No lifting until week", "12.\nRest at home."),
        ("Do not lift anything heavy before week", "12.\nRest at home."),
        ("Do not lift more than", "10.\npounds"),
    ],
)
def test_number_at_the_start_of_a_row_is_never_lost_in_silence(first: str, second: str):
    number = second.split()[0].rstrip(".")
    assert always_asks_about(f"{first}\n{second}", first.rpartition(". ")[2], number)


@pytest.mark.parametrize(
    "sheet",
    [
        "11. Keep it dry.\n12.\nDo not drive.",
        "11.\nKeep it dry.\n12.\nDo not drive.",
        "Rest at home.\n12.\nDo not drive.",
        "WHAT TO DO\n12.\nKeep it dry.",
        "Try not to\nput weight on your left leg.",
        "Try not to\nPage 1 of 2\nput weight on your left leg.",
        "Try not to\nQuestions? Call 555-0100\nput weight on your left leg.",
        "No\nHarbor Joint Institute\nlifting for 6 weeks.",
        "Swimming\nDrive\nRun",
    ],
)
def test_sheet_that_comes_out_right_raises_no_problem(sheet: str):
    assert problems_about(sheet) == [[], []]
