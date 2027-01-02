"""Rows below a "Do not:" that the rules have to read as its items, whatever their marks.

"Drive" alone in a line says the opposite of the sheet, so each of these has to raise a problem.
"""

from __future__ import annotations

import pytest

from core.checks import Kind
from tests.pasted_sheets import pasted, problems_in, sorted_guides
from tests.test_sheet_tables import lines_of

ITEMS = ("Climb a ladder.", "Ride a bike.")


def torn_from(sheet: str, *lines: str) -> str:
    """What the reviewer reads about rows that lost their "Do not:"."""
    guide = pasted(sheet, [{"topic": "other", "text": line} for line in lines])
    problems = [each for each in problems_in(guide) if each.kind is Kind.dropped_dont]
    return "\n".join(problem.message for problem in problems)


def is_always_asked_about(row: str, sheet: str) -> bool:
    """Whether some problem names a row, whatever the model answers."""
    return all(
        any(row in problem.message for problem in problems_in(guide))
        for guide in sorted_guides(sheet)
    )


@pytest.mark.parametrize("row", ["•\tDrive", "• Drive"])
def test_slogan_in_a_list_hides_no_item(row: str):
    fly = row.replace("Drive", "Fly")
    assert is_always_asked_about("Drive", f"Do not:\n{fly}\nGet well soon!\n{row}")


@pytest.mark.parametrize(
    "mark",
    ["•\t", "•\t\t", "\t•\t", "\t", "-\t", "o\t", "1.\t", "1\t", "a.\t", "(1)\t", "[ ]\t", "->\t"],
)
def test_tab_behind_a_mark_is_no_column(mark: str):
    first, second = (f"{mark}{item}" for item in ITEMS)
    sheet = f"Do not:\n{first}\n{second}"
    assert "Ride a bike." in torn_from(sheet, "Do not climb a ladder.", "Ride a bike.")


@pytest.mark.parametrize("heading", ["•\tDo not:", "\tDo not:", "1.\tDo not:"])
def test_tab_in_front_of_a_heading_makes_no_table(heading: str):
    sheet = f"{heading}\n• Climb a ladder.\n• Ride a bike."
    assert "Ride a bike." in torn_from(sheet, "Do not climb a ladder.", "Ride a bike.")


def test_marks_in_a_table_are_no_columns():
    sheet = "You may\tDo not\n•\tWalk\t•\tDrive\n•\tRest\t•\tSwim"
    assert "Swim" in torn_from(sheet, "Walk", "Do not drive.", "Rest", "Swim")


def test_number_in_a_column_of_its_own_is_no_mark():
    sheet = "Day\tDo not\n1\tDrive\n2\tSwim"
    assert "Swim" in torn_from(sheet, "Do not drive on day 1.", "Swim")


def test_heading_below_a_table_ends_it():
    sheet = "You may\tDo not\nWalk\tDrive\nYou may:\n•\tShower"
    assert torn_from(sheet, "Walk", "Do not drive.", "Shower") == ""


# Short rows with a full stop


@pytest.mark.parametrize("item", ["Ride a bike.", "Rub the scar.", "Drive."])
@pytest.mark.parametrize("mark", ["• ", "•\t", "1. "])
def test_short_item_with_a_full_stop_is_no_slogan(mark: str, item: str):
    sheet = f"Do not:\n{mark}Climb a ladder.\nGet well soon!\n{mark}{item}"
    assert is_always_asked_about(item, sheet)


def test_short_item_without_a_mark_is_no_slogan():
    sheet = "Do not:\nClimb a ladder.\nGet well soon!\nRide a bike."
    assert "Ride a bike." in torn_from(sheet, "Do not climb a ladder.", "Ride a bike.")


@pytest.mark.parametrize("slogan", ["Get well soon!", "Thank you.", "We care about you."])
def test_slogan_is_no_item_itself(slogan: str):
    sheet = f"Do not:\n• Climb a ladder.\n{slogan}\n• Ride a bike."
    lines = ("Do not climb a ladder.", slogan, "Do not ride a bike.")
    assert torn_from(sheet, *lines) == ""


def test_paragraph_below_a_list_is_no_item():
    sheet = "Do not:\nSwim.\nDrive.\nEat what you like. You may walk."
    lines = ("Do not swim.", "Do not drive.", "Eat what you like.", "You may walk.")
    assert "You may walk." not in torn_from(sheet, *lines)


def test_items_with_the_mark_of_their_heading_belong_to_it():
    sheet = "• Do not:\n• Climb a ladder.\n• Ride a bike."
    assert "Ride a bike." in torn_from(sheet, "Do not climb a ladder.", "Ride a bike.")


def test_next_item_with_the_mark_of_a_heading_ends_its_list():
    sheet = "1. Do not:\n- Climb a ladder.\n2. Pick up your pills."
    assert torn_from(sheet, "Do not climb a ladder.", "Pick up your pills.") == ""


# The don'ts that are whole beside one that is cut off


@pytest.mark.parametrize("above", ["You may shower after 2 days", "Rest at home for 2 days"])
def test_dont_in_small_letters_is_no_rest_of_a_finished_row(above: str):
    assert lines_of(f"{above}\nno lifting for 6 weeks") == [above, "no lifting for 6 weeks"]


def test_dont_in_small_letters_between_two_steps_is_a_line():
    rows = ["You may shower after 2 days", "no lifting for 6 weeks", "Rest at home."]
    assert lines_of("\n".join(rows)) == rows


def test_dont_in_small_letters_goes_on_from_an_unfinished_row():
    assert lines_of("You can eat\nno solid food") == ["You can eat no solid food"]


CUT_OFF = "Keep your cut dry. Do not smoke. Do not\ndrive for 2 weeks."


def messages(*lines: str) -> list[str]:
    guide = pasted(CUT_OFF, [{"topic": "other", "text": line} for line in lines])
    kinds = {Kind.lost_words, Kind.dropped_dont}
    return [problem.message for problem in problems_in(guide) if problem.kind in kinds]


def test_whole_dont_beside_a_cut_off_one_can_be_lost():
    lines = ("Keep your cut dry.", "Do not drive for 2 weeks.")
    assert messages(*lines) == ["“Do not smoke” from your sheet is in no line."]


def test_line_with_only_the_sentence_before_a_cut_off_dont_does_not_settle_it():
    [torn] = messages("Keep your cut dry. Drive for 2 weeks.", "Do not smoke.")
    assert "“drive for 2 weeks.” may belong to" in torn


def test_no_dont_of_the_row_is_lost_if_each_is_in_a_line():
    assert messages("Keep your cut dry.", "Do not smoke.", "Do not drive for 2 weeks.") == []
