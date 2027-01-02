"""A pasted table of what to do and what not to do keeps its two columns apart.

Where the text no longer shows which column an item was in, the rows stay whole below both
headings. No line may guess, and none may hold an item of the other column without saying so.
"""

from __future__ import annotations

import re

import pytest

from core.avoid_rule import is_avoid_line
from core.sheets.assembly import SortedSheet, assemble
from core.sheets.pieces import split_into_pieces
from core.sheets.reply import SortReply
from db.models import ActionLevel


def sort(sheet: str) -> SortedSheet:
    """Sorted when the model forgets every piece, so that only the layout decides."""
    return assemble(split_into_pieces(sheet), SortReply(lines=[], left_out=[]))


def lines_of(sheet: str) -> list[str]:
    return [line.text for line in sort(sheet).lines]


HEADINGS = [
    ("DO", "DON'T"),
    ("✓ DO", "✗ DON'T"),
    ("DO ✓", "DON'T ✗"),
    ("DO'S", "DON'TS"),
    ("OK", "NOT OK"),
    ("✓ OK to do", "✗ NOT OK"),
    ("✅ Allowed", "❌ Not allowed"),
    ("✔️ YES", "✖️ NO"),
    ("Safe", "Not safe"),
    ("You may:", "You may not:"),
    ("What to do", "What not to do"),
    ("Things you can do", "Things to avoid"),
    ("✓", "✗"),
]
in_every_heading_style = pytest.mark.parametrize(("do", "dont"), HEADINGS)


@in_every_heading_style
def test_tabs_show_the_columns(do: str, dont: str):
    walk, drive, shower, swim = sort(f"{do}\t{dont}\nWalk\tDrive\nShower\tSwim").lines
    assert walk.text.endswith("Walk") and shower.text.endswith("Shower")
    assert drive.text.endswith("Drive") and swim.text.endswith("Swim")
    assert [is_avoid_line(line.text) for line in (walk, drive, shower, swim)] == [
        False,
        True,
        False,
        True,
    ]


LAYOUTS_WITH_MARKS = {
    "a tab between the cells": "{do}\t{dont}\n✓ Walk\t✗ Drive\n✓ Shower\t✗ Swim",
    "spaces between the cells": "{do}    {dont}\n✓ Walk    ✗ Drive\n✓ Shower    ✗ Swim",
    "one space between the cells": "{do} {dont}\n✓ Walk ✗ Drive\n✓ Shower ✗ Swim",
    "one cell on each line": "{do}\n{dont}\n✓ Walk\n✗ Drive\n✓ Shower\n✗ Swim",
    "empty lines between the cells": "{do}\n\n{dont}\n\n✓ Walk\n\n✗ Drive\n\n✓ Shower\n\n✗ Swim",
    "one column after the other": "{do}\n✓ Walk\n✓ Shower\n{dont}\n✗ Drive\n✗ Swim",
    "both headings, then the columns": "{do}\n{dont}\n✓ Walk\n✓ Shower\n✗ Drive\n✗ Swim",
}


@in_every_heading_style
@pytest.mark.parametrize("layout", LAYOUTS_WITH_MARKS.values(), ids=LAYOUTS_WITH_MARKS)
def test_a_mark_on_every_item_shows_the_columns(layout: str, do: str, dont: str):
    lines = lines_of(layout.format(do=do, dont=dont))
    assert len(lines) == 4
    assert {line.split()[-1]: is_avoid_line(line) for line in lines} == {
        "Walk": False,
        "Shower": False,
        "Drive": True,
        "Swim": True,
    }


@pytest.mark.parametrize(
    "sheet",
    [
        "DO DON'T\nWalk Drive\nShower Swim",
        "DO    DON'T\nWalk    Drive\nShower    Swim",
        "DO\nDON'T\nWalk\nDrive\nShower\nSwim",
        "DO\nDON'T\nWalk\n✗ Drive\nShower\n✗ Swim",
        "DON'T    DO\nDrive    Walk\nSwim    Shower",
        "Activity\tOK\tNot OK\nDrive\t\t✗\nWalk\t✓\t",
        "\tDO\tDON'T\n2 weeks\tWalk\tDrive\n4 weeks\tShower\tSwim",
    ],
)
def test_a_table_that_lost_its_columns_stays_whole_below_both_headings(sheet: str):
    [line] = lines_of(sheet)
    assert line.split() == sheet.split()
    assert "\n" in line


def test_a_row_without_its_tabs_stays_whole_below_both_headings():
    sheet = "DO\tDON'T\n• Walk\n• Shower\n• Eat\t• Drive\n• Swim\n• Kneel"
    assert lines_of(sheet) == [
        "DO\nDON'T\n• Walk\n• Shower",
        "Eat",
        "DON'T: Drive",
        "DO\nDON'T\n• Swim\n• Kneel",
    ]


def test_a_mark_that_contradicts_its_column_keeps_the_row_whole():
    sheet = "DO\tDON'T\n✗ Drive\tSwim\nWalk\tKneel"
    assert lines_of(sheet) == ["DO\nDON'T\n✗ Drive Swim", "Walk", "DON'T: Kneel"]


@pytest.mark.parametrize(
    ("row", "rest"),
    [
        ("Walk\tDrive", "until you see your surgeon"),
        ("Take aspirin for\tDrive", "14 days"),
        ("Take aspirin\tDrive", "14 days"),
        ("Walk\tDrive until you see", "Dr. Lee"),
    ],
)
def test_a_cell_broken_in_two_keeps_its_rows_whole(row: str, rest: str):
    assert lines_of(f"DO\tDON'T\n{row}\n{rest}\nShower\tSwim") == [
        "DO\nDON'T\n" + row.replace("\t", " ") + f"\n{rest}",
        "DO: Shower",
        "DON'T: Swim",
    ]


def test_a_cell_broken_before_its_tab_keeps_its_rows_whole():
    sheet = "DO\tDON'T\nTake aspirin for\n14 days\tDrive\nShower\tSwim"
    assert lines_of(sheet) == [
        "DO\nDON'T\nTake aspirin for\n14 days Drive",
        "DO: Shower",
        "DON'T: Swim",
    ]


def test_a_paragraph_right_below_a_table_leaves_its_last_row_alone():
    sheet = "DO\tDON'T\nWalk\tDrive\nCall us with questions."
    assert lines_of(sheet) == ["Walk", "DON'T: Drive", "DO\nDON'T\nCall us with questions."]


def test_a_wrapped_item_with_a_mark_stays_one_item():
    sheet = "DO\nDON'T\n✓ Walk\n✗ Drive until you see\nyour surgeon\n✓ Shower"
    assert "DON'T: ✗ Drive until you see your surgeon" in lines_of(sheet)


def test_an_empty_cell_moves_nothing_to_the_other_column():
    sheet = "DO\tDON'T\nWalk\t\n\tDrive"
    assert lines_of(sheet) == ["Walk", "DON'T: Drive"]


def test_a_table_goes_on_after_an_empty_line():
    sheet = "DO\tDON'T\nWalk\tDrive\n\nShower\tSwim"
    assert lines_of(sheet) == ["Walk", "DON'T: Drive", "DO: Shower", "DON'T: Swim"]


def test_tabs_also_show_other_columns():
    sheet = "Call us if:\tCall 911 if:\nFever\tChest pain"
    assert [(line.text, line.action_level) for line in sort(sheet).lines] == [
        ("Call us if: Fever", ActionLevel.call_clinic),
        ("Call 911 if: Chest pain", ActionLevel.call_911),
    ]


def test_the_time_above_a_table_counts_for_every_cell():
    sheet = "First 2 weeks:\nDO\tDON'T\nWalk\tDrive"
    assert lines_of(sheet) == ["First 2 weeks: Walk", "First 2 weeks: DON'T: Drive"]


@pytest.mark.parametrize(
    "after",
    [
        "\nKeep your incision dry.",
        "Wound care\nKeep your incision dry.",
        "Wound care:\nKeep it dry.",
    ],
)
def test_a_table_ends_at_an_empty_line_or_the_next_heading(after: str):
    [*_, drive, last] = lines_of(f"DO\tDON'T\nWalk\tDrive\n{after}")
    assert drive == "DON'T: Drive"
    assert last.endswith("dry.") and "DON'T" not in last


@pytest.mark.parametrize(
    "table",
    [
        "DO\tDON'T\n\nWalk\tDrive",
        "DO DON'T\n\nWalk Drive\nShower Swim",
        "DO DON'T\n\nWalk Drive\n\nShower Swim",
        "DO\n\nDON'T\n\nWalk\n\nDrive",
        "DO\n\nDON'T\n\n✓ Walk\n\n✗ Drive",
    ],
)
@pytest.mark.parametrize(
    "paragraph", ["If you have chest pain, call 911.", "Keep your incision dry."]
)
def test_a_table_with_a_gap_below_its_headings_ends_before_a_paragraph(table: str, paragraph: str):
    aspirin = "Take aspirin daily."
    assert lines_of(f"{table}\n\n{paragraph}\n{aspirin}")[-2:] == [paragraph, aspirin]


def test_any_of_these_does_not_reach_into_a_table():
    sheet = "DO\tDON'T\nWalk\tDrive\n\nIf you have any of these, call us."
    assert lines_of(sheet)[-1] == "If you have any of these, call us."


# Lists with both marks, outside a table


def test_a_crossed_out_item_does_not_carry_the_heading_of_what_is_allowed():
    sheet = "OK to do:\n✓ Shower after 3 days\n✗ Drive until you see your surgeon"
    assert lines_of(sheet) == [
        "OK to do: Shower after 3 days",
        "✗ Drive until you see your surgeon",
    ]


@pytest.mark.parametrize("heading", ["OK to do:", "DO"])
@pytest.mark.parametrize(
    "below",
    [
        "Walk    ✗ Drive",
        "✗ Drive\n   • a car",
        "• Walk\n✗\nDrive",
        "• Walk\n✗ But do not drive",
        "• Walk\n✗ Drive\nIf you have any of these, call us.",
    ],
)
def test_no_line_puts_a_cross_after_the_heading_of_what_is_allowed(heading: str, below: str):
    crossed = [line for line in lines_of(f"{heading}\n{below}") if "✗" in line]
    assert crossed and not any(line.startswith(heading) for line in crossed)


def test_a_ticked_item_is_not_banned_with_the_crossed_out_ones():
    assert lines_of("Do not:\n✗ Drive\n✓ Walk") == ["Do not: ✗ Drive", "Walk"]


@pytest.mark.parametrize("ban", ["Do not:", "✗"])
def test_ticks_can_be_the_bullets_of_a_list_of_donts(ban: str):
    assert lines_of(f"{ban}\n✓ Drive\n✓ Swim") == [f"{ban} Drive", f"{ban} Swim"]


def test_two_marked_items_on_one_line_are_two_lines():
    assert lines_of("✓ Walk ✗ Drive") == ["Walk", "✗ Drive"]


def test_a_cross_on_a_line_of_its_own_counts_for_what_is_below_it():
    assert lines_of("✗\n• Drive\n• Swim") == ["✗ Drive", "✗ Swim"]


@pytest.mark.parametrize(
    "heading",
    ["NOT OK", "Not safe", "Not permitted", "Not yet", "Off limits", "Forbidden", "DON'T DO"],
)
def test_every_heading_for_a_dont_bans_its_items(heading: str):
    [line] = lines_of(f"{heading}\n• Drive")
    assert is_avoid_line(line)


@pytest.mark.parametrize("marks", ["✓✗", "  "], ids=["with marks", "without marks"])
@pytest.mark.parametrize("layout", LAYOUTS_WITH_MARKS.values(), ids=LAYOUTS_WITH_MARKS)
def test_every_word_of_a_table_is_in_a_line_or_was_left_out(layout: str, marks: str):
    sheet = layout.format(do="DO", dont="DON'T").translate(str.maketrans("✓✗", marks))
    sorted_sheet = sort(sheet)
    shown = " ".join([*(line.text for line in sorted_sheet.lines), *sorted_sheet.left_out])
    assert set(re.findall(r"[\w']+", sheet)) == set(re.findall(r"[\w']+", shown))


# Tables whose headings don't say what is OK and what isn't


@pytest.mark.parametrize(
    "table",
    [
        "Activity\tYes\tNo\nTyping at a desk\t✓\nLifting a cup of coffee\t\t✓",
        "Activity\tWeeks 1 to 2\tWeeks 3 to 6\nDriving\tNo\tYes",
        "Activity\tOK?\nDriving\tNo\nWalking\tYes",
        "Movement\tGreen\tRed\nBending\t\tX",
        "YES\tNO\nWalk\tDrive",
        "What helps\tWhat hurts\nWalking\tDriving",
        "Drive\t2 weeks\nLift\t6 weeks",
        "Walk every day\tLift your child\nRest often\tClimb a ladder",
        "One list\tThe other list\nRest often\tClimb a ladder",
        "Activity\tWhen to stop\nIbuprofen\tAfter 3 days",
        "Activity\tWhen\nShower\tAfter 2 days\nDrive\t2 weeks",
        "Activity\tHow long\nDriving\t1 week",
        "Activity\tWhen you can stop\nWearing the sling\t4 weeks",
        "Activity\tWhen you can start\nDriving\tUntil week 2",
        "Activity\tWhen you can start\nNo driving\tAfter 2 weeks",
        "Activity\tOK?\nDriving\tNot until you\nsee your surgeon",
        "Activity\tOK?\nDriving\nWalking\tYes",
    ],
)
def test_a_table_with_other_headings_stays_whole_with_its_tabs(table: str):
    assert lines_of(f"{table}\n\nKeep your incision dry.") == [table, "Keep your incision dry."]


def test_a_table_with_wide_gaps_for_columns_stays_whole():
    sheet = "Activity     Yes     No\nDriving              ✓\nWalking      ✓"
    assert lines_of(sheet) == ["Activity\tYes\tNo\nDriving\t✓\nWalking\t✓"]


@pytest.mark.parametrize("header", ["", "Activity\tWhen you can start\n"])
def test_a_table_goes_row_by_row_if_every_row_says_it_all(header: str):
    sheet = f"{header}Shower\tAfter 2 days\nDriving\tNot until your visit"
    assert lines_of(sheet) == ["Shower: After 2 days", "Driving: Not until your visit"]


@pytest.mark.parametrize("start", ["When you can start", "When it’s safe to go back to it"])
def test_a_length_below_a_heading_for_the_start_goes_with_the_heading(start: str):
    """ "Driving: 1 week" alone could mean for 1 week."""
    sheet = f"Activity\t{start}\nDriving\t1 week\nTub baths\t4–6 weeks"
    assert lines_of(sheet) == [f"{start}: Driving: 1 week", f"{start}: Tub baths: 4–6 weeks"]


def test_the_headings_of_a_table_that_goes_row_by_row_are_left_out():
    sheet = "Activity\tWhen you can start\nShower\tAfter 2 days"
    assert sort(sheet).left_out == ("Activity", "When you can start")


def test_a_table_below_do_not_stays_below_it():
    sheet = "Do not:\nSwim\tWhen you are tired\nDrive\tAfter pain medicine"
    assert all(line.startswith("Do not: ") for line in lines_of(sheet))


@pytest.mark.parametrize(
    ("sheet", "lines"),
    [
        ("Phone:\t555-0100\nFax:\t555-0101", ["Phone: 555-0100", "Fax: 555-0101"]),
        ("•\tWalk daily\n•\tRest often", ["Walk daily", "Rest often"]),
        ("o\t✗ Drive\no\t✗ Swim", ["✗ Drive", "✗ Swim"]),
        ("1.\tWalk daily\n2.\tRest often", ["Walk daily", "Rest often"]),
        ("Oakwood Surgical Center\tPage 1\nRest often.", ["Rest often."]),
    ],
)
def test_a_tab_behind_a_mark_or_a_label_makes_no_table(sheet: str, lines: list[str]):
    assert lines_of(sheet) == lines


# Cells that go on in the next row


@pytest.mark.parametrize(
    ("drive", "rest"),
    [
        ("Drive until you", "see your surgeon"),
        ("Drive until", "2 weeks after surgery"),
        ("Drive until you see", "Dr. Lee"),
    ],
)
def test_a_cell_that_goes_on_in_the_next_row_is_one_cell(drive: str, rest: str):
    sheet = f"DO\tDON'T\nWalk every hour\t{drive}\n\t{rest}\nShower\tSwim"
    assert lines_of(sheet)[1] == f"DON'T: {drive} {rest}"


def test_a_cell_that_may_go_on_in_the_next_row_keeps_its_rows_whole():
    sheet = "DO\tDON'T\nTake aspirin\tDrive\n\t14 days"
    assert lines_of(sheet) == ["DO\nDON'T\nTake aspirin Drive\n14 days"]


# Tables that only give facts


@pytest.mark.parametrize(
    ("table", "first"),
    [
        (
            "Medicine\tDose\tHow often\nIbuprofen\t600 mg\tEvery 6 hours\nDocusate\t100 mg\tDaily",
            "Ibuprofen: 600 mg, Every 6 hours",
        ),
        (
            "Exercise\tHow many\tHow often\nAnkle pumps\t10\tEvery hour",
            "Ankle pumps: 10, Every hour",
        ),
        (
            "Appointment\tDate\tTime\nDr. Lee\t3/14/2026\t9:30 am",
            "Dr. Lee: 3/14/2026, 9:30 am",
        ),
        ("Clinic\t(402) 555-0136\nNights\t(402) 555-0142", "Clinic: (402) 555-0136"),
        (
            "Diet\tStart with clear liquids.\nWound care\tKeep it dry.",
            "Diet: Start with clear liquids.",
        ),
        (
            "Medicine\tMorning\tNight\nIbuprofen\t600 mg\t600 mg",
            "Ibuprofen: 600 mg (Morning), 600 mg (Night)",
        ),
        ("\tMorning\tNight\nIbuprofen\t600 mg\t", "Ibuprofen: 600 mg (Morning)"),
        ("Medicine\tMorning\tNight\nSenna\t1\t2", "Senna: 1 (Morning), 2 (Night)"),
        (
            "Supply\tAmount\tWhere to get it\nGauze\t1 box\tPharmacy",
            "Gauze: 1 box, Pharmacy (Where to get it)",
        ),
        (
            "Visit\tWhen\tWhere\nWound check\t2 weeks\tSuite 200",
            "Wound check: 2 weeks, Suite 200 (Where)",
        ),
        ("Day\tWhat to eat\n1\tClear liquids\n2\tSoft foods", "Day 1: Clear liquids"),
        (
            "Week\tKnee bend\tWalking\n2\t90 degrees\tInside with a walker",
            "Week 2: 90 degrees (Knee bend), Inside with a walker (Walking)",
        ),
        (
            "If you have\tDo this\nFever over 101 F\tCall the office",
            "Fever over 101 F: Call the office",
        ),
        ("7 a.m.\tBreakfast and pills\n9 p.m.\tEye drops, then bed", "7 a.m.: Breakfast and pills"),
        (
            "Medicine\tWhat it is for\tNext dose due\nTramadol\tPain\t6 PM",
            "Tramadol: Pain, 6 PM (Next dose due)",
        ),
        (
            "Equipment\tUse\tHow long\nSling\tSupport the arm\t4 weeks",
            "Sling: Support the arm (Use), 4 weeks (How long)",
        ),
        (
            "Problem\tPossible cause\tWhat helps\nSore throat\tBreathing tube\tWarm salt water",
            "Sore throat: Breathing tube (Possible cause), Warm salt water (What helps)",
        ),
        (
            "Stretch\tHold\tRepeat\nPendulum\t30 seconds\t5 times",
            "Pendulum (Stretch): 30 seconds (Hold), 5 times (Repeat)",
        ),
        (
            "Visit\tWhen\tWhat happens\nSecond visit\t6 weeks\tX-ray and exam",
            "Second visit: 6 weeks, X-ray and exam (What happens)",
        ),
        (
            "When\tCare\tSupplies\nAfter shower\tPat dry\tClean towel",
            "After shower: Pat dry, Clean towel",
        ),
        ("Week\tGoal\n6\tDrive", "Week 6: Drive (Goal)"),
        ("Service\tPhone\nBilling\t(402) 555-0170", "Billing (Service): (402) 555-0170"),
        (
            "If you notice\tThen\nCalf swelling\tCall right away",
            "Calf swelling: Call right away",
        ),
        (
            "Location\tAddress\tHours\nNorth Clinic\t100 Oak St\t8-5",
            "North Clinic: 100 Oak St (Address), 8-5 (Hours)",
        ),
        (
            "Medicine\tMorning\tNoon\tNight\nIbuprofen\t✓\t\t✓\nSenna\t\t\t✔️",
            "Ibuprofen: Morning, Night",
        ),
        (
            "Medicine\tDose\tMorning\tNight\nIbuprofen\t600 mg\t✓\t✓",
            "Ibuprofen: 600 mg, Morning, Night",
        ),
        (
            "Dr. Lee\t2 weeks after surgery\nWound check\t10 days after your operation",
            "Dr. Lee: 2 weeks after surgery",
        ),
        ("Appointment\tWhen\nSurgeon\t2 weeks after surgery", "Surgeon: 2 weeks after surgery"),
        ("Doctor\tWhen\nDr. Lee\t2 weeks", "Dr. Lee: 2 weeks"),
    ],
)
def test_a_table_of_facts_goes_row_by_row(table: str, first: str):
    assert lines_of(table)[0] == first


def test_an_empty_cell_is_left_out_if_the_others_keep_their_headings():
    table = "Medicine\tMorning\tNoon\tNight\nSenna\t\t\t2 tablets\nDocusate\t1 capsule\t\t"
    assert lines_of(table) == ["Senna: 2 tablets (Night)", "Docusate: 1 capsule (Morning)"]


def test_an_empty_corner_of_a_table_is_not_left_out_as_a_heading():
    assert sort("\tMorning\tNight\nIbuprofen\t600 mg\t").left_out == ("Morning", "Night")


def test_answers_below_times_are_no_lists_of_what_to_do():
    table = "What you can do\tMonth 1\tMonth 2\nDrive\tNot OK\tOK"
    assert lines_of(table) == [table]


@pytest.mark.parametrize(
    "table",
    [
        "Medicine\tBefore\tAfter\nAspirin\t81 mg daily\tHold",
        "Medicine\tDose\tStop on\nIbuprofen\t600 mg\t3/14",
        "Medicine\tDose\tOK?\nIbuprofen\t600 mg\tNo",
        "Medicine\tDose\tHow often\nIbuprofen\t600 mg\t",
        "Activity\tDate\nDrive\t3/14",
        "Activity\tDate\nTrampoline\t3/14",
        "Activity\tHow many minutes\nDriving\t0",
        "Exercise\tHow many\nTrampoline\t0",
        "Food\tWhen\nGrapefruit\tToo soon",
        "When\tActivity\n6 weeks\tLift a child",
        "When\tActivity\nUntil week 6\tLift a child",
        "Medicine\tNotes\nAspirin\tRaises the risk of bleeding",
        "Medicine\tWhen to restart\nWarfarin\t2 weeks",
        "Skip these\tWhen\nAspirin\t81 mg every day",
        "Medicine\tTake it?\nAspirin\t81 mg every day",
        "Week\tWhat to do\nWeek 1\tDriving",
        "Week\tWhat to do\nWeek 1\tLift a child ✗",
        "Medicine\tMorning\tNight\n\t600 mg\t600 mg",
        "Medicine\tHold\nIbuprofen\tUntil day 5",
        "Medicine\tMorning\tNight\nIbuprofen\t✓\t✗",
        "Medicine\tStop\tNight\nIbuprofen\t✓\t",
        "Stop taking\tMorning\tNight\nIbuprofen\t✓\t✓",
        "Activity\tMorning\tNight\nDriving\t✓\t✓",
        "Driving\t2 weeks after surgery\nLifting\t6 weeks after surgery",
        "Medicine\tHold\tPurpose\nIbuprofen\t5 days\tPain",
        "Medicine\tWhy\nIbuprofen\tBleeding",
        "Equipment\tHow long\nSling\t4 weeks",
        "Exercise\tStage\nRunning\tFinal phase",
        "Week\tNeeds your surgeon's okay\n1\tTrampolines",
        "Week\tYour helper\n1\tMow the lawn",
        "Week\tSafety\n1\tSwimming",
        "Week\tTimeline\n1\tHot tubs",
        "Problem medicines\tDose\nIbuprofen\t600 mg",
        "Medicines with aspirin\tDose\nExcedrin\t2 tablets",
        "Foods high in salt\tAmount\nCanned soup\t1 cup",
    ],
)
def test_a_table_of_facts_that_needs_its_columns_stays_whole(table: str):
    assert lines_of(table) == [table.rstrip()]
