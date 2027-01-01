"""A row that lost the heading that says when, in which case or for whom it counts is a problem.

The guides here are written by hand, for the check must not rely on how a sheet was sorted.
"""

from __future__ import annotations

from typing import Iterable

import pytest

from core.checks import Kind, Problem
from core.checks.findings import Need
from db.models import GuideVersion, Origin
from tests.pasted_sheets import pasted, problems_in


def guide_from(sheet: str, *lines: str) -> GuideVersion:
    return pasted(sheet, [{"topic": "other", "text": text} for text in lines])


def limits_lost_in(version: GuideVersion) -> list[Problem]:
    return [each for each in problems_in(version) if Need.limit in each.needs]


def lost(sheet: str, *lines: str) -> list[Problem]:
    return limits_lost_in(guide_from(sheet, *lines))


def only(problems: Iterable[Problem]) -> Problem:
    [problem] = problems
    return problem


@pytest.mark.parametrize(
    "heading",
    ["SIX WEEKS AFTER SURGERY", "Goals for your third month", "If you have a drain:"]
    + ["Constipation", "Open repair", "For your family", "Questions to ask at your visit"],
)
@pytest.mark.parametrize("heading_line", [[], ["{}"]], ids=["nowhere", "a line of its own"])
def test_row_without_its_heading_is_a_problem(heading: str, heading_line: list[str]):
    lines = [each.format(heading) for each in heading_line]
    sheet = f"Keep the bandage clean.\n\n{heading}\n• Take a bath."
    assert lost(sheet, "Keep the bandage clean.", *lines, "Take a bath.")


def test_row_with_its_heading_is_no_problem():
    assert not lost("SECOND WEEK\n• Take a bath.", "SECOND WEEK: Take a bath.")


@pytest.mark.parametrize("heading", ["Bathing", "ACTIVITY", "Wound care:", "Follow-up visits"])
def test_harmless_heading_can_stay_behind(heading: str):
    assert not lost(f"{heading}\n• Take a bath.", "Take a bath.")


@pytest.mark.parametrize("heading", ["Goals for your third month", "Give this to your dentist"])
def test_item_that_names_what_is_below_is_a_heading(heading: str):
    assert lost(f"• {heading}\n• Drive", heading, "Drive")


@pytest.mark.parametrize("item", ["Bring this to your next visit", "Ice for 20 minutes"])
def test_item_that_says_what_to_do_is_no_heading(item: str):
    assert not lost(f"• {item}\n• Drive", item, "Drive")


def test_heading_of_a_numbered_section_counts_for_its_rows():
    sheet = "16. BATHING\nShower daily.\n17. WHEN YOU HAVE A COLD OR COUGH\nDrink warm fluids."
    assert lost(sheet, "Shower daily.", "Drink warm fluids.")


def test_first_section_of_a_booklet_is_about_everyone():
    assert not lost("1. YOUR FIRST DAYS AT HOME\nGet up every morning.", "Get up every morning.")


def test_other_time_is_no_part_of_the_heading():
    assert lost("SECOND WEEK\n• Take a bath.", "FIRST WEEK: Take a bath.")


def test_half_of_a_row_that_kept_the_heading_does_not_excuse_the_other():
    sheet = "SECOND WEEK\n• Take a bath and drive."
    problem = only(lost(sheet, "SECOND WEEK: Take a bath.", "Drive."))
    assert [line.text for line in problem.lines] == ["Drive."]


def test_same_row_below_two_headings_needs_each_of_them_once():
    sheet = "FIRST WEEK\n• Rest.\n• Drive.\n\nSECOND WEEK\n• Swim.\n• Drive."
    lines = [f"FIRST WEEK: {row}" for row in ("Rest.", "Drive.")]
    lines += [f"SECOND WEEK: {row}" for row in ("Swim.", "Drive.")]
    assert not lost(sheet, *lines)


def test_rows_below_one_heading_are_one_problem():
    sheet = "SECOND WEEK\n• Take a bath.\n• Drive.\n• Swim."
    problem = only(lost(sheet, "Take a bath.", "Drive.", "Swim."))
    assert len(problem.lines) == 3


def test_only_the_rows_that_lost_the_heading_are_named():
    problem = only(
        lost("SECOND WEEK\n• Take a bath.\n• Drive.", "SECOND WEEK: Drive.", "Take a bath.")
    )
    assert [line.text for line in problem.lines] == ["Take a bath."]


def test_problem_says_which_row_and_which_heading():
    problem = only(lost("SECOND WEEK\n• Take a bath.\n• Drive.", "Take a bath.", "Drive."))
    assert problem.kind is Kind.lost_words
    assert problem.message == (
        "“Take a bath.” and 1 more are below “SECOND WEEK” in your sheet, "
        "but the guide doesn’t say so."
    )
    assert problem.sheet_rows == "SECOND WEEK\n• Take a bath.\n• Drive."


# What a heading reaches


def test_next_heading_ends_the_list():
    sheet = "SECOND WEEK\n• Take a bath.\n\nDIET\n• Eat slowly."
    assert not lost(sheet, "SECOND WEEK: Take a bath.", "Eat slowly.")


def test_smaller_heading_does_not_end_the_list():
    sheet = "SECOND WEEK\nBathing:\n• Take a bath."
    assert lost(sheet, "Bathing: Take a bath.")


@pytest.mark.parametrize("mark", ["•\t", "\t•\t", "\t", "1.\t", "a.\t", "• ", "◆\t"])
@pytest.mark.parametrize("between", ["Get well soon!", "Rivertown Ortho", "Lakeview Spine & Sport"])
def test_row_in_the_middle_of_a_list_does_not_end_it(mark: str, between: str):
    sheet = f"SECOND WEEK\n{mark}Take a bath\n{between}\n{mark}Drive"
    problem = only(lost(sheet, "SECOND WEEK: Take a bath", f"{between} Drive"))
    assert f"{between} Drive" in [line.text for line in problem.lines]


def test_topic_in_the_middle_of_a_list_ends_it():
    sheet = "SECOND WEEK\n• Take a bath\n• Walk\n\nDriving\n• Ask us first"
    lines = ("SECOND WEEK: Take a bath", "SECOND WEEK: Walk", "Driving: Ask us first")
    assert not lost(sheet, *lines)


@pytest.mark.parametrize("heading", ["•\tSecond week:", "\tSecond week:", "1.\tSecond week:"])
def test_items_with_the_mark_of_their_heading_belong_to_it(heading: str):
    mark = heading.partition("Second")[0]
    sheet = f"{heading}\n{mark}Take a bath\n{mark}Drive"
    problem = only(lost(sheet, "Second week: Take a bath", "Drive"))
    assert "“Drive” is below" in problem.message


@pytest.mark.parametrize("mark", ["•\t", "-\t", "\t", "• ", "- ", "1.\t"])
@pytest.mark.parametrize(
    "heading",
    ["SECOND WEEK", "2 weeks after surgery", "In the fourth week", "If you have a drain"]
    + ["As soon as the cast is off", "During therapy", "With a cast", "Constipation"],
)
def test_heading_can_have_the_bullet_of_its_rows(heading: str, mark: str):
    sheet = f"{mark}{heading}\n{mark}Fly\nGet well soon!\n{mark}Drive"
    problem = only(lost(sheet, f"{heading}: Fly", "Get well soon! Drive"))
    assert "Get well soon! Drive" in [line.text for line in problem.lines]


def test_slogan_can_follow_a_heading_with_the_bullet_of_its_rows():
    assert lost("• SECOND WEEK\nGet well soon!\n• Drive", "SECOND WEEK Get well soon!", "Drive")


def test_next_time_with_the_same_bullet_ends_the_list():
    sheet = "• SECOND WEEK\n• Fly\n• THIRD WEEK\n• Drive"
    assert not lost(sheet, "SECOND WEEK: Fly", "THIRD WEEK: Drive")


@pytest.mark.parametrize(
    "items",
    [
        ("In the morning", "At noon", "Before bed"),
        ("If you feel dizzy, sit down", "Walk every hour"),
        ("For pain, take Tylenol", "Drive"),
        ("After 2 days, take off the bandage", "Drive"),
        ("If needed take a laxative", "Drink water"),
        ("10 days of antibiotics", "Drive"),
        ("Constipation", "Dry mouth"),
        ("Vomiting for more than 12 hours", "Bleeding"),
        ("On your back", "Pillow under your knee"),
    ],
)
def test_item_that_says_more_than_when_is_no_heading(items: tuple[str, ...]):
    sheet = "\n".join(["At home", *(f"• {item}" for item in items)])
    assert not lost(sheet, *items)


def lost_by_all(rows: list[str]) -> list[Problem]:
    """What a flat list loses if each of its bullets becomes a line."""
    items = [row.removeprefix("• ") for row in rows if row.startswith("• ")]
    return lost("\n".join(rows), *items)


@pytest.mark.parametrize(
    "rows",
    [
        ["• Constipation", "• Take a stool softener"],
        ["• Constipation", "• Take a stool softener twice a day", "• Do not drive for 2 weeks"],
        ["• Rest", "• Constipation", "• Use a stool softener", "• You may shower after 2 days"],
        ["• With food", "• Do not take ibuprofen"],
        ["• Take Tylenol", "• With food", "• Do not take Advil or Motrin", "• Walk every day"],
        ["Take your pills:", "• With food", "• At bedtime", "• Do not drink alcohol"],
        ["When to take your medicine", "• In the morning", "• Do not drive"],
    ],
)
def test_item_of_a_flat_list_that_no_row_below_can_need_is_no_heading(rows: list[str]):
    assert not lost_by_all(rows)


@pytest.mark.parametrize(
    "rows",
    [
        ["• Constipation", "• Take Miralax"],
        ["• Constipation", "• Do not strain"],
        ["• Constipation", "• Take a stool softener", "• Take Miralax"],
        ["• Constipation", "• Take a stool softener", "• Drink prune juice"],
        ["• Constipation", "• Take a stool softener only if you need it"],
        ["• Constipation", "• Do not take a stool softener"],
        ["• Constipation:", "• Take a stool softener", "• Take Miralax"],
        ["• Diarrhea", "• Take a stool softener"],
        ["• With food", "• Take ibuprofen"],
        ["• With food", "• Do not take your antibiotic"],
        ["• With food", "• Do not take ibuprofen", "• Take Tylenol"],
        ["• With meals", "• Do not drink water"],
        ["• With a drain", "• Do not take ibuprofen"],
        ["• At night", "• Do not take ibuprofen"],
        ["Take your pills:", "• In the morning", "• Take metformin"],
        ["Take your pills:", "• With a drain", "• Do not shower"],
        ["Take your pills:", "• Second week", "• Do not drive"],
        ["Rest at home.", "• In the morning", "• Do not drive"],
        ["Take all your pills.", "• At bedtime", "• Remove your sling"],
        ["Take your medicine", "• At night", "• Loosen your brace", "• Wear a sling"],
        ["Take your pills.", "• In the morning", "• You may remove the bandage"],
    ],
)
def test_item_of_a_flat_list_that_a_row_below_may_need_is_a_problem(rows: list[str]):
    assert lost_by_all(rows)


def test_heading_with_the_same_mark_ends_the_list():
    sheet = "1. Second week:\n- Take a bath\n2. Third week:\n- Drive"
    assert not lost(sheet, "Second week: Take a bath", "Third week: Drive")


def test_empty_row_below_the_heading_does_not_end_the_list():
    assert lost("SECOND WEEK\n\n• Take a bath.", "Take a bath.")


@pytest.mark.parametrize(
    "page_end",
    ["\f\n", "\nPage 1 of 2\n\n", "\nRivertown Ortho\n\f\n", "\nPage 1 of 2\nRivertown Ortho\n\n"]
    + ["\nContinued on next page\n\n"],
)
def test_heading_counts_for_the_rows_on_the_next_page(page_end: str):
    assert lost(f"SECOND WEEK\nFly\n{page_end}Drive", "SECOND WEEK: Fly", "Drive")


def test_empty_row_does_not_part_an_item_from_those_like_it():
    assert lost("SECOND WEEK\nFly\n\nDrive", "SECOND WEEK: Fly", "Drive")


@pytest.mark.parametrize("below", ["Keep the bandage dry.", "Rivertown Ortho"])
def test_empty_row_ends_a_list_above_something_else(below: str):
    assert not lost(f"SECOND WEEK\nFly\n\n{below}", "SECOND WEEK: Fly", below)


def test_columns_of_a_table_are_each_below_their_own_heading():
    sheet = "First week\tSecond week\nRest often.\tTake a bath."
    problem = only(lost(sheet, "First week: Rest often.", "Take a bath."))
    assert "“Second week”" in problem.message


# Rows that don't need the heading


@pytest.mark.parametrize("row", ["Do not drive for 24 hours.", "You may feel sleepy."])
def test_row_with_an_end_of_its_own_can_lose_today(row: str):
    assert not lost(f"TODAY\n• {row}", row)


def test_row_without_an_end_needs_today():
    assert lost("TODAY\n• Do not drive.", "Do not drive.")


def test_call_for_help_counts_at_any_time():
    assert not lost("SECOND WEEK\n• Call us if you have a fever.", "Call us if you have a fever.")


@pytest.mark.parametrize("title", ["Rivertown Ortho", "Caring for your child after tonsil surgery"])
def test_title_of_the_sheet_is_no_limit(title: str):
    assert not lost(f"{title}\n• Eat slowly.", "Eat slowly.")


@pytest.mark.parametrize("item", ["No Brace", "Ice Packs", "Xarelto 10 Mg"])
def test_item_with_nothing_around_it_is_no_clinic(item: str):
    sheet = f"SECOND WEEK\n\nRest\n\n{item}\n\nDrive"
    assert lost(sheet, "SECOND WEEK: Rest", item, "SECOND WEEK: Drive")


def test_advice_in_capitals_below_a_page_number_is_no_clinic():
    sheet = "IF YOU HAVE A DRAIN\nNO HOT TUBS\nPage 1 of 2\nSTOP THE BLOOD THINNER\n\nREST"
    assert lost(sheet, "IF YOU HAVE A DRAIN: NO HOT TUBS", "STOP THE BLOOD THINNER", "REST")


@pytest.mark.parametrize("heading", ["FOR DIABETICS", "COLD PACKS"])
def test_heading_of_the_next_section_is_no_clinic(heading: str):
    sheet = f"SECOND WEEK\n• Drive\n\n{heading}\n\n• Drink water"
    assert not lost(sheet, "SECOND WEEK: Drive", f"{heading}: Drink water")


# What a reviewer does about it


def bath_rewritten_as(text: str) -> GuideVersion:
    version = guide_from("SECOND WEEK\n• Take a bath.", text)
    [line] = version.statements
    line.origin = Origin.clinician
    return version


@pytest.mark.parametrize(
    "after",
    ["Second week: take a bath.", "Take a bath from week 2 on.", "Take a bath after 7 days."],
)
def test_limit_that_a_reviewer_adds_settles_it(after: str):
    assert not limits_lost_in(bath_rewritten_as(after))


def test_other_change_by_a_reviewer_does_not_settle_it():
    assert limits_lost_in(bath_rewritten_as("Take a bath. Enjoy it."))


def test_row_that_a_reviewer_deleted_needs_no_limit():
    assert not lost("SECOND WEEK\n• Take a bath.\n\nDIET\n• Eat slowly.", "Eat slowly.")
