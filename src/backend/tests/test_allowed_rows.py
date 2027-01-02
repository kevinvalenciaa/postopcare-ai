"""Only an activity waits with the "OK after 2 weeks" above it. A reason to call never does."""

from __future__ import annotations

import pytest

from core.checks.findings import Kind
from tests.pasted_sheets import guides_of_many_answers
from tests.test_sheet_tables import lines_of
from tests.test_tick_boxes import asks_about

ALLOWS = [
    "Activity: OK after 2 weeks",
    "Activity - OK after 2 weeks",
    "Activities (OK after 2 weeks)",
    "Work: OK after 1 week",
    "Showering is OK after 2 days",
    "You may shower after 2 days:",
    "After 2 days, you may shower:",
]
OK_TO_A_GROUP = ALLOWS[:3]


@pytest.mark.parametrize("allows", ALLOWS)
@pytest.mark.parametrize("bullet", ["", "• "])
@pytest.mark.parametrize(
    "row",
    [
        "Call 911 if you have chest pain.",
        "Take your pills with food.",
        "Rest at home.",
        "Do not soak in a tub for 2 weeks.",
    ],
)
def test_what_counts_from_the_first_day_on_stands_alone(allows: str, bullet: str, row: str):
    sheet = f"{allows}\n{bullet}{row}"
    assert lines_of(sheet) == [allows, row]
    assert Kind.lost_words not in asks_about(sheet)


@pytest.mark.parametrize("allows", ALLOWS)
def test_no_model_can_put_a_reason_to_call_into_its_line(allows: str):
    help_row = "Call 911 if you have chest pain."
    for guide in guides_of_many_answers(f"{allows}\n{help_row}"):
        assert [line.text for line in guide.statements] == [allows, help_row]


@pytest.mark.parametrize("bullet", ["", "• "])
def test_each_row_below_it_is_read_by_itself(bullet: str):
    allows = "Showering is OK after 2 days"
    rows = ["Do not lift.", "Rest at home.", "Driving"]
    sheet = "\n".join([allows, *(bullet + row for row in rows)])
    assert lines_of(sheet) == ["Do not lift.", "Rest at home.", f"{allows}: Driving"]


@pytest.mark.parametrize("allows", OK_TO_A_GROUP)
@pytest.mark.parametrize("row", ["Walking: Yes", "• Lifting", "• Return to work", "• Short walks"])
def test_an_activity_keeps_the_time_above_it(allows: str, row: str):
    assert lines_of(f"{allows}\n{row}") == [f"{allows}: {row.removeprefix('• ')}"]


@pytest.mark.parametrize("row", ["Gentle stretching", "Walk every day.", "Stop if it hurts"])
def test_a_row_that_may_have_to_wait_is_asked_about(row: str):
    sheet = f"Activity: OK after 2 weeks\n• {row}"
    assert row in lines_of(sheet)
    assert Kind.lost_words in asks_about(sheet)


@pytest.mark.parametrize(
    "heading",
    [
        "You may shower, but do not:",
        "You may shower but avoid:",
        "You can walk, but you cannot:",
        "You may eat anything except:",
        "Exercise: OK, without:",
        "You may exercise but skip",
    ],
)
def test_what_is_banned_stays_with_its_ban(heading: str):
    sheet = f"{heading}\n• Take aspirin"
    assert "Take aspirin" not in lines_of(sheet)
    assert Kind.mixed_sides in asks_about(sheet)


@pytest.mark.parametrize(
    "heading",
    [
        "You may return to work with restrictions",
        "You may return to work after 1 week with restrictions:",
        "You may return to sports with a few exceptions:",
        "Work: Yes, with limits",
        "Work: Yes (restrictions below)",
        "You may walk with hip precautions:",
        "You may drive under certain conditions",
        "You may return to work with some rules:",
    ],
)
def test_limits_stay_with_the_heading_that_announces_them(heading: str):
    sheet = f"{heading}\n• Kneeling\n• Night shifts"
    assert not {"Kneeling", "Night shifts"} & set(lines_of(sheet))
    assert Kind.mixed_sides in asks_about(sheet)


def test_a_precaution_never_reads_like_a_step():
    sheet = "You may walk with hip precautions\n• Crossing your legs"
    assert "Crossing your legs" not in lines_of(sheet)
    assert Kind.mixed_sides in asks_about(sheet)


def test_an_ok_without_limits_is_a_whole_permission():
    heading = "You may return to work after 2 weeks without restrictions:"
    assert lines_of(f"{heading}\n• Take your pills with food.")[1:] == [
        "Take your pills with food."
    ]


@pytest.mark.parametrize(
    "heading",
    [
        "You may shower if:",
        "You may drive when:",
        "You may shower as long as:",
        "You may shower with:",
    ],
)
@pytest.mark.parametrize("row", ["Your wound is dry", "You have no fever"])
def test_a_condition_stays_with_what_it_allows(heading: str, row: str):
    assert lines_of(f"{heading}\n• {row}") == [f"{heading} {row}"]


def test_a_dont_stands_alone_below_a_finished_heading_with_a_no_in_it():
    heading = "You may drive once you no longer take pain pills:"
    assert lines_of(f"{heading}\n• Do not soak.") == [heading, "Do not soak."]


@pytest.mark.parametrize("allows", ["After 2 weeks you may:", "OK after 2 weeks:"])
def test_a_heading_that_names_nothing_keeps_all_that_is_below_it(allows: str):
    assert lines_of(f"{allows}\n• Eat soft foods") == [f"{allows} Eat soft foods"]


def test_a_dont_keeps_how_long_it_lasts():
    lasts = "You may be drowsy for 24 hours:"
    assert lines_of(f"{lasts}\n• Do not drive.") == [f"{lasts} Do not drive."]


@pytest.mark.parametrize("row", ["Golf", "Drive"])
@pytest.mark.parametrize("bullet", ["", "• "])
def test_a_permission_without_a_colon_is_asked_about_all_the_same(bullet: str, row: str):
    allows = "You may shower after 2 days"
    sheet = f"{allows}\n{bullet}{row}"
    assert lines_of(sheet) == [f"{allows}: {row}"]
    assert Kind.mixed_sides in asks_about(sheet)


@pytest.mark.parametrize("colon", ["", ":"])
def test_a_symptom_that_lost_its_call_is_asked_about(colon: str):
    sheet = f"You may shower after 2 days{colon}\n• Chest pain\n• Trouble breathing"
    assert {"Chest pain", "Trouble breathing"} <= set(lines_of(sheet))
    assert Kind.lost_words in asks_about(sheet)


def test_what_to_expect_is_not_asked_about():
    sheet = "You may shower after 2 days:\n• You may have some swelling."
    assert Kind.lost_words not in asks_about(sheet)
