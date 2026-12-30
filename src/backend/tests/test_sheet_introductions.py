"""A list item keeps the words that introduce it, whatever the model says.

"Do not:" followed by "lift more than 10 lb" must never become a line that allows lifting.
"""

from __future__ import annotations

import pytest

from core.sheets.assembly import assemble
from core.sheets.pieces import split_into_pieces
from core.sheets.reply import SortedLine, SortReply
from core.sheets.wording import introduction_of
from db.models import ActionLevel, Topic


def lines_from(
    sheet: str, *groups: list[str], left_out: tuple[str, ...] = ()
) -> list[str]:
    """The lines when the model groups pieces like this. Each piece is named by its text."""
    pieces = split_into_pieces(sheet)
    numbers = {piece.text: piece.number for piece in pieces}
    reply = SortReply(
        lines=[
            SortedLine(
                pieces=[numbers[text] for text in group],
                topic=Topic.other,
                action_level=ActionLevel.none,
            )
            for group in groups
        ],
        left_out=[numbers[text] for text in left_out],
    )
    return [line.text for line in assemble(pieces, reply).lines]


def lines_without_help(sheet: str) -> list[str]:
    """The lines when the model forgets every piece."""
    return lines_from(sheet)


@pytest.mark.parametrize(
    ("sheet", "lines"),
    [
        (
            "Do not:\n• lift more than 10 lb\n• drive",
            ["Do not: lift more than 10 lb", "Do not: drive"],
        ),
        ("DO NOT\n- Drive\n- Swim", ["DO NOT: Drive", "DO NOT: Swim"]),
        ("Avoid\n1. Driving\n2. Swimming", ["Avoid: Driving", "Avoid: Swimming"]),
        ("AVOID THE FOLLOWING:\n* Driving", ["AVOID THE FOLLOWING: Driving"]),
        ("Things to avoid\n• Driving", ["Things to avoid: Driving"]),
        ("Activity restrictions\n• Driving", ["Activity restrictions: Driving"]),
        (
            "You should not do any of these.\n• Drive",
            ["You should not do any of these: Drive"],
        ),
        ("Call 911 if\n• you can't breathe", ["Call 911 if: you can't breathe"]),
        ("Call 911 if you have:\n• chest pain", ["Call 911 if you have: chest pain"]),
        ("When to call us\n• Fever over 101", ["When to call us: Fever over 101"]),
        ("Normal after surgery\n• Bruising", ["Normal after surgery: Bruising"]),
        ("FIRST 24 HOURS\n• Rest", ["FIRST 24 HOURS: Rest"]),
        ("For 2 weeks:\n• Do not drive", ["For 2 weeks: Do not drive"]),
        ("Do not: • drive • swim", ["Do not: drive", "Do not: swim"]),
        ("Do not:\n\n• drive\n\n• swim", ["Do not: drive", "Do not: swim"]),
        ("Do not:\n•\ndrive\n•\nswim", ["Do not: drive", "Do not: swim"]),
    ],
)
def test_marked_item_keeps_its_introduction_without_the_models_help(
    sheet: str, lines: list[str]
):
    assert lines_without_help(sheet) == lines


@pytest.mark.parametrize(
    ("sheet", "lines"),
    [
        (
            "• Do not:\n   o drive\n   o swim\n• Walk every day",
            ["Do not: drive", "Do not: swim", "Walk every day"],
        ),
        (
            "• Do not:\no drive\no swim\n• Walk every day",
            ["Do not: drive", "Do not: swim", "Walk every day"],
        ),
        (
            "For 2 weeks\n• Do not:\n   - drive\n• Walk every day",
            ["For 2 weeks: Do not: drive", "For 2 weeks: Walk every day"],
        ),
        (
            "Things to avoid for 2 weeks:\n• Exercise\n   - running",
            ["Things to avoid for 2 weeks: Exercise: running"],
        ),
        ("• Limit activity\n   - Stairs", ["Limit activity: Stairs"]),
        ("ACTIVITY RESTRICTIONS\nDo not:\n• drive", ["Do not: drive"]),
        ("When to call us\nCall 911 if:\n• chest pain", ["Call 911 if: chest pain"]),
    ],
)
def test_nested_item_keeps_every_introduction_it_needs(sheet: str, lines: list[str]):
    assert lines_without_help(sheet) == lines


@pytest.mark.parametrize(
    ("sheet", "lines"),
    [
        (
            "Do not:\n• drive\nYou may shower after 2 days.",
            ["Do not: drive", "You may shower after 2 days."],
        ),
        (
            "Do not:\n• drive\n\nWOUND CARE\n• Keep the cuts dry",
            ["Do not: drive", "Keep the cuts dry"],
        ),
        ("Do not:\n• drive\nYou may:\n• walk", ["Do not: drive", "You may: walk"]),
        (
            "Avoid:\n• driving\nCall us if:\n• you have a fever",
            ["Avoid: driving", "Call us if: you have a fever"],
        ),
        (
            "Do not:\nDrive\nIf you feel dizzy, sit down.",
            ["Do not: Drive", "If you feel dizzy, sit down."],
        ),
    ],
)
def test_introduction_stops_where_its_list_ends(sheet: str, lines: list[str]):
    assert lines_without_help(sheet) == lines


def test_page_number_does_not_end_a_list():
    sheet = "Do not:\n• drive\nPage 1 of 2\n• lift more than 10 lb"
    assert lines_from(sheet, left_out=("Page 1 of 2",)) == [
        "Do not: drive",
        "Do not: lift more than 10 lb",
    ]


def test_sign_in_two_lists_keeps_both_introductions():
    sheet = (
        "Call 911 if you have:\nChest pain\n\nCall us if you have:\nFever\nChest pain"
    )
    assert lines_without_help(sheet) == [
        "Call 911 if you have: Chest pain",
        "Call us if you have:\nFever\nChest pain",
    ]


def test_dont_in_two_lists_keeps_both_introductions():
    sheet = (
        "WEEK 1\nDo not:\nLift over 10 pounds\n\nWEEK 2\nDo not:\nLift over 10 pounds"
    )
    assert lines_without_help(sheet) == [
        "WEEK 1: Do not: Lift over 10 pounds",
        "WEEK 2: Do not: Lift over 10 pounds",
    ]


PAGE_HEADER_IN_A_LIST = """Rest today.
LEE ORTHOPEDICS

Do not:
• drive
LEE ORTHOPEDICS
• swim"""


def test_page_header_does_not_end_a_list():
    lines = lines_from(PAGE_HEADER_IN_A_LIST, ["Do not:", "drive", "swim"])
    assert [line for line in lines if "Do not:" in line] == [
        "Do not: drive",
        "Do not: swim",
    ]


def test_list_with_a_page_header_stays_whole_without_the_models_help():
    sheet = PAGE_HEADER_IN_A_LIST.replace("LEE ORTHOPEDICS", "YOUR NEW KNEE")
    assert "Do not:\ndrive\nYOUR NEW KNEE\nswim" in lines_without_help(sheet)


def test_repeated_heading_can_end_a_list():
    week = "Do not:\n• lift\nYOUR DRAIN\n• Empty the bag daily\n"
    assert not any("Do not: Empty" in line for line in lines_without_help(week + week))


def test_item_that_says_dont_itself_needs_no_heading():
    assert lines_without_help("RESTRICTIONS\n• No driving") == ["No driving"]


def test_time_in_a_heading_stays_with_an_item_that_says_dont():
    sheet = "Restrictions for 2 weeks:\n• No driving"
    assert lines_without_help(sheet) == ["Restrictions for 2 weeks: No driving"]


def test_introduction_cannot_be_left_out():
    sheet = "Do not:\n• lift more than 10 lb"
    assert lines_from(sheet, ["lift more than 10 lb"], left_out=("Do not:",)) == [
        "Do not: lift more than 10 lb"
    ]


def test_items_of_one_list_are_separate_lines():
    sheet = "Do not:\n• drive\n• swim"
    assert lines_from(sheet, ["Do not:", "drive", "swim"]) == [
        "Do not: drive",
        "Do not: swim",
    ]


# Lists whose bullets were lost when the sheet was copied

BULLETS_LOST = "Do not:\nDrive\nLift more than 10 lb\nTake your pain medicine with food"


def test_list_without_bullets_ends_where_the_model_says():
    lines = lines_from(
        "Do not:\nDrive\nLift more than 10 lb\nYou may shower.",
        ["Do not:", "Drive"],
        ["Do not:", "Lift more than 10 lb"],
        ["You may shower."],
    )
    assert lines == ["Do not: Drive", "Do not: Lift more than 10 lb", "You may shower."]


def test_list_with_an_unclear_end_stays_as_it_is_on_the_sheet():
    lines = lines_from(
        BULLETS_LOST,
        ["Do not:", "Drive"],
        ["Do not:", "Lift more than 10 lb"],
        ["Take your pain medicine with food"],
    )
    assert lines == [BULLETS_LOST]


def test_list_without_bullets_stays_whole_without_the_models_help():
    assert lines_without_help("Do not:\nDrive\nLift more than 10 lb") == [
        "Do not:\nDrive\nLift more than 10 lb"
    ]


def test_paragraph_after_a_gap_is_not_part_of_the_list():
    sheet = "Do not:\nDrive\nSwim\n\nWalk every day."
    lines = lines_from(
        sheet, ["Do not:", "Drive"], ["Do not:", "Swim"], ["Walk every day."]
    )
    assert lines == ["Do not: Drive", "Do not: Swim", "Walk every day."]


def test_model_cannot_put_a_dont_before_a_paragraph_that_stands_apart():
    sheet = "Do not:\nDrive\n\nWalk every day."
    lines = lines_from(sheet, ["Do not:", "Drive"], ["Do not:", "Walk every day."])
    assert "Do not: Walk every day." not in lines


@pytest.mark.parametrize("signs", ["Fever\nPus", "• Fever\n• Pus", "\nFever\n\nPus"])
@pytest.mark.parametrize(
    "paragraph",
    [
        "If you have chest pain or trouble breathing, call 911.",
        "For chest pain or trouble breathing, go to the emergency room.",
        "Call 911 or go to the emergency room for any of these: chest pain or trouble breathing.",
    ],
)
def test_signs_do_not_move_under_911_with_the_paragraph_after_them(
    signs: str, paragraph: str
):
    opening = "When to call us"
    lines = lines_from(
        f"{opening}\n{signs}\n\n{paragraph}",
        [opening, "Fever"],
        [opening, "Pus"],
        [opening, paragraph],
    )
    assert lines == [f"{opening}: Fever", f"{opening}: Pus", paragraph]


@pytest.mark.parametrize("signs", ["Fever\nPus", "• Fever\n• Pus"])
def test_a_list_ends_at_an_empty_line_and_a_sentence_of_advice(signs: str):
    opening = "When to call us"
    advice = ["Keep the bandage dry.", "Ice your knee for 20 minutes"]
    lines = lines_from(
        f"{opening}\n{signs}\n\n{advice[0]}\n{advice[1]}",
        [opening, "Fever"],
        [opening, "Pus"],
        [opening, advice[0]],
        [opening, advice[1]],
    )
    assert lines == [f"{opening}: Fever", f"{opening}: Pus", *advice]


def test_a_dont_after_an_empty_line_stays_in_its_list():
    sheet = "Do not:\nDrive.\nSwim.\n\nTake a tub bath."
    lines = lines_from(
        sheet,
        ["Do not:", "Drive."],
        ["Do not:", "Swim."],
        ["Do not:", "Take a tub bath."],
    )
    assert lines == ["Do not: Drive.", "Do not: Swim.", "Do not: Take a tub bath."]


def test_any_of_these_after_an_empty_line_keeps_its_list():
    sheet = "When to call us\n• Fever\n• Pus\n\nIf you have any of these, call us."
    assert lines_without_help(sheet) == [
        "When to call us\nFever\nPus\nIf you have any of these, call us."
    ]


def test_model_cannot_put_a_dont_before_a_permission():
    sheet = "Do not:\n• drive\nYou may shower."
    assert "You may shower." in lines_from(
        sheet, ["Do not:", "drive"], ["Do not:", "You may shower."]
    )


# Headings and labels


@pytest.mark.parametrize(
    ("sheet", "line"),
    [
        ("DRIVING\nNone for 2 weeks.", "DRIVING: None for 2 weeks."),
        ("Drain\nEmpty it twice a day.", "Drain: Empty it twice a day."),
        ("Driving:\n2 weeks", "Driving: 2 weeks"),
        ("Can I shower?\nYes, after 2 days.", "Can I shower? Yes, after 2 days."),
        ("Avoid: Heavy lifting. Driving.", "Avoid: Heavy lifting. Driving."),
        (
            "LIFTING: Nothing over 10 lb. None at all for 2 days.",
            "LIFTING: Nothing over 10 lb. None at all for 2 days.",
        ),
    ],
)
def test_words_that_need_their_heading_keep_it(sheet: str, line: str):
    assert lines_without_help(sheet) == [line]


def test_heading_is_not_repeated_where_the_line_is_clear():
    assert lines_without_help("WOUND CARE\nKeep the cuts dry.") == [
        "Keep the cuts dry."
    ]


# Sentences


@pytest.mark.parametrize(
    "sheet",
    [
        "Keep it dry for 2 days. Then you may shower.",
        "Do not drive for 2 days. After that, you may drive.",
        "Don't drive or\ndrink alcohol.",
        "No lifting over\n10 pounds for 2 weeks.",
        "See Dr. Lee in 2 weeks.",
        "See Dr. ____ on ____ at 9 a.m. Bring this sheet.",
    ],
)
def test_sentences_that_lean_on_each_other_stay_together(sheet: str):
    assert lines_without_help(sheet) == [" ".join(sheet.split())]


def test_next_step_in_its_own_bullet_stays_with_the_step_before():
    sheet = "• Keep it dry for 2 days.\n• Then you may shower."
    assert lines_without_help(sheet) == ["Keep it dry for 2 days. Then you may shower."]


def test_sentences_the_model_joins_are_one_line():
    sheet = "Rest at home. Walk a little every hour."
    assert lines_from(sheet, ["Rest at home.", "Walk a little every hour."]) == [sheet]


@pytest.mark.parametrize(
    ("introduction", "item"),
    [
        ("Do not:", "drive"),
        ("Don’t:", "drive"),
        ("For 2 weeks: Do not:", "drive"),
        ("DAYS 2 TO 10: AVOID:", "gripping hard"),
        ("Avoid these foods:", "nuts"),
        ("Activity restrictions:", "No lifting"),
        ("You may:", "shower"),
        ("CALL OUR OFFICE AT 555-0142 IF YOU HAVE:", "Fever over 101"),
        ("NOTIFY US IMMEDIATELY FOR:", "Chest pain"),
        ("Call Dr. Lee if you have:", "a fever at 8:00 or later"),
    ],
)
def test_introduction_of_a_line_is_everything_before_its_item(
    introduction: str, item: str
):
    assert introduction_of(f"{introduction} {item}") == introduction


@pytest.mark.parametrize(
    "text",
    [
        "Walk every day.",
        "You may shower at 8:00.",
        "Fever:",
        "Avoid ibuprofen: take acetaminophen",
        "For pain: Avoid ibuprofen: take acetaminophen",
        "Call us if you have:\nFever\nChest pain",
    ],
)
def test_line_that_may_not_be_one_item_has_no_introduction(text: str):
    assert introduction_of(text) is None


def test_every_item_of_a_sheet_gets_back_the_introduction_it_was_joined_with():
    lines = lines_without_help(
        "AVOID THE FOLLOWING:\n• Driving\n• Swimming\n\nRest today."
    )
    assert [introduction_of(line) for line in lines] == ["AVOID THE FOLLOWING:"] * 2 + [
        None
    ]


@pytest.mark.parametrize(
    "contact",
    [
        "Go to the emergency room if you faint.",
        "Have someone drive you to the emergency room if you can't see.",
        "Office: 402-555-0190",
        "Phone: ____",
    ],
)
def test_whom_to_call_after_a_list_is_no_item_of_it(contact: str):
    sheet = f"Call us if you have:\n• Fever\n• Chills\n{contact}"
    claimed = ["Call us if you have:", "Chills", contact]
    assert lines_from(sheet, ["Call us if you have:", "Fever"], claimed) == [
        "Call us if you have: Fever",
        "Call us if you have: Chills",
        contact,
    ]


def test_whom_to_call_after_a_list_is_apart_from_the_headings_above_it():
    contact = "Have someone drive you to the emergency room if you can't see."
    sheet = f"WHEN TO GET HELP\nCall us if you have:\n• Fever\n• Chills\n{contact}"
    headings = ["WHEN TO GET HELP", "Call us if you have:"]
    assert lines_from(
        sheet,
        [*headings, "Fever"],
        [*headings, "Chills"],
        ["WHEN TO GET HELP", contact],
    ) == [
        "Call us if you have: Fever",
        "Call us if you have: Chills",
        contact,
    ]


WEEKS_ABOVE_A_BAN = "Weeks 1 to 6\n- Wear the shoe.\n- Don't drive.\n\nDO NOT:\n- smoke"


def test_time_that_may_go_with_a_ban_is_dropped_if_the_model_drops_it():
    lines = lines_from(
        WEEKS_ABOVE_A_BAN,
        ["Weeks 1 to 6", "Wear the shoe."],
        ["Weeks 1 to 6", "Don't drive."],
        ["DO NOT:", "smoke"],
    )
    assert lines == [
        "Weeks 1 to 6: Wear the shoe.",
        "Weeks 1 to 6: Don't drive.",
        "DO NOT: smoke",
    ]


def test_time_that_may_go_with_a_ban_stays_if_the_model_forgets_the_ban():
    [line] = lines_from(WEEKS_ABOVE_A_BAN, ["Weeks 1 to 6", "Wear the shoe."])
    assert line.startswith("Weeks 1 to 6") and line.endswith("DO NOT:\nsmoke")


def test_phone_numbers_below_call_us_stay_under_it():
    sheet = "Call us:\nOffice: 402-555-0190\nNights: 402-555-0191"
    assert lines_without_help(sheet) == [
        "Call us:\nOffice: 402-555-0190\nNights: 402-555-0191",
    ]
