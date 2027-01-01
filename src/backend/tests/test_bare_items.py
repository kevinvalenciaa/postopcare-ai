"""Finding lines that only name items of the table that they were written in place of."""

from __future__ import annotations

import pytest

from core.avoid_rule import is_avoid_line
from core.review.bare_items import bare_items_in, leaves_a_row_open
from core.review.list_readings import readings_of_bare_items
from core.review.written_out import lines_written
from core.sides import Side
from tests.test_listed_items import UNKNOWN

TABLE = """Activity\tYes\tNo
Chew gum\t\t✓
Fish oil\t✓\t
Mop floors\t\t✓
Walk\t✓\t
Go to work\t\t✓
Rest often\t✓\t
Lifting more than 10 lb\t\t✓
Cross your legs\t\t✓
Sit for 3 hours\t\t✓
Drive\t\t✓"""
MEDICINES = """Medicine\tHow to take it
Ibuprofen\t600 mg every 6 hours
Tylenol\tMorning and night
Oxycodone\tAsk your surgeon"""


def bare_items(line: str, table: str = TABLE) -> tuple[str, ...]:
    return bare_items_in(line, [table])


@pytest.mark.parametrize(
    ("line", "items"),
    [
        ("Chew gum", ("Chew gum",)),
        ("Chewing gum.", ("Chewing gum",)),
        ("Going to work", ("Going to work",)),
        ("Chew gum, fish oil, mop floors", ("Chew gum", "fish oil", "mop floors")),
        ("Chew gum and mop the floors", ("Chew gum", "mop the floors")),
        ("• Chew gum\n• Fish oil", ("Chew gum", "Fish oil")),
        ("1. Chew gum\n2. Fish oil", ("Chew gum", "Fish oil")),
        ("Chew gum Fish oil", ("Chew gum", "Fish oil")),
        ("Rest often, chew gum", ("Rest often", "chew gum")),
        ("Lifting more than 10 lb", ("Lifting more than 10 lb",)),
        ("Sit for 3 hours", ("Sit for 3 hours",)),
        ("Chew gum, sit for 3 hours", ("Chew gum", "sit for 3 hours")),
        ("Crossing your legs", ("Crossing your legs",)),
        ("Chew gum, crossing your legs", ("Chew gum", "crossing your legs")),
        ("Driving a car", ("Driving a car",)),
        ("Drive, drink water", ("Drive", "drink water")),
    ],
)
def test_line_made_only_of_items_says_nothing_about_them(line: str, items: tuple[str, ...]):
    assert bare_items(line) == items


@pytest.mark.parametrize(
    "line",
    [
        "You may chew gum.",
        "Do not chew gum.",
        "Chewing gum is OK.",
        "Chew gum: OK after 2 weeks",
        "No gum",
        "Do not:\nChew gum\nMop floors",
        "Chew gum later",
        "✓ Chew gum",
        "Chew gum\t\t✓",
        "Rest often.",
        "Cook",
    ],
)
def test_line_that_says_more_than_the_items_is_no_bare_line(line: str):
    assert bare_items(line) == ()


@pytest.mark.parametrize(
    "line",
    [
        "Ibuprofen 600 mg every 6 hours",
        "Tylenol: morning and night",
        "Tylenol Morning and night",
        "Oxycodone: ask your surgeon",
        "Oxycodone, ask your surgeon",
    ],
)
def test_medicine_with_how_to_take_it_is_no_bare_line(line: str):
    assert bare_items(line, MEDICINES) == ()


def with_an_item(item: str) -> str:
    """A table that has it, below "Yes" or "No"."""
    return f"Activity\tYes\tNo\n{item}\t✓\t"


@pytest.mark.parametrize(
    "instruction",
    [
        "Keep your cut dry.",
        "Keep the bandage clean and dry.",
        "Keep your splint dry for 7 days.",
        "Keep your follow-up visits.",
        "Wash your hands.",
        "Wash your hands before and after you touch your cut.",
        "Get plenty of rest.",
        "Rest often and keep your cut dry.",
    ],
)
def test_instruction_that_is_never_a_dont_is_no_bare_line(instruction: str):
    assert bare_items(instruction, with_an_item(instruction)) == ()


@pytest.mark.parametrize(
    "instruction",
    [
        "Take a bath.",
        "Take short walks.",
        "Eat solid food.",
        "Eat soft foods.",
        "Lift your baby.",
        "Keep a pillow under your knee.",
        "Keep your knee bent.",
        "Keep your cut dry, take a bath.",
        "Wash your hands and take a bath.",
        "Wash your hands before lunch and take a bath.",
    ],
)
def test_instruction_that_may_be_a_dont_is_a_bare_line(instruction: str):
    assert bare_items(instruction, with_an_item(instruction).replace(", ", "\t✓\t\n"))


@pytest.mark.parametrize("item", ["Take short walks", "Please take short walks"])
def test_please_settles_that_patients_should_do_it(item: str):
    assert bare_items("Please take short walks.", with_an_item(item)) == ()


def test_item_of_an_unclear_list_counts_too():
    assert bare_items("Swimming", "Common mistakes:\nSwimming") == ("Swimming",)


@pytest.mark.parametrize("names", UNKNOWN, ids=" and ".join)
def test_items_that_no_rule_knows_are_found_in_a_row_and_alone(names: tuple[str, str]):
    table = "Activity\tYes\tNo\n" + "".join(f"{name}\t\t✓\n" for name in names)
    assert bare_items(", ".join(names), table)
    assert all(bare_items(name, table) for name in names)


def readings(line: str) -> dict[Side, str]:
    return dict(readings_of_bare_items(line, bare_items(line)))


def test_items_can_be_ok_or_what_not_to_do():
    assert readings("Chew gum, fish oil, mop floors") == {
        Side.do: "These are OK:\nChew gum, fish oil, mop floors",
        Side.dont: "Avoid these:\nChew gum, fish oil, mop floors",
    }


def test_marks_of_a_copied_list_go():
    donts = readings("1. Chew gum.\n2. Mop floors.")[Side.dont]
    assert donts == "Avoid these:\nChew gum\nMop floors"


@pytest.mark.parametrize("line", ["Chew gum", "Going to work", "Chew gum\nFish oil"])
def test_only_the_donts_go_under_avoid(line: str):
    assert {side for side, text in readings(line).items() if is_avoid_line(text)} == {Side.dont}


@pytest.mark.parametrize("side", list(Side))
def test_line_says_whether_the_items_are_ok_once_a_button_is_used(side: Side):
    assert bare_items(readings("Chew gum, fish oil")[side]) == ()


def test_limit_on_a_dont_cannot_be_ok():
    assert set(readings("Lifting more than 10 lb, chew gum")) == {Side.dont}


@pytest.mark.parametrize("item", ["Reduce salt", "Stairs with help", "Sore gums", "Stop aspirin"])
def test_item_that_could_be_turned_around_leaves_no_button(item: str):
    assert readings_of_bare_items(item, [item]) == ()


def test_rows_that_each_say_ok_are_lines():
    rows = ["Walking: OK", "Driving: OK after 2 weeks", "Swimming: allowed after 6 weeks"]
    assert lines_written("\n".join(rows)) == rows


@pytest.mark.parametrize(
    "lines",
    [
        ("Walk: OK", "Do not drive."),
        ("Do not drive.", "Walk: OK"),
        ("Walking: OK", "Driving: OK after 2 weeks", "Do not swim."),
        ("Walking: OK", "You may cook."),
        ("Walking: OK", "Please take short walks."),
        ("Walking: OK", "Keep your cut dry.", "Do not swim."),
        ("• Walking: OK", "• Keep the bandage clean and dry"),
        ("1. Wash your hands often.", "2. Walking: OK"),
        ("Walking: OK", "Do not:\nDrive\nSwim"),
        ("Walking: OK", "Call us if you have a fever."),
        ("Walking: Yes", "Driving: allowed after 6 weeks", "Do not swim."),
        ("Cook: Yes", "Showering: OK\n- after 2 days", "Do not swim."),
        ("Cook: Yes", "Showering: Yes\n- time: 10 minutes", "Do not swim."),
        ("Walk: OK", "not allowed:\ndrive\nswim"),
        ("Walking: OK", "Driving: OK once you feel well"),
        ("Walk: OK", "Drive: not OK"),
        ("Walk: OK", "Drive: not OK yet"),
        ("Drive: not allowed", "Walk: OK"),
        ("Walk: OK", "Drive: not OK", "Swim: not safe for 2 weeks"),
        ("Drive: not OK", "Swim: not OK"),
    ],
)
def test_row_that_says_ok_is_no_heading_of_a_row_that_speaks_for_itself(lines: tuple[str, ...]):
    assert lines_written("\n".join(lines)) == list(lines)


@pytest.mark.parametrize(
    "rows",
    [
        "Walking: OK\nDriving: No",
        "Walking: OK\nDriving: 2 weeks",
        "At home: OK\nDriving\nSwimming",
        "Cook: Yes\nWalk: OK\nDrive",
        "Cook: Yes\n\nWalk: OK\nDrive",
        "Please cook.\nWalk: OK\nDrive",
        "Kneel\nWalking: OK\nDo not swim.",
        "Walking: OK\nKneel\nDo not swim.",
        "Walking: OK\nKneel: OK?",
        "Walking: OK\nKneel: OK not",
        "Walking: OK\nKneel: fine later",
        "Walking: OK\nKneel: OK, but later",
        "Cook: Yes\nCalls: OK\n- drive",
        "Drive: not OK\nSwim",
        "Walk: OK\nAt home: not OK",
    ],
)
def test_rows_stay_together_if_one_does_not_say_ok(rows: str):
    assert lines_written(rows) == [rows]


LIMITED = [
    "Showering: OK\n- after 2 days\n- no soap on the cut",
    "Showering: OK\n- No soap on the cut\n- After 2 days",
    "- Showering: OK\n- after 2 days",
    "Eating: fine\nsoft foods only\nno nuts",
    "Driving: OK\n- not before day 14\n- do not drive on opioids",
    "Driving: OK\n- do not drive for 2 weeks",
    "Baths: OK\n- never take hot baths",
    "Walk: OK\n- do not take long walks",
]


@pytest.mark.parametrize(
    "rows",
    [
        *LIMITED,
        "Lifting: OK\n- do not lift more than 10 lb",
        "At home: OK\n- Driving\n- no swimming",
    ],
)
def test_row_that_says_ok_keeps_the_rows_that_limit_it(rows: str):
    assert lines_written(rows) == [rows]


@pytest.mark.parametrize(
    "dont", ["do not take aspirin", "do not take Eliquis", "- do not drive", "2. Never drive"]
)
def test_dont_about_something_else_is_a_line_of_its_own(dont: str):
    assert lines_written(f"Walk: Yes\n{dont}") == ["Walk: Yes", dont]


def test_reason_to_get_help_is_a_line_of_its_own():
    rows = "Shower: Yes\n- call us if it bleeds\n- no soap"
    assert lines_written(rows) == ["Shower: Yes\n- no soap", "- call us if it bleeds"]


@pytest.mark.parametrize("between", ["\n", "\n\n"])
def test_an_item_is_a_line_of_its_own_below_a_whole_dont(between: str):
    dont = "Do not mop floors or take fish oil."
    assert lines_written(f"{dont}{between}Chew gum") == [dont, "Chew gum"]


def test_an_item_stays_with_a_dont_that_may_go_on():
    rows = "Do not mop floors,\nchew gum"
    assert lines_written(rows) == [rows]


def test_empty_row_does_not_cut_off_a_limit():
    assert lines_written("Showering: OK\n\n- after 2 days") == ["Showering: OK\n- after 2 days"]


@pytest.mark.parametrize(
    "rows",
    [
        "Walk: OK\nDrive",
        "Walk: OK\n- Drive",
        "Walk: OK\ndrive",
        "Walk: OK\n- Do not drive.",
        "Walk: OK\nDo not drive.",
        "Swim: OK\nDrive",
        "Walk: OK\n- Swim",
        "At home:\n- Walk: OK\n- Drive",
        "Later\n- Walk: OK\n- Drive",
        "Drive\nWalk: OK",
        "Walk: OK\nFish oil: OK?",
        "At home: OK\nDrive\nDo not swim.",
        "1. Walking outside: Yes\n2. Drive",
        "1. Walking outside: fine with help\n2. Drive",
        "Walking outside: OK\n- drive",
        "1. Dog: Yes\n2. Drive",
        "Calls: OK\nDrive",
        "Showering with a chair: OK\nDrive",
        "Cooking dinner: OK\nDrive",
        "At home: OK\nSwim: OK?",
        "After 2 weeks: OK\nSwim: OK?",
        "After 2 weeks: OK\nSwim: fine later",
    ],
)
def test_ok_for_one_item_leaves_the_others_open(rows: str):
    assert leaves_a_row_open(rows, [TABLE])


@pytest.mark.parametrize(
    "rows",
    [
        *LIMITED,
        "Walk: OK",
        "Walk: OK\nFish oil: OK after 2 weeks\nYou may cook.",
        "At home: OK\nDrive\nWalk",
        "At home: OK\n- Drive\n- no swimming",
        "After 2 weeks: OK\nDrive\nSwim",
        "Do not:\nDrive\nSwim",
        "At home:\n- Walk: OK\n- Fish oil: OK after 2 weeks",
        "Walking: OK\nKeep your cut dry.",
    ],
)
def test_line_that_reads_in_one_way_leaves_no_row_open(rows: str):
    assert not leaves_a_row_open(rows, [TABLE])


def test_item_that_only_the_table_names_is_no_heading():
    assert leaves_a_row_open("Tummy time: OK\nDrive", [with_an_item("Tummy time")])


def test_place_that_the_table_names_is_no_heading():
    assert leaves_a_row_open("At work: OK\nDrive", [with_an_item("Go to work")])


def test_item_made_only_of_common_words_is_found():
    assert bare_items("Using a car", with_an_item("Use your car")) == ("Using a car",)
