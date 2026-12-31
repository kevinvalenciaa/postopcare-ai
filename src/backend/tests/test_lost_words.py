"""What forbids or limits something in the pasted sheet is in a line, or raises a problem.

The guides here are written by hand, for the check must not rely on how a sheet was sorted.
"""

from __future__ import annotations

from typing import Iterable, Optional

import pytest

from core.checks import Kind, Problem
from core.review.decisions import kept_as
from db.models import Choice, Guide, GuideVersion, StatementEdit
from tests.pasted_sheets import pasted, problems_in

_KINDS = {Kind.lost_words, Kind.dropped_dont}


def guide_from(sheet: str, *lines: str) -> GuideVersion:
    return pasted(sheet, [{"topic": "other", "text": text} for text in lines])


def lost_in(version: GuideVersion) -> list[Problem]:
    return [each for each in problems_in(version) if each.kind in _KINDS]


def lost(sheet: str, *lines: str) -> list[Problem]:
    return lost_in(guide_from(sheet, *lines))


def only(problems: Iterable[Problem]) -> Problem:
    [problem] = problems
    return problem


# Words that forbid or limit something


@pytest.mark.parametrize(
    ("sheet", "line"),
    [
        ("Do not drive.", "Drive."),
        ("Don’t drive.", "Drive."),
        ("You cannot drive yet.", "You can drive yet."),
        ("Never drive after a pill.", "Drive after a pill."),
        ("Avoid salty food.", "Salty food."),
        ("Shower without soap.", "Shower soap."),
        ("Rest until your visit.", "Rest your visit."),
        ("Walk only with your walker.", "Walk with your walker."),
        ("Walk unless it hurts.", "Walk it hurts."),
    ],
)
def test_lost_limit_is_a_problem(sheet: str, line: str):
    assert only(lost(sheet, line)).kind is Kind.lost_words


def test_limit_that_a_line_has_is_no_problem():
    assert lost("Do not drive.", "Do not drive.") == []


def test_dont_that_a_line_writes_out_is_no_problem():
    assert lost("Don't drive.", "Do not drive.") == []


def test_each_of_two_equal_words_has_to_be_in_a_line():
    problem = only(lost("Do not drive.\nDo not swim.", "Do not drive.", "Swim."))
    assert problem.sheet_rows == "Do not swim."


def test_title_that_names_both_sides_is_no_limit():
    assert lost("Dos and don'ts\nRest often.", "Rest often.") == []


# Numbers


@pytest.mark.parametrize("number", ["6", "12", "101.5", "1,500", "six"])
def test_lost_number_is_a_problem(number: str):
    assert only(lost(f"Rest for {number} weeks.", "Rest for weeks.")).kind is Kind.lost_words


@pytest.mark.parametrize(
    "row",
    [
        "Page 2 of 3",
        "2",
        "- 2 -",
        "12/29/2026",
        "Printed 12/29/2026 10:32",
        "Harbor Joint Institute, 402-555-0136",
        "410 Harbor Street",
        "Form HJI-118",
        "Harbor Joint Institute, knee replacement     page 1 of 2",
        "© 2026 Harbor Joint Institute",
    ],
)
def test_number_of_a_page_is_no_problem(row: str):
    assert lost(f"Keep it dry.\n{row}\nRest often.", "Keep it dry.", "Rest often.") == []


@pytest.mark.parametrize(
    "sheet",
    [
        "11. Keep it dry.\n12. Rest often.",
        "11. Keep it dry.\n12.\nRest often.",
        "11.\nKeep it dry.\n12.\nRest often.",
        "Keep it dry.\n12.\nRest often.",
        "WHAT TO DO\n12.\nKeep it dry.\nRest often.",
        "1) Keep it dry.\n2) Rest often.",
    ],
)
def test_number_of_a_list_is_no_problem(sheet: str):
    assert lost(sheet, "WHAT TO DO: Keep it dry.", "Rest often.") == []


@pytest.mark.parametrize(
    "sheet",
    [
        "You may drive after week\n6. Rest often.",
        "You may drive after week\n6.\nRest often.",
        "5. You may drive after week\n6. Rest often.",
        "You may drive after week\nPage 1 of 2\n6. Rest often.",
        "You may drive after week\nDr. Osei and team\n6. Rest often.",
        "You may drive after week\nGet well soon!\n6. Rest often.",
        "You may drive after week\n6\nRest often.",
    ],
)
def test_number_that_the_row_above_needs_is_no_list_number(sheet: str):
    problem = only(lost(sheet, "You may drive after week", "Rest often."))
    assert problem.sheet_rows and problem.sheet_rows.startswith(sheet.partition("\n")[0])


def test_page_number_above_the_number_of_a_sentence_is_no_problem():
    sheet = "You may drive after\n2\n6 weeks."
    assert lost(sheet, "You may drive after 6 weeks.") == []


# What the reviewer is told


def test_problem_quotes_the_lost_words():
    problem = only(lost("Rest until your visit.", "Rest your visit."))
    assert problem.message == "“until” from your sheet is in no line."


def test_problem_names_the_lines_around_the_lost_words():
    problem = only(lost("Rest until your visit.", "Rest your visit.", "Eat soft foods."))
    assert [line.text for line in problem.lines] == ["Rest your visit."]


def test_problem_without_any_line_asks_for_one():
    problem = only(lost("Rest often.\nNo smoking.", "Rest often."))
    assert (problem.missing, kept_as(problem)) == ("other", Choice.not_needed)


def test_problem_on_a_line_can_be_kept_as_it_is():
    assert kept_as(only(lost("Rest until your visit.", "Rest your visit."))) is Choice.as_it_is


# What a reviewer has already decided


def edited(version: GuideVersion, before: str, after: Optional[str]) -> GuideVersion:
    first = {"text": before, "action_level": "none"}
    now = {**first, "text": after} if after else None
    version.edits.append(StatementEdit(before=first, after=now))
    return version


def test_line_that_a_reviewer_rewrote_lost_nothing():
    guide = guide_from("Do not drive for 6 weeks.", "Your driver takes you everywhere.")
    assert lost_in(edited(guide, "Do not drive for 6 weeks.", "Your driver takes you.")) == []


def test_line_that_a_reviewer_deleted_lost_nothing():
    guide = guide_from("Do not drive for 6 weeks.\nRest often.", "Rest often.")
    assert lost_in(edited(guide, "Do not drive for 6 weeks.", None)) == []


def test_halves_that_a_reviewer_deleted_are_no_problem():
    guide = guide_from("You may lift up to\n10 pounds.\nRest often.", "Rest often.")
    for half in ("You may lift up to", "10 pounds."):
        edited(guide, half, None)
    assert lost_in(guide) == []


def test_half_that_is_left_is_a_problem():
    guide = guide_from("You may lift up to\n10 pounds.\nRest often.", "10 pounds.", "Rest often.")
    problem = only(lost_in(edited(guide, "You may lift up to", None)))
    assert [line.text for line in problem.lines] == ["10 pounds."]


def test_row_that_a_reviewer_deleted_needs_no_dont():
    guide = guide_from("Avoid:\nKneel\n\nRest often.", "Rest often.")
    assert lost_in(edited(guide, "Kneel", None)) == []


def test_row_that_a_reviewer_wrote_as_a_dont_is_no_problem():
    guide = guide_from("Avoid:\nKneel\n\nRest often.", "Do not kneel.", "Rest often.")
    assert lost_in(edited(guide, "Kneel", "Do not kneel.")) == []


def test_row_that_still_lacks_its_dont_is_a_problem():
    guide = guide_from("Avoid:\nKneel\nDrive\n\nRest often.", "Do not kneel.", "Drive")
    assert only(lost_in(edited(guide, "Kneel", "Do not kneel."))).kind is Kind.dropped_dont


def test_time_above_rewritten_rows_is_still_missing():
    guide = guide_from("Do not do these until week 6:\nKneel", "Do not kneel.")
    lost_time = only(lost_in(edited(guide, "Kneel", "Do not kneel.")))
    assert "6" in lost_time.message


def test_next_version_remembers_what_was_deleted():
    first = guide_from("Do not drive for 6 weeks.\nRest often.", "Rest often.")
    second = guide_from("Do not drive for 6 weeks.\nRest often.", "Rest often.")
    Guide(versions=[edited(first, "Do not drive for 6 weeks.", None), second])
    assert lost_in(second) == []


# Two halves of one sentence


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("You may lift up to", "10 pounds."),
        ("Keep the brace on for", "9 weeks."),
        ("See us in", "11 days."),
        ("Do", "not put cream on the wound."),
        ("Please do", "not remove the tape."),
        ("Take off the bandage", "only if it is soaked."),
        ("Keep the bandage on", "until your visit."),
    ],
)
def test_halves_in_two_lines_are_a_problem(first: str, second: str):
    problem = only(lost(f"{first}\nRivertown Ortho\n{second}", first, f"Rivertown Ortho {second}"))
    assert problem.sheet_rows == f"{first}\nRivertown Ortho\n{second}"


def test_short_half_in_a_line_of_its_own_is_not_called_lost():
    sheet = "You may shower after\nRivertown Ortho\n2 days. Rest often."
    problem = only(lost(sheet, "You may shower after Rivertown Ortho", "2 days.", "Rest often."))
    assert problem.message == (
        "“You may shower after” may go on with “2 days. Rest often.” in your sheet, but no line "
        "has both."
    )


def test_halves_in_one_line_are_no_problem():
    assert lost("You may lift up to\n10 pounds.", "You may lift up to 10 pounds.") == []


def test_halves_in_a_table_with_an_empty_cell_can_be_whole():
    sheet = "\tKeep the brace on for\n6 weeks.\tRest often."
    assert lost(sheet, "Keep the brace on for 6 weeks.", "Rest often.") == []


def test_halves_below_a_table_are_a_problem():
    sheet = "Brace\tKeep the brace on for\n9 weeks."
    assert only(lost(sheet, "Brace: Keep the brace on for", "9 weeks.")).kind is Kind.lost_words


# Rows below a don't


@pytest.mark.parametrize("heading", ["Avoid:", "Do not:", "Things to avoid", "Try not to:"])
def test_item_without_its_dont_is_a_problem(heading: str):
    problem = only(lost(f"{heading}\n- Swim\n- Kneel", f"{heading} Swim", "Kneel"))
    assert problem.kind is Kind.dropped_dont
    assert [line.text for line in problem.lines] == ["Kneel"]


def test_several_items_without_their_dont_are_one_problem():
    problem = only(lost("Avoid:\n- Swim\n- Kneel\n- Drive", "Avoid: Swim", "Kneel", "Drive"))
    assert problem.message == (
        "“Kneel” and 1 more may belong to “Avoid:” in your sheet, but the guide doesn’t say so."
    )


def test_items_with_their_dont_are_no_problem():
    assert lost("Avoid:\n- Swim\n- Kneel", "Avoid: Swim", "Avoid: Kneel") == []


def test_item_that_says_no_itself_is_no_problem():
    assert lost("Avoid:\n- Swim\n- Kneel", "Avoid: Swim", "Do not kneel.") == []


def test_unknown_row_does_not_end_a_list_of_donts():
    sheet = "Avoid:\n- Swim\nRivertown Ortho\n- Kneel"
    assert len(lost(sheet, "Avoid: Swim", "Rivertown Ortho", "Kneel")) == 1


@pytest.mark.parametrize("heading", ["You may:", "Wound care", "Week 2", "2. ACTIVITY"])
def test_next_heading_ends_a_list_of_donts(heading: str):
    sheet = f"Avoid:\n- Swim\n{heading}\n- Shower"
    assert lost(sheet, "Avoid: Swim", f"{heading}: Shower") == []


def test_rest_of_a_dont_with_a_capital_is_a_problem():
    sheet = "Keep it dry. Try not to\nRivertown Ortho\nPut weight on your leg."
    problem = only(
        lost(sheet, "Keep it dry.", "Try not to Rivertown Ortho", "Put weight on your leg.")
    )
    assert problem.kind is Kind.dropped_dont


def test_rest_of_a_dont_may_share_its_row_with_the_next_sentence():
    sheet = "Do not lift\nTurn over\nanything heavy. You may\nwalk."
    problem = only(lost(sheet, "Do not lift", "Turn over anything heavy.", "You may walk."))
    assert problem.kind is Kind.dropped_dont


def test_number_that_a_dont_waits_for_ends_it():
    sheet = "Do not lift a child before week\n12\nDrink water."
    assert lost(sheet, "Do not lift a child before week 12.", "Drink water.") == []


def test_column_below_dont_is_a_problem_once_its_items_stand_alone():
    sheet = "Do\tDon't\nWalk\tKneel\nRest\tSwim"
    problem = only(lost(sheet, "Do: Walk", "Kneel", "Do: Rest", "Don't: Swim"))
    assert [line.text for line in problem.lines] == ["Kneel"]


def test_row_below_dont_that_is_in_no_line_is_a_problem():
    sheet = "Do\tDon't\nWalk\tKneel\nRest\tSwim"
    problem = only(lost(sheet, "Do: Walk", "Don't: Kneel", "Do: Rest"))
    assert (problem.lines, problem.missing) == ((), "other")


# Guides without a pasted sheet


def test_guide_without_a_sheet_lost_nothing():
    version = guide_from("Do not drive.", "Drive.")
    version.sources = []
    assert lost_in(version) == []
