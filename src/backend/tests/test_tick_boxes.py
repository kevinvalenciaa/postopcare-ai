"""Boxes to tick on a pasted sheet: an answer says what is OK, and a tick alone doesn't."""

from __future__ import annotations

import pytest

from core.avoid_rule import is_avoid_line
from core.checks import Kind
from tests.pasted_sheets import problems_in, sorted_guides
from tests.test_sheet_tables import lines_of


def asks_about(sheet: str) -> set[Kind]:
    """What a reviewer is asked, whichever way the model sorts the sheet."""
    asked = [{problem.kind for problem in problems_in(guide)} for guide in sorted_guides(sheet)]
    return set.intersection(*asked)


@pytest.mark.parametrize(
    "row",
    [
        "Driving: ☐ Yes ☑ No",
        "Driving ☐ Yes ☑ No",
        "Driving: Yes ☐ No ☑",
        "Driving: [ ] Yes [x] No",
        "Driving: □ Yes ■ No",
        "Driving: ☐ Yes / ☑ No",
        "Driving:\n☐ Yes\n☑ No",
    ],
)
def test_a_ticked_no_is_a_dont(row: str):
    [line] = lines_of(row)
    assert line == "Driving: No"
    assert is_avoid_line(line)


def test_a_ticked_yes_is_what_is_allowed():
    assert lines_of("Driving: ☑ Yes ☐ No") == ["Driving: Yes"]


def test_the_words_behind_the_ticked_answer_stay_with_it():
    sheet = "Driving: ☐ Yes ☑ No, not until your visit."
    assert lines_of(sheet) == ["Driving: No, not until your visit."]


def test_every_question_of_a_form_has_its_own_answer():
    sheet = "Driving: ☐ Yes ☑ No\nWalking: ☑ Yes ☐ No\nBaths: ☐ Yes ☑ No"
    assert lines_of(sheet) == ["Driving: No", "Walking: Yes", "Baths: No"]


@pytest.mark.parametrize(
    "sheet",
    [
        "☑ Driving ☐ Walking",
        "Driving ☑ Walking ☐",
        "[x] Driving [ ] Walking",
        "☑ Driving\n☐ Walking",
        "Activities:\n☑ Driving\n☐ Walking",
        "Diet: ☑ Regular ☐ Low salt",
        "Driving: ☐ Yes ☐ No",
        "Driving: ☑ Yes ☑ No",
    ],
)
def test_ticked_and_empty_boxes_are_a_problem_to_settle(sheet: str):
    assert Kind.mixed_sides in asks_about(sheet)


def test_nobody_reads_only_the_ticked_half_of_a_list():
    assert lines_of("☑ Driving\n☐ Walking") == ["☑ Driving\n☐ Walking"]


@pytest.mark.parametrize(
    "sheet",
    [
        "Avoid driving: ☐ Yes ☑ No",
        "Restrictions:\nDriving: ☑ Yes ☐ No",
        "Restrictions:\nWeek 1:\nDriving: ☑ Yes ☐ No",
        "Restrictions\n\nWeek 1\nLifting: ☐ Yes ☑ No\nDriving:\n☑ Yes\n☐ No",
        "No driving: ☐ Yes ☑ No",
    ],
)
def test_an_answer_to_a_ban_is_a_problem_to_settle(sheet: str):
    """ "No" to "Avoid driving" could allow it."""
    assert Kind.mixed_sides in asks_about(sheet)


def test_a_ban_that_is_no_heading_leaves_the_answers_below_it_alone():
    sheet = "No smoking\n\nActivities:\nWalking: ☑ Yes ☐ No"
    assert lines_of(sheet)[-1].endswith("Walking: Yes")


def test_words_behind_another_answer_than_the_ticked_one_keep_the_boxes():
    sheet = "Driving: ☑ Yes ☐ No, not until your visit"
    assert lines_of(sheet) == [sheet]


@pytest.mark.parametrize("box", ["☐", "☑"])
def test_a_list_whose_boxes_are_all_alike_has_no_problem(box: str):
    sheet = f"{box} Fill your prescription\n{box} Take a short walk every hour"
    assert Kind.mixed_sides not in asks_about(sheet)
