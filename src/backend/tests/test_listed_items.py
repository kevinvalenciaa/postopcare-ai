"""Finding the items of a table or a list, and those that are in no line any more."""

from __future__ import annotations

from typing import Optional

import pytest

from core.checks.mixed_sides import is_a_table, what_is_mixed
from core.review.listed_items import ListedItem, in_no_line, items_of
from core.review.written_out import lines_written
from db.models import ActionLevel, Option, Statement


@pytest.mark.parametrize(
    ("text", "items"),
    [
        ("Activity\tYes\tNo\nWalking\t✓\t\nDriving\t\t✓", ("Walking", "Driving")),
        ("Activity\tWeek 1\tWeek 2\nDriving\tNo\tYes", ("Driving",)),
        ("You may\tDo not\nWalk\tDrive\nShower\tSwim", ("Walk", "Drive", "Shower", "Swim")),
        ("DO DON'T\nRest often Lift a child", ("Rest often", "Lift a child")),
        ("DO\nDON'T\nRest\nLift a child", ("Rest", "Lift a child")),
        ("Driving No Yes\nSwimming Yes No", ("Driving", "Swimming")),
        ("✓ Walk ✗ Smoke", ("Walk", "Smoke")),
        ("Common mistakes\nDrive\nSwim", ("Drive", "Swim")),
        ("Do not:\nSmoke\nTake your pills with food", ("Smoke", "Take your pills with food")),
        ("Do not: smoke. Kneel.", ("smoke", "Kneel")),
        ("Common mistakes: driving; swimming", ("driving", "swimming")),
        ("Common mistakes: driving, swimming, and lifting", ("driving", "swimming", "lifting")),
        ("Common mistakes: driving and swimming", ("driving", "swimming")),
        ("Common mistakes:\nDriving and swimming", ("Driving", "swimming")),
    ],
)
def test_items_are_named_without_headings_and_answers(text: str, items: tuple[str, ...]):
    assert items_of(text) == items


def test_time_belongs_to_the_item_beside_it():
    table = "Activity\tWhen\nWalking\tToday\nDriving\t2 weeks\nSwimming\tAfter your visit"
    assert items_of(table) == ("Walking", "Driving: 2 weeks", "Swimming: After your visit")


def test_table_with_one_activity_has_an_item():
    assert items_of("Activity\tYes\tNo\nDriving\t\t✓") == ("Driving",)


@pytest.mark.parametrize("text", ["Driving: 2 weeks", "Pets in bed: No", "Do not kneel or", "Common mistakes: driving"])
def test_sentence_about_one_thing_has_no_items(text: str):
    assert items_of(text) == ()


def lost(
    item: str, *lines: str, item_for: Optional[Option] = None, lines_for: Optional[Option] = None
) -> bool:
    statements = [Statement(text=line, option=lines_for) for line in lines]
    return in_no_line([ListedItem(item, item_for)], statements) == (item,)


@pytest.mark.parametrize(("item", "line"), [("Driving", "Do not drive."), ("Walk", "Walking is OK.")])
def test_item_can_have_another_ending(item: str, line: str):
    assert not lost(item, line)


def test_item_of_which_a_line_has_only_a_part_is_in_no_line():
    assert lost("Lift a child", "Do not lift.", "Hold your child.")


def test_time_can_be_written_in_another_unit():
    assert not lost("Driving: 2 weeks", "Do not drive for 14 days.")


def test_item_without_its_time_is_in_no_line():
    assert lost("Driving: 2 weeks", "Do not drive.")


def test_line_for_some_patients_does_not_have_the_item_for_everyone():
    assert lost("Driving", "Do not drive.", lines_for=Option.drain)


@pytest.mark.parametrize("lines_for", [None, Option.drain])
def test_line_that_all_its_patients_read_has_the_item(lines_for: Optional[Option]):
    assert not lost("Driving", "Do not drive.", item_for=Option.drain, lines_for=lines_for)


def test_line_for_other_patients_does_not_have_the_item():
    assert lost("Driving", "Do not drive.", item_for=Option.drain, lines_for=Option.blood_thinner)


def test_each_row_is_a_line():
    assert lines_written("You may walk.\n\n Do not  drive. \n---\n") == [
        "You may walk.",
        "Do not drive.",
    ]


@pytest.mark.parametrize("heading", ["Do not:", "Do not", "At home:", "Avoid the following"])
def test_heading_keeps_the_rows_below_it(heading: str):
    text = f"You may walk.\n{heading}\nDrive\nSwim\n\nRest often."
    assert lines_written(text) == ["You may walk.", f"{heading}\nDrive\nSwim", "Rest often."]


@pytest.mark.parametrize(
    "rows",
    [
        "Driving\t\t✓",
        "Walking\t✓\t\nDriving\t\t✓",
        "Driving\tNo\tYes\nYou may walk.",
        "Walk\tDrive\nSwim",  # a browser copies no tab for the empty cell in front of "Swim"
        "Walk\tDrive\n\nSwim",
        "\tSwim",  # below "Do not", with nothing below "You may"
        "Driving\t",  # with no "✓" below "Yes"
    ],
)
def test_rows_copied_from_a_table_are_still_a_table(rows: str):
    [line] = lines_written(rows)
    assert is_a_table(line)


@pytest.mark.parametrize(
    "rows",
    ["Swim\nLift a child", "Bend over\nSquat", "You may walk.\nDriving", "Do not lift.\nDriving"],
)
def test_items_copied_from_one_column_are_asked_about(rows: str):
    [line] = lines_written(rows)
    assert what_is_mixed(line, ActionLevel.none)


def test_items_below_a_heading_can_only_name_an_activity():
    assert lines_written("You may:\nSwim\n\nDo not:\nDrive") == ["You may:\nSwim", "Do not:\nDrive"]


def test_empty_cells_of_a_copied_row_stay():
    assert lines_written("Driving \t\t ✓") == ["Driving\t\t✓"]


def test_tab_behind_a_bullet_is_no_column():
    assert lines_written("•\tYou may walk.\n•\tDo not drive.") == [
        "• You may walk.",
        "• Do not drive.",
    ]


@pytest.mark.parametrize(
    "rows", ["✗\nDriving", "Driving\n✓", "Driving\nNo", "🚫\nDriving\nSwimming", "👎\nDriving"]
)
def test_sign_in_a_row_of_its_own_stays_with_its_words(rows: str):
    assert lines_written(rows) == [rows]


@pytest.mark.parametrize("ruler", ["", "---", "_____", "* * *", "•"])
def test_row_that_says_nothing_is_no_line(ruler: str):
    assert lines_written(f"You may walk.\n{ruler}\nDo not drive.") == [
        "You may walk.",
        "Do not drive.",
    ]
