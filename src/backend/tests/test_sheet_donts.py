"""A don't of a pasted sheet keeps its mark or its heading, so that no patient reads it as advice."""

from __future__ import annotations

import pytest

from core.avoid_rule import is_avoid_line
from tests.test_sheet_introductions import lines_from
from tests.test_sheet_tables import lines_of

WORD_TICKS = ["ü", "þ", "\uf0fc", "\uf0fe"]
WORD_CROSSES = ["û", "ý", "\uf0fb", "\uf0fd"]
WORD_BULLETS = ["o", "§", "Ø", "·", "\uf0b7", "\uf0a7", "\uf0d8"]
in_both_spacings = pytest.mark.parametrize("space", [" ", "\t"], ids=["space", "tab"])


# Rows after an empty line


def test_items_after_an_empty_line_stay_under_do_not():
    sheet = "Do not:\nDrive\nLift\n\nSwimming\nKneeling"
    items = ["Drive", "Lift", "Swimming", "Kneeling"]
    lines = lines_from(sheet, *(["Do not:", item] for item in items))
    assert lines == [f"Do not: {item}" for item in items]


@pytest.mark.parametrize("mark", ["", "• ", "- ", "1. ", "✗ ", "❌️ ", "o\t", "§ ", "Ø\t", "û\t"])
@pytest.mark.parametrize(
    "heading", ["Do not:", "DON'T", "✗ NO", "NOT OK", "Never", "Avoid", "Things to avoid", "✗"]
)
def test_no_item_of_a_list_with_an_empty_line_is_shown_as_advice(heading: str, mark: str):
    items = ["Drive", "Swim in a pool", "", "Soak in a tub", "Kneel"]
    lines = lines_of("\n".join([heading, *(item and mark + item for item in items)]))
    assert all(map(is_avoid_line, lines))


def test_a_list_with_an_empty_line_stays_whole_when_the_model_forgets_it():
    [line] = lines_of("Do not:\nDrive\nLift\n\nSwimming\nKneeling")
    assert line == "Do not:\nDrive\nLift\nSwimming\nKneeling"
    assert is_avoid_line(line)


@pytest.mark.parametrize("indent", ["", "    "])
def test_nested_items_after_an_empty_line_stay_under_do_not(indent: str):
    sheet = f"• Do not:\n{indent}- Drive\n\n{indent}- Swim\n{indent}- Kneel"
    lines = lines_of(sheet)
    assert all(map(is_avoid_line, lines)) and "Swim" in "\n".join(lines)


@pytest.mark.parametrize("bullet", ["    - ", "- "])
def test_parts_of_a_dont_are_donts_too(bullet: str):
    lines = lines_of(f"Do not:\n• Lift\n{bullet}Children\n{bullet}Groceries")
    assert lines == ["Do not: Lift: Children", "Do not: Lift: Groceries"]
    assert all(map(is_avoid_line, lines))


@pytest.mark.parametrize(
    "after", ["Wound care\nKeep it dry", "WALKING\nTwice a day", "Oakwood Surgical Center"]
)
def test_a_heading_after_an_empty_line_ends_the_list(after: str):
    lines = lines_of(f"Do not:\nDrive\nLift\n\n{after}")
    assert lines[0] == "Do not:\nDrive\nLift"


def test_an_empty_line_below_do_not_do_any_of_these_keeps_the_list():
    sheet = "Do not do any of these:\n\n• Drive\n• Swim"
    assert lines_of(sheet) == ["Do not do any of these: Drive", "Do not do any of these: Swim"]


def test_an_empty_line_in_a_table_without_tabs_does_not_end_it():
    sheet = "DO DON'T\nWalk Drive\n\nUse a walker Climb ladders"
    assert lines_of(sheet) == ["DO\nDON'T\nWalk Drive\nUse a walker Climb ladders"]


def test_a_row_after_an_empty_line_that_lost_its_tab_does_not_end_the_table():
    sheet = "DO\tDON'T\nWalk\tDrive\n\nUse a walker Climb ladders\nShower\tSwim"
    assert lines_of(sheet) == [
        "DO\nDON'T\nWalk Drive\nUse a walker Climb ladders",
        "DO: Shower",
        "DON'T: Swim",
    ]


def test_a_phone_number_after_a_table_is_not_one_of_its_rows():
    sheet = "DO\tDON'T\nWalk\tDrive\n\nDaytime phone:\t555-0100"
    assert lines_of(sheet)[-1] == "Daytime phone: 555-0100"


# A list in one row


def test_bullets_in_the_row_of_do_not_stay_under_it():
    assert lines_of("Do not: drive • swim") == ["Do not: drive", "Do not: swim"]


# The heading of what is allowed


@pytest.mark.parametrize("allowed", ["DO", "✓ YES", "✓"])
def test_a_list_of_donts_does_not_carry_the_heading_before_it(allowed: str):
    sheet = f"{allowed}\n• Walk\nDo not:\n• Drive"
    assert lines_from(sheet, [allowed, "Do not:", "Drive"])[-1] == "Do not: Drive"


def test_a_tick_above_items_with_marks_of_their_own_ends_the_donts():
    assert lines_of("Never\n• Drive\n✓\n✓ Walk") == ["Never: Drive", "Walk"]


# Word's marks


@in_both_spacings
@pytest.mark.parametrize("cross", WORD_CROSSES)
def test_a_cross_from_word_is_a_cross(cross: str, space: str):
    assert lines_of(f"OK to do:\n{cross}{space}Drive") == ["✗ Drive"]


@in_both_spacings
@pytest.mark.parametrize("tick", WORD_TICKS)
def test_a_tick_from_word_is_a_tick(tick: str, space: str):
    assert lines_of(f"Do not:\n✗ Drive\n{tick}{space}Walk") == ["Do not: ✗ Drive", "Walk"]


@in_both_spacings
@pytest.mark.parametrize("bullet", WORD_BULLETS)
def test_a_bullet_from_word_is_a_bullet(bullet: str, space: str):
    sheet = f"Do not:\n{bullet}{space}Drive\n{bullet}{space}Swim"
    assert lines_of(sheet) == ["Do not: Drive", "Do not: Swim"]


@in_both_spacings
def test_marks_from_word_show_the_columns_of_a_table(space: str):
    sheet = f"DO\tDON'T\nü{space}Walk\tû{space}Drive\nü{space}Shower\tû{space}Swim"
    assert lines_of(sheet) == ["Walk", "DON'T: ✗ Drive", "DO: Shower", "DON'T: ✗ Swim"]


@pytest.mark.parametrize("text", ["Señor Müller may drive.", "Ask for form 12 § 3.", "ünder 5 lb"])
def test_the_same_letters_inside_a_text_are_no_marks(text: str):
    assert lines_of(text) == [text]
