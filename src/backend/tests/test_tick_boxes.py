"""Boxes to tick on a pasted sheet: an answer says what is OK, and a tick alone doesn't."""

from __future__ import annotations

import pytest

from core.avoid_rule import is_avoid_line
from core.checks import Kind
from core.tick_boxes import leaves_its_boxes_open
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


@pytest.mark.parametrize("answers", ["☐ Yes ☒ Not yet", "☐ OK ☑ Not OK", "☐ Allowed ☑ Not allowed"])
def test_other_ways_to_say_no_are_a_dont_too(answers: str):
    [line] = lines_of(f"Driving: {answers}")
    assert "☐" not in line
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


@pytest.mark.parametrize(
    "row", ["□ Drive  ■ Swim", "Activities: □ Drive ■ Swim", "[ ] Drive ■ Swim"]
)
def test_a_filled_square_beside_an_empty_one_is_a_tick(row: str):
    """Alone, a "■" is a bullet."""
    assert Kind.mixed_sides in asks_about(row)
    assert len(lines_of(row)) == 1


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
        "Driving prohibited? ☑ Yes ☐ No",
        "Refrain from driving: ☐ Yes ☑ No for 2 weeks",
        "Cannot drive: ☑ Yes ☐ No",
        "Too soon for swimming: ☑ Yes ☐ No",
        "Defer:\nDriving: ☑ Yes ☐ No",
        "Stay out of the pool: ☐ Yes ☑ No",
    ],
)
def test_an_answer_to_a_ban_is_a_problem_to_settle(sheet: str):
    """ "No" to "Avoid driving" could allow it."""
    assert Kind.mixed_sides in asks_about(sheet)


DRIVING = "Driving: ☑ Yes ☐ No"


@pytest.mark.parametrize(
    "above",
    [
        "Check Yes if the activity is restricted.",
        "Yes means you should not do it.\n\nActivities:",
        "Some activities are not safe yet.\n\nActivities:",
        "You have restrictions.",
        "Restrictions:\nPage 1 of 2",
        "Restrictions\n\nRivertown Orthopedics\nPage 1 of 2\n",
        "Restrictions:\nActivity:",
        "Restrictions\nLifting: no more than 10 pounds.\n\nActivity:",
        "Too soon",
        "Out for now\n\nActivity",
        "Hazards",
        "Needs permission",
        "Needs our OK first:",
        "Watch out for:",
        "Activities to change:",
        "Activities to remove:",
        "Any restrictions? ☑ Yes ☐ No",
    ],
)
def test_a_ticked_yes_is_asked_about_below_anything_that_may_ban_it(above: str):
    sheet = f"{above}\n{DRIVING}"
    assert Kind.mixed_sides in asks_about(sheet)
    assert DRIVING in lines_of(sheet)[-1]


@pytest.mark.parametrize(
    "heading",
    ["Too soon", "On hold", "Say no to", "No-go list", "Mark what the patient must not do"],
)
def test_a_heading_that_sounds_like_a_dont_goes_on_below_the_next_one(heading: str):
    """Unlike "No smoking", which is over below "Activities:"."""
    sheet = f"{heading}\n\nActivity:\n{DRIVING}"
    assert Kind.mixed_sides in asks_about(sheet)
    assert DRIVING in lines_of(sheet)[-1]


def test_a_row_below_the_form_can_say_that_yes_means_no():
    sheet = f"{DRIVING}\n\nX = not allowed"
    assert DRIVING in lines_of(sheet)


@pytest.mark.parametrize(
    "above",
    [
        "Discharge Instructions: Knee Replacement\nRivertown Orthopedics\n\nActivity",
        "Do not:\n• Smoke\n\nActivities:",
        "Call us if you have:\n• Fever\n\nActivity:",
        "Do not lift more than 10 pounds for 2 weeks.\n\nYour activities",
        "Week 1",
    ],
)
def test_a_form_below_its_own_heading_is_read(above: str):
    assert lines_of(f"{above}\n{DRIVING}")[-1].endswith("Driving: Yes")


@pytest.mark.parametrize(
    "question", ["Do you drink alcohol?", "Alcohol use:", "Pain with stairs:", "Blood thinners:"]
)
def test_what_a_patient_does_or_has_is_no_advice(question: str):
    sheet = f"{question} ☑ Yes ☐ No"
    assert Kind.mixed_sides in asks_about(sheet)
    assert lines_of(sheet) == [sheet]


def test_a_ticked_yes_between_two_others_stays_in_a_line():
    sheet = "Driving? ☐ Yes ☑ No\nShoveling? ☑ Yes ☐ No\nGolf? ☐ Yes ☑ No"
    assert lines_of(sheet) == ["Driving? No", "Shoveling? Yes", "Golf? No"]


def test_an_answer_that_looks_like_a_heading_keeps_its_boxes():
    sheet = "Exercise: ☐ Yes ☑ No"
    assert lines_of(sheet) == [sheet]


@pytest.mark.parametrize("time", ["for 2 weeks", "until your visit"])
def test_a_no_with_a_time_takes_no_other_row_into_its_line(time: str):
    sheet = f"Driving: ☐ Yes ☑ No {time}\nShowering: ☑ Yes ☐ No"
    assert lines_of(sheet) == [f"Driving: No {time}", "Showering: Yes"]


@pytest.mark.parametrize(
    "row",
    [
        "Driving: ☐ Yes ☑ No after surgery",
        "Driving: ☐ No ☑ Yes, after 2 weeks",
        "Driving: ☐ No ☑ Yes, only short trips",
    ],
)
def test_an_answer_that_may_head_the_next_rows_keeps_its_boxes(row: str):
    sheet = f"{row}\nLifting: ☐ Yes ☑ No"
    assert Kind.mixed_sides in asks_about(sheet)
    assert lines_of(sheet) == [row, "Lifting: No"]


@pytest.mark.parametrize(
    "row",
    [
        "Sports: too soon",
        "Sports: later",
        "Sports: No 2 weeks",
        "Exercise: ☐ Yes ☑ No",
        "Alcohol: ☐ Yes ☑ No for 6 weeks",
        "Sports: ☑ Yes ☐ No, after 2 weeks",
    ],
)
@pytest.mark.parametrize("gap", ["\n", "\n\n"])
def test_an_answer_stays_with_the_list_below_it_that_it_may_ban(row: str, gap: str):
    sheet = f"{row}{gap}• Soccer\n• Running"
    assert Kind.mixed_sides in asks_about(sheet)
    assert lines_of(sheet) == [f"{row}\nSoccer\nRunning"]


@pytest.mark.parametrize(
    "answers",
    [
        *("○ Yes ● No", "__ Yes _X_ No", "Yes __ No _X_", "[  ] Yes [ X ] No", "{ } Yes {x} No"),
        "\n○ Yes\n● No",
    ],
)
def test_a_typed_form_is_read_as_one_with_boxes(answers: str):
    assert lines_of(f"Driving: {answers}") == ["Driving: No"]


@pytest.mark.parametrize(
    "answers",
    ["○ Y ● N", "__ Y _X_ N", "○ Yes ● Later", "{ } Yes {x} Later", "☐ Yes ☑ Too soon"],
)
def test_an_answer_that_is_not_read_keeps_its_row_whole(answers: str):
    sheet = f"Activities:\nSitting in a car {answers}\nPickleball {answers}"
    assert Kind.mixed_sides in asks_about(sheet)
    first, second = lines_of(sheet)
    assert "☑" in first and "☑" in second


@pytest.mark.parametrize(
    "answers", ["<x> Yes < > No", "Yes / No", "(Yes) No", "• Yes • No", "\n< > Yes\n<x> No"]
)
def test_marks_that_nobody_can_read_are_a_problem_to_settle(answers: str):
    assert Kind.mixed_sides in asks_about(f"Driving: {answers}")


@pytest.mark.parametrize(
    "row", ["Driving: Y N (circle one)", "Walking: [Y] N", "Walking: (Y) / N after 2 weeks"]
)
def test_a_y_and_an_n_are_a_problem_to_settle(row: str):
    assert Kind.mixed_sides in asks_about(row)


def test_initials_are_no_choice():
    assert Kind.mixed_sides not in asks_about("Call our office in Albany, N.Y.")


def test_a_no_behind_a_yes_is_no_choice():
    assert not leaves_its_boxes_open("Walking: Yes, no stairs")


def test_a_ban_that_is_no_heading_leaves_the_answers_below_it_alone():
    sheet = "No smoking\n\nActivities:\nWalking: ☑ Yes ☐ No"
    assert lines_of(sheet)[-1].endswith("Walking: Yes")


@pytest.mark.parametrize("question", ["May drive", "Cleared to drive"])
def test_a_ticked_no_to_a_permission_is_a_dont(question: str):
    [line] = lines_of(f"{question}: ☐ Yes ☑ No for 2 weeks")
    assert line == f"{question}: No for 2 weeks"
    assert is_avoid_line(line)


@pytest.mark.parametrize("question", ["OK to drive", "You can drive", "Allowed to drive"])
def test_a_ticked_no_is_never_read_as_something_to_do(question: str):
    sheet = f"{question}: ☐ Yes ☑ No for 2 weeks"
    assert Kind.mixed_sides in asks_about(sheet)
    assert lines_of(sheet) == [sheet]


@pytest.mark.parametrize("last", ["N/A", "Not yet", "OK"])
def test_boxes_behind_their_answers_stay_if_the_last_one_has_none(last: str):
    sheet = f"Driving: Yes ☐ No ☑ {last}"
    assert Kind.mixed_sides in asks_about(sheet)
    assert lines_of(sheet) == [sheet]


@pytest.mark.parametrize("ticked", ["(x)", "(X)", "[x]", "☑"])
def test_a_ticked_item_never_loses_its_box(ticked: str):
    sheet = f"( ) Drive\n( ) Swim\n{ticked} Play golf\n{ticked} Walk"
    assert lines_of(sheet) == [sheet]
    assert Kind.mixed_sides in asks_about(sheet)


@pytest.mark.parametrize("last", ["• Golf", "3. Golf"])
def test_an_item_without_a_box_stays_with_those_above_it(last: str):
    [line] = lines_of(f"Do not:\n☐ Drive\n☑ Swim\n{last}")
    assert "Golf" in line


def test_an_empty_box_in_brackets_does_not_drop_its_item():
    sheet = "( ) Driving\n(x) Swimming\n( ) Golf\n( ) Walking\n\nDrink water."
    assert "( ) Driving" in "\n".join(lines_of(sheet))


def test_words_behind_another_answer_than_the_ticked_one_keep_the_boxes():
    sheet = "Driving: ☑ Yes ☐ No, not until your visit"
    assert lines_of(sheet) == [sheet]


@pytest.mark.parametrize("box", ["☐", "☑"])
def test_a_list_whose_boxes_are_all_alike_has_no_problem(box: str):
    sheet = f"{box} Fill your prescription\n{box} Take a short walk every hour"
    assert Kind.mixed_sides not in asks_about(sheet)
