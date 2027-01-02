"""A row belongs to the row above it only if that can't change what the row says."""

from __future__ import annotations

import pytest

from core.checks.findings import Kind
from tests.pasted_sheets import guides_of_many_answers
from tests.test_sheet_tables import lines_of
from tests.test_tick_boxes import asks_about

FINISHED = [
    "Diet: soft foods for 2 days",
    "Shower: after 2 days",
    "Lifting: nothing over 10 pounds for 6 weeks",
    "Brace: wear it at night",
    "Follow-up: March 3 at 10 am",
]
# No rule can read each of these, and a row below it could still turn it around.
WITH_WORDS_OF_THEIR_OWN = [
    "Smoking: quit for 6 weeks",
    "Bandage: keep it on for 48 hours",
    "Sex: wait 6 weeks",
    "Stairs: one at a time until your visit",
]
LIMITS = [
    "OK after 2 weeks:",
    "After 2 weeks: OK",
    "After 2 weeks you may:",
    "Week 1:",
    "First 24 hours",
    "Exercises for 2 weeks:",
]
REASONS_TO_GET_HELP = [
    "Call 911 if you have chest pain.",
    "Go to the ER if you faint.",
    "If you have chest pain, call 911.",
]


@pytest.mark.parametrize("above", FINISHED + LIMITS)
@pytest.mark.parametrize("bullet", ["", "• "])
@pytest.mark.parametrize("row", REASONS_TO_GET_HELP)
def test_a_reason_to_get_help_never_waits(above: str, bullet: str, row: str):
    assert row in lines_of(f"{above}\n{bullet}{row}")


@pytest.mark.parametrize("above", WITH_WORDS_OF_THEIR_OWN)
@pytest.mark.parametrize("bullet", ["", "• "])
@pytest.mark.parametrize("row", ["Do not soak.", "No lifting for 6 weeks", *REASONS_TO_GET_HELP])
def test_donts_and_reasons_to_get_help_leave_a_label_its_own_words(
    above: str, bullet: str, row: str
):
    assert lines_of(f"{above}\n{bullet}{row}") == [above, row]


@pytest.mark.parametrize("above", WITH_WORDS_OF_THEIR_OWN)
def test_a_dont_set_further_in_stands_alone_too(above: str):
    assert lines_of(f"• {above}\n   ◦ Do not soak.") == [above, "Do not soak."]


def test_a_label_stays_in_the_guide_without_its_rows():
    sheet = "Smoking: quit for 6 weeks\n• Do not soak.\n• Golf"
    assert "Smoking: quit for 6 weeks" in lines_of(sheet)


@pytest.mark.parametrize("above", ["Bandage: keep it on for 48 hours", "Shower: after 2 days"])
def test_a_dont_that_points_back_to_its_label_is_a_line_and_asked_about(above: str):
    sheet = f"{above}\nDo not get it wet."
    assert lines_of(sheet) == [above, "Do not get it wet."]
    assert Kind.lost_words in asks_about(sheet)


@pytest.mark.parametrize(
    "heading", ["Work: OK with restrictions", "Stairs: OK with these precautions:"]
)
def test_an_ok_with_limits_stays_in_the_guide_without_its_rows(heading: str):
    assert heading in lines_of(f"{heading}\n• Do not drive.")


@pytest.mark.parametrize("above", FINISHED + LIMITS)
def test_no_model_can_make_a_reason_to_get_help_wait(above: str):
    help_row = REASONS_TO_GET_HELP[0]
    for guide in guides_of_many_answers(f"{above}\n{help_row}"):
        assert help_row in [line.text for line in guide.statements]


@pytest.mark.parametrize("above", ["Activity:", "Wound care:"])
def test_a_reason_to_get_help_leaves_a_list_with_an_unclear_heading(above: str):
    help_row = REASONS_TO_GET_HELP[0]
    assert lines_of(f"{above}\n• {help_row}\n• Golf") == [f"{above}\nGolf", help_row]


@pytest.mark.parametrize("above", FINISHED)
@pytest.mark.parametrize("row", ["Swimming: after 4 weeks", "Bandage: change every day"])
def test_rows_with_labels_of_their_own_stand_apart(above: str, row: str):
    sheet = f"{above}\n{row}"
    assert lines_of(sheet) == [above, row]
    assert Kind.lost_words not in asks_about(sheet)


@pytest.mark.parametrize("allows", ["Activity: OK after 2 weeks", "You may shower after 2 days:"])
def test_each_activity_keeps_its_own_time(allows: str):
    row = "Swimming: after 4 weeks"
    assert lines_of(f"{allows}\n• {row}") == [allows, row]


@pytest.mark.parametrize("above", ["Shower: after 2 days", "Bandage: change every day"])
@pytest.mark.parametrize("bullet", ["", "• "])
def test_a_bare_activity_below_finished_advice_is_asked_about(above: str, bullet: str):
    sheet = f"{above}\n{bullet}Golf"
    assert lines_of(sheet) == [above, "Golf"]
    assert Kind.lost_words in asks_about(sheet)


@pytest.mark.parametrize(
    "allows",
    ["You may return to normal activities", "Driving: Yes", "Activity: OK, no restrictions"],
)
@pytest.mark.parametrize("title", ["", "After your surgery\n\n"])
def test_a_symptom_below_a_permission_without_a_time_is_asked_about(allows: str, title: str):
    assert Kind.lost_words in asks_about(f"{title}{allows}\n• Chest pain")


def test_a_step_below_a_permission_without_a_time_is_not_asked_about():
    asked = asks_about("You may return to normal activities\n• Take your pills with food.")
    assert Kind.lost_words not in asked


def test_a_dont_stands_alone_below_a_full_sentence():
    sheet = "You may shower after 2 days.\n• Do not soak.\n• Golf"
    assert "Do not soak." in lines_of(sheet)


@pytest.mark.parametrize("row", ["Golf", "Lift heavy things", "Light housework"])
def test_an_activity_below_a_full_sentence_is_asked_about(row: str):
    asked = asks_about(f"You may shower after 2 days.\n• {row}")
    assert {Kind.mixed_sides, Kind.lost_words} & set(asked)


@pytest.mark.parametrize("row", ["Pat the cut dry.", "Sit in the back seat of the car."])
def test_a_step_below_a_full_sentence_is_not_asked_about(row: str):
    asked = asks_about(f"You may shower after 2 days.\n• {row}")
    assert not {Kind.mixed_sides, Kind.lost_words} & set(asked)


@pytest.mark.parametrize(
    ("above", "row"),
    [
        ("Call us if:", "You have a fever of 101 F"),
        ("Week 1:", "Eat soft foods"),
        ("Week 1:", "Diet: soft foods"),
        ("Activity: Week 1", "Walk 10 minutes a day"),
        ("If you have a drain:", "Call us if it falls out."),
        ("Drain:", "Call us if it falls out."),
        ("You may shower if:", "Your wound is dry"),
    ],
)
def test_what_belongs_together_stays_together(above: str, row: str):
    [line] = lines_of(f"{above}\n• {row}")
    assert above.rstrip(":") in line and row in line


def test_a_call_that_heads_other_rows_is_never_lost():
    sheet = "Week 1:\nCall 911 for chest pain\nGolf"
    assert any("Call 911 for chest pain" in line for line in lines_of(sheet))


def test_the_title_of_a_sheet_is_no_advice():
    sheet = "Discharge Instructions: Total Hip Replacement\n• Golf"
    assert "Discharge Instructions: Total Hip Replacement" not in lines_of(sheet)


@pytest.mark.parametrize(
    "row",
    [
        "Every 6 hours",
        "With food",
        "It can make you sleepy.",
        "2 pills every 6 hours",
        "500mg twice a day",
        "No more than 4 times a day",
    ],
)
def test_the_rest_of_a_rule_stays_with_it(row: str):
    above = "Pain: take Tylenol for 3 days"
    assert lines_of(f"{above}\n• {row}") == [f"{above}: {row}"]


@pytest.mark.parametrize("row", ["Twice a day", "Up to 4 pills a day", "Broth"])
def test_a_detail_set_further_in_stays_with_its_bullet(row: str):
    above = "Medicine: antibiotics"
    assert lines_of(f"• {above}\n   ◦ {row}") == [f"{above}: {row}"]


@pytest.mark.parametrize("row", ["2 pills every 6 hours\nGolf", "Twice a day:\n• Golf\n• Rest"])
def test_a_dose_above_rows_of_its_own_stays_in_the_guide(row: str):
    dose = row.partition("\n")[0]
    assert any(dose in line for line in lines_of(f"Ice: 20 minutes\n{row}"))


@pytest.mark.parametrize("row", ["3 meals a day", "8 glasses of water a day"])
def test_an_amount_of_something_else_is_no_rest(row: str):
    above = "Pain: take Tylenol for 3 days"
    assert lines_of(f"{above}\n• {row}") == [above, row]


def test_the_rest_of_another_rule_stays_out():
    sheet = "Diet: soft foods for 2 days\nTake your pills with food.\nEvery 6 hours"
    assert not any("Diet" in line and "6 hours" in line for line in lines_of(sheet))


def test_a_reason_to_get_help_set_further_in_never_waits():
    sheet = "• Shower: after 2 days\n   ◦ Call 911 if you have chest pain."
    assert "Call 911 if you have chest pain." in lines_of(sheet)
