"""Finding the items of a table or a list, and those that are in no line any more."""

from __future__ import annotations

from typing import Optional

import pytest

from core.avoid_rule import is_avoid_line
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
        ("DO DON'T\nAfter 2 weeks Drive", ("Drive",)),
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


@pytest.mark.parametrize(
    "when",
    [
        "Not for 2 weeks",
        "OK after 2 weeks",
        "Not until you feel ready",
        "Allowed after week 2",
        "Avoid for 2 weeks",
        "Okay from day 3",
        "Not allowed for 2 weeks",
        "Do not do this for 2 weeks",
        "Yes, after 2 weeks",
        "No, not for 2 weeks",
        "Wait 2 weeks",
    ],
)
def test_answer_with_a_time_belongs_to_the_item_in_its_row(when: str):
    table = f"Activity\tWhen\nWalking\tToday\nDriving\t{when}"
    assert items_of(table) == ("Walking", f"Driving: {when}")


def test_two_answers_with_a_time_belong_to_the_item_in_their_row():
    row = "Driving\tNot for 2 weeks\tOK after 4 weeks"
    assert items_of(row) == ("Driving: Not for 2 weeks: OK after 4 weeks",)


def test_answer_with_a_time_belongs_to_no_item_of_another_row():
    table = "Walk\tRest\nNot for 2 weeks\tDrive"
    assert items_of(table) == ("Walk", "Rest", "Drive")


def test_answer_without_a_time_is_no_item():
    table = "Activity\tOK?\nWalking\tOK\nDriving\tNot yet"
    assert items_of(table) == ("Walking", "Driving")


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


@pytest.mark.parametrize("answer", ["Not", "Avoid", "Wait", "No, not", "Not allowed"])
def test_line_can_put_an_answer_with_a_time_in_other_words(answer: str):
    item = f"Driving: {answer} for 2 weeks"
    assert not lost(item, "Do not drive for 2 weeks.")
    assert lost(item, "Do not drive.")


def test_answer_with_a_time_but_no_item_keeps_all_its_words():
    assert lost("Wait 2 weeks", "You may shower after 2 weeks.")


@pytest.mark.parametrize("item", ["Get up", "Go out", "Up and about", "All day", "Rest: All day"])
def test_item_of_common_words_can_be_in_no_line(item: str):
    assert lost(item, "You may walk.", "Rest often.")


@pytest.mark.parametrize(
    ("item", "line"),
    [
        ("Get up", "You may get up."),
        ("Go out", "Do not go out."),
        ("Up and about", "It is OK to be up and about."),
        ("Rest: All day", "Rest all day."),
    ],
)
def test_line_has_an_item_of_common_words(item: str, line: str):
    assert not lost(item, line)


@pytest.mark.parametrize("heading", ["Can I do it?", "How long for", "When can I", "Can we?"])
def test_question_above_a_column_needs_no_line(heading: str):
    assert not lost(heading, "You may walk.")


def test_question_about_an_activity_needs_a_line():
    assert lost("Can I drive?", "You may walk.")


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
    text = f"You may walk.\n{heading}\nDrive\nSwim\n\nCall us if you fall."
    a_list = f"{heading}\nDrive\nSwim"
    assert lines_written(text) == ["You may walk.", a_list, "Call us if you fall."]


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


# Two rows below "Do not". No list in the code knows both activities, foods or medicines.
UNKNOWN = [
    ("Chew gum", "Cook"),
    ("Vitamin E", "Fish oil"),
    ("Fold laundry", "Take out the trash"),
    ("Tight jeans", "Sit in a chair"),
    ("Hair dye", "Push a cart"),
    ("Turmeric", "Ginkgo"),
    ("Ginseng", "Echinacea"),
    ("St. John's wort", "Melatonin"),
    ("Zinc", "Magnesium"),
    ("Diphenhydramine", "Pseudoephedrine"),
    ("Garlic capsules", "Licorice"),
    ("Grapefruit", "Pickles"),
    ("Sushi", "Raw oysters"),
    ("Blue cheese", "Salsa"),
    ("Kombucha", "Curry"),
    ("Knit scarves", "Sew"),
    ("Iron shirts", "Hang curtains"),
    ("Mop", "Dust shelves"),
    ("Chop wood", "Stack boxes"),
    ("Wrestle the dog", "Clean the litter box"),
    ("Blow up balloons", "Whistle"),
    ("Trombone", "Drums"),
    ("Karaoke", "Rock concerts"),
    ("Roller coasters", "Escalators"),
    ("Rowing", "Archery"),
    ("Paintball", "Hula hoops"),
    ("Tattoos", "Tanning beds"),
    ("Open jars", "Shuffle cards"),
]
WAYS_TO_COPY = {
    "without a tab": "{}\n{}",
    "with the tab of the first row": "\t{}\n{}",
    "with both tabs": "\t{}\n\t{}",
    "with empty cells behind them": "{}\t\n{}\t",
    "with the row above": "Walk\tDrive\n{}\n{}",
    "with an empty row between them": "{}\n\n{}",
    "with bullets": "• {}\n• {}",
    "with ticks for bullets": "✓ {}\n✓ {}",
}
AROUND_THE_COPY = [
    "{}",
    "{}\nYou may walk.\nDo not drive.",
    "{}\n\nYou may walk.\nDo not drive.",
    "You may walk.\nDo not drive.\n{}",
    "You may walk.\n{}\nDo not drive.",
    "Do not drive.\n\n{}",
    "Do not:\nDrive\n\n{}",
    "Do not:\n\n{}",
]


@pytest.mark.parametrize("around", AROUND_THE_COPY)
@pytest.mark.parametrize("way", WAYS_TO_COPY.values(), ids=WAYS_TO_COPY)
def test_copied_dont_never_becomes_a_do(way: str, around: str):
    turned_around = [
        line
        for names in UNKNOWN
        for line in lines_written(around.format(way.format(*names)))
        if any(name in line for name in names) and not _is_a_dont_or_asked_about(line)
    ]
    assert turned_around == []


def _is_a_dont_or_asked_about(line: str) -> bool:
    return is_avoid_line(line) or what_is_mixed(line, ActionLevel.none) is not None


@pytest.mark.parametrize("row", ["Wear tight clothes", "Eat fruit with seeds", "Put your feet up"])
def test_row_that_does_not_say_whether_it_is_ok_stays_with_the_others(row: str):
    assert lines_written(f"Do not drive\n{row}") == [f"Do not drive\n{row}"]


@pytest.mark.parametrize(
    "row", ["You may walk.", "It’s OK to walk.", "Walking is fine.", "No driving", "Call us first."]
)
def test_row_that_says_whether_it_is_ok_is_a_line(row: str):
    text = f"{row}\nDo not:\nCook\n\nYou can use stairs."
    assert lines_written(text) == [row, "Do not:\nCook", "You can use stairs."]


def test_heading_keeps_its_items_below_an_empty_row():
    text = "Call us if you have:\n\nFever\nChills"
    assert lines_written(text) == [text]


def test_empty_cell_is_named():
    assert lines_written("\tChew gum\nCook\t") == ["(empty)\tChew gum\nCook\t(empty)"]


def test_empty_cell_is_no_item():
    assert items_of("(empty)\tDriving\nSwimming\t(empty)") == ("Driving", "Swimming")


INDENTED = [
    "Do not:\n\tDrive\n\tSwim",
    "Do not:\n\tChew gum\n\tCook",
    "Call us if you have:\n\tFever\n\tChills",
    "Medicines:\n\tTylenol, 1 pill every 6 hours",
]


@pytest.mark.parametrize("text", INDENTED)
def test_tab_below_a_heading_is_no_empty_cell(text: str):
    assert lines_written(text) == [text.replace("\t", "")]


@pytest.mark.parametrize("text", [*INDENTED, "You may walk.\t\nDo not drive."])
def test_tab_at_the_end_of_a_row_makes_no_table(text: str):
    assert not is_a_table(text)
