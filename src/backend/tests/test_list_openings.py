"""Finding the row that opens a list, so that it can be printed again on the next page."""

from __future__ import annotations

import pytest

from core.list_openings import opening_of


@pytest.mark.parametrize(
    ("opening", "rows"),
    [
        ("Call RIGHT AWAY:", "- If you have a fever\n- If your wound is red"),
        ("When going up and down stairs:", "- Have someone help you.\n- Use the handrail."),
        ("The chance is higher if you", "• are age 60 or older\n• take a steroid drug"),
        ("At home: Avoid these:", "Driving\nSwimming"),
        ("At home: These are OK:", "Driving\nSwimming"),
        ("Do not:", "Drive\nSwim\nLift a child"),
    ],
)
def test_first_row_opens_the_list_below_it(opening: str, rows: str):
    assert opening_of(f"{opening}\n{rows}") == opening


@pytest.mark.parametrize(
    "text",
    [
        "Do not:\n- Drive\n- Swim\nYou may:\n- Walk\n- Rest",
        "Do not:\n- Drive\n- You may:\n- Walk",
        "Do not:\nDrive\nSwim\nYou may\nWalk",
        "Do not:\nDrive\nAfter 2 weeks\nSwim",
        "Do not:\n- Drive\n- After 2 weeks\n- Swim",
    ],
)
def test_line_with_a_second_heading_has_no_opening(text: str):
    assert opening_of(text) is None


@pytest.mark.parametrize(
    "text",
    [
        "Do not:\nDrive\nTake your pills with food",
        "Avoid these:\nDriving\nSwimming\nRest at home.",
        "Do not:\n- Drive\n- Swim\nRest at home.",
        "Avoid these:\nDriving\n\nSwimming",
        "Exercise:\n- Walk, with\n• a cane\n• a walker",
    ],
)
def test_line_has_no_opening_if_a_row_may_not_belong_to_the_list(text: str):
    assert opening_of(text) is None


@pytest.mark.parametrize(
    "text",
    [
        "Do not drive.",
        "Do not:\nDrive",
        "Walk every day.\nDrink water\nSleep well",
        "- Walk\n- Rest\n- Sleep",
        f"{'Many words. ' * 30}\n- Walk\n- Rest",
    ],
)
def test_line_without_a_list_has_no_opening(text: str):
    assert opening_of(text) is None
