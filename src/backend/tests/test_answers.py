"""Rows that say "yes" or "no" with a word or a sign, and never the opposite."""

from __future__ import annotations

import pytest

from core.avoid_rule import is_avoid_line
from core.checks.findings import Kind
from tests.test_check_rules import kinds, line
from tests.test_sheet_tables import lines_of


def is_a_problem(text: str) -> bool:
    return Kind.mixed_sides in kinds(line(text))


# Answers behind their question


@pytest.mark.parametrize(
    "row",
    [
        "Driving: No",
        "Drive: No",
        "Use a heating pad: Not OK",
        "Climb ladders not ok",
        "Driving a car: No",
        "Lifting over 10 lb: NO",
        "Hot tub: Not yet",
        "Driving - No",
        "Driving (no)",
        "Driving? No",
        "Driving: No, not until your visit.",
        "Driving: No until your visit",
        "Can I drive? No.",
        "Can I drive? Not until you stop taking opioid pills.",
    ],
)
def test_a_no_and_the_yes_below_it_are_two_lines(row: str):
    banned, allowed = lines_of(f"{row}\nWalking: Yes")
    assert (banned, allowed) == (row, "Walking: Yes")
    assert is_avoid_line(banned) and not is_avoid_line(allowed)


@pytest.mark.parametrize("time", ["for 2 weeks", "until your visit", "x 2 weeks"])
def test_a_no_with_a_time_does_not_take_in_the_step_below_it(time: str):
    assert lines_of(f"Driving: No {time}\nEat soft foods.") == [
        f"Driving: No {time}",
        "Eat soft foods.",
    ]


@pytest.mark.parametrize(
    "ok",
    [
        "Work: OK after 1 week",
        "Work: fine after 2 days",
        "Activity: OK after 2 weeks",
        "Light activity: OK after 2 weeks",
        "After 2 weeks: OK",
    ],
)
@pytest.mark.parametrize("no", ["No for 6 weeks", "not until your visit", "off limits for 6 weeks"])
@pytest.mark.parametrize("below", ["", "\nSwimming: No", "\nEat well."])
def test_a_no_is_no_part_of_the_ok_above_it(ok: str, no: str, below: str):
    lines = lines_of(f"{ok}\nLifting: {no}{below}")
    assert f"Lifting: {no}" in lines


@pytest.mark.parametrize("ok", ["Activity OK after 2 weeks", "OK after 2 weeks:"])
def test_a_no_is_no_part_of_an_ok_without_a_colon(ok: str):
    assert "Lifting: No for 6 weeks" in lines_of(f"{ok}\nLifting: No for 6 weeks")


@pytest.mark.parametrize("dont", ["Do not lift.", "No lifting.", "Avoid lifting."])
def test_a_dont_is_no_part_of_the_ok_above_it(dont: str):
    ok = "Work: OK after 1 week"
    assert lines_of(f"{ok}\n{dont}") == [ok, dont]


@pytest.mark.parametrize("sign", ["You can't drink for 12 hours", "No bowel movement for 3 days"])
def test_a_warning_sign_that_sounds_like_a_dont_stays_below_its_heading(sign: str):
    assert lines_of(f"Call us if:\n{sign}") == [f"Call us if: {sign}"]


def test_a_yes_is_no_part_of_the_ok_to_something_else():
    ok = "Work: OK after 1 week"
    assert lines_of(f"{ok}\nLifting: Yes") == [ok, "Lifting: Yes"]


@pytest.mark.parametrize("below", ["Lifting: Yes", "• Lifting"])
def test_an_ok_to_a_group_keeps_its_time_above_what_it_allows(below: str):
    ok = "Activity: OK after 2 weeks"
    assert lines_of(f"{ok}\n{below}") == [f"{ok}: {below.removeprefix('• ')}"]


@pytest.mark.parametrize(
    "ok",
    [
        "Light activity: OK after 2 weeks",
        "Normal daily activities: OK after 2 weeks",
        "Normal diet: OK after 2 days",
        "Light exercise – OK after 3 weeks",
    ],
)
def test_an_ok_to_a_kind_of_group_keeps_its_time_too(ok: str):
    assert lines_of(f"{ok}\nLifting: Yes") == [f"{ok}: Lifting: Yes"]


@pytest.mark.parametrize("limit", ["Week 1:", "For the first 2 weeks:"])
def test_a_no_keeps_the_time_above_it(limit: str):
    assert lines_of(f"{limit}\nDriving: No") == [f"{limit} Driving: No"]


def test_a_no_still_opens_the_list_below_it():
    assert lines_of("Activity: No\n• driving\n• lifting") == [
        "Activity: No: driving",
        "Activity: No: lifting",
    ]


def test_a_yes_ends_the_list_of_a_no():
    assert lines_of("No\nDriving\nYes\nWalking") == ["No: Driving", "Yes: Walking"]


def test_an_answer_under_a_heading_stands_alone():
    sheet = "What you should know:\nDriving: No\nWalking: Yes"
    assert lines_of(sheet) == ["Driving: No", "Walking: Yes"]


def test_a_no_to_something_unknown_is_a_problem():
    assert is_a_problem("Pets in bed: No")


@pytest.mark.parametrize("row", ["Drain: No", "Allergies: No", "Walking: Yes", "Shower: OK"])
def test_an_answer_that_forbids_nothing_is_no_problem(row: str):
    assert not is_a_problem(row)


@pytest.mark.parametrize(
    "sentence",
    [
        "Swimming is not OK.",
        "Driving is not allowed.",
        "Hot tubs are not safe.",
        "Swimming is not OK for 2 weeks.",
        "Swimming isn’t OK until your visit.",
        "Chew gum isn't safe.",
    ],
)
def test_a_no_to_an_activity_in_a_sentence_is_a_dont(sentence: str):
    assert is_avoid_line(sentence)
    assert not is_a_problem(sentence)


@pytest.mark.parametrize(
    "sentence",
    [
        "Driving is allowed and swimming is not OK.",
        "Pain with walking is not OK.",
        "Not walking is not OK.",
        "Pain with walking isn’t OK.",
        "Baths and swimming are not OK for 2 weeks.",
    ],
)
def test_a_no_behind_more_than_an_activity_is_still_a_problem(sentence: str):
    assert is_a_problem(sentence)


@pytest.mark.parametrize("no", ["is not", "isn't"])
@pytest.mark.parametrize(
    "sentence",
    [
        "Driving when you take opioids {} safe.",
        "Swimming until your visit {} OK.",
        "Lying flat if you feel sick {} allowed.",
    ],
)
def test_a_no_behind_a_condition_never_stands_under_do_without_a_question(sentence: str, no: str):
    text = sentence.format(no)
    assert is_avoid_line(text) or is_a_problem(text)


@pytest.mark.parametrize(
    "sentence",
    [
        "Use a walker if walking isn't safe.",
        "Stay home because driving isn't allowed.",
        "Rest whenever walking isn't safe.",
        "Rest though walking isn't allowed.",
        "Rest in case walking isn't safe.",
        "Rest once walking isn't safe.",
    ],
)
def test_an_instruction_with_a_no_in_its_reason_is_a_problem(sentence: str):
    assert not is_avoid_line(sentence)
    assert is_a_problem(sentence)


@pytest.mark.parametrize("no", ["is not", "isn't"])
@pytest.mark.parametrize("call", ["Call us if", "Tell your surgeon when", "Call 911 if"])
def test_a_reason_to_get_help_rules_nothing_out(call: str, no: str):
    assert not is_a_problem(f"{call} walking {no} safe.")


@pytest.mark.parametrize(
    "text", ["Emergency room: No", "Call us if you feel sick, pets in bed: No"]
)
def test_a_no_beside_a_request_for_help_is_still_a_problem(text: str):
    assert is_a_problem(text)


@pytest.mark.parametrize("no", ["is not", "isn't"])
@pytest.mark.parametrize(
    "request_and_dont",
    [
        "Call us if you feel sick and driving {} allowed.",
        "Call us if you feel sick but alcohol {} safe.",
        "Call us if bleeding and driving {} allowed.",
        "Call if fever but alcohol {} safe.",
        "Call us if bleeding driving {} allowed.",
        "Call us if walking {} safe and driving {} allowed.",
        "Driving {} allowed so call us if walking {} safe.",
    ],
)
def test_a_dont_in_one_sentence_with_a_request_for_help_is_a_problem(
    request_and_dont: str, no: str
):
    assert is_a_problem(request_and_dont.replace("{}", no))


@pytest.mark.parametrize("no", ["is not", "isn't"])
def test_a_reason_is_only_clear_behind_a_dont(no: str):
    assert not is_a_problem(f"Do not drink alcohol. It {no} safe.")
    assert is_a_problem(f"Take your pills with food. It {no} safe.")


NOT_OK = [
    f"{thing} {no} {ok}"
    for thing in ["Driving", "Alcohol", "Chew gum"]
    for no in ["is not", "isn't", "isn’t"]
    for ok in ["allowed", "OK", "safe", "OK yet"]
]
STEPS = ["Take your pills with food.", "Rest. Drink water.", "Take a taxi."]


@pytest.mark.parametrize("step", STEPS)
@pytest.mark.parametrize("dont", NOT_OK)
def test_a_dont_in_front_of_a_step_is_a_problem(dont: str, step: str):
    assert is_a_problem(f"{dont}. {step}")


@pytest.mark.parametrize("step", STEPS)
@pytest.mark.parametrize("dont", NOT_OK)
def test_a_dont_behind_a_step_is_a_problem(dont: str, step: str):
    assert is_a_problem(f"{step} {dont}.")


@pytest.mark.parametrize("break_", ["; ", " – ", " — ", " - ", " -- ", "—", "–"])
@pytest.mark.parametrize("dont", NOT_OK)
def test_a_dont_and_a_step_in_one_sentence_are_a_problem(dont: str, break_: str):
    assert is_a_problem(f"{dont}{break_}use a taxi.")
    assert is_a_problem(f"Use a taxi{break_}{dont}.")


@pytest.mark.parametrize(
    "sentence",
    [
        "Driving is not allowed, take a taxi.",
        "Driving has to wait, so take a taxi.",
        "Driving is off limits – use a taxi.",
        "Driving is forbidden and take a taxi instead.",
    ],
)
def test_a_step_behind_any_ban_is_a_problem(sentence: str):
    assert is_a_problem(sentence)


def test_a_ban_with_only_its_time_behind_it_is_no_problem():
    assert not is_a_problem("Driving has to wait until your visit.")


@pytest.mark.parametrize(
    "rest", ["for 2 weeks", "until your visit", "while you take opioids", "if you feel dizzy"]
)
@pytest.mark.parametrize("no", ["is not", "isn't"])
def test_a_dont_with_a_time_or_a_case_beside_a_step_is_a_problem(no: str, rest: str):
    assert is_a_problem(f"Alcohol {no} safe {rest}. Drink water instead.")
    assert is_a_problem(f"Alcohol {no} safe {rest}—drink water instead.")


@pytest.mark.parametrize(
    "text",
    [
        "Day 1 - alcohol isn't safe—take your pills with food.",
        "Week 2: Driving isn't OK; week 3: You may drive.",
        "It isn't safe to drive. Use a taxi.",
        "It is not safe to drive -- you may walk.",
        "Alcohol isn't safe with opioids—drink water instead.",
        "Call us if you have a fever – driving is not allowed.",
    ],
)
def test_a_dont_in_any_place_beside_a_step_is_a_problem(text: str):
    assert is_a_problem(text)


@pytest.mark.parametrize("no", ["is not", "isn't"])
@pytest.mark.parametrize(
    "rest",
    [
        ". Smoking is not allowed.",
        "; smoking is not allowed.",
        " – no biking.",
        " for 2–3 weeks.",
        " – it can hurt you.",
    ],
)
def test_a_dont_without_a_step_is_no_problem(no: str, rest: str):
    assert not is_a_problem(f"Driving {no} safe{rest}")


@pytest.mark.parametrize("rest", ["", " for 2 weeks", " until your visit"])
@pytest.mark.parametrize("no", ["is not", "isn't"])
def test_a_dont_in_front_of_what_the_clinic_does_is_still_a_dont(no: str, rest: str):
    assert is_avoid_line(f"Driving {no} allowed{rest}. We will tell you when.")


def test_two_answers_in_one_row_are_a_table_that_lost_its_columns():
    assert is_a_problem("Driving No Yes")


@pytest.mark.parametrize("dash", ["-", "–", "—"])
def test_a_dash_between_numbers_does_not_end_a_dont(dash: str):
    assert is_avoid_line(f"Do not take a bath for 10 {dash} 14 days.")


# Signs on rows of their own


def test_one_answer_above_more_items_counts_for_each():
    lines = lines_of("no\nDrive\nReturn to work\nyes\nWalk")
    assert lines == ["no: Drive", "no: Return to work", "yes: Walk"]


def test_a_line_with_both_answers_in_front_is_a_problem():
    assert is_a_problem("No: Drive\nYes: Walk")


@pytest.mark.parametrize("gap", ["\n", "\n\n"], ids=["close", "with empty lines"])
def test_signs_that_come_first_belong_to_the_row_below(gap: str):
    assert lines_of(gap.join(["✗", "Drive", "✓", "Walk"])) == ["✗ Drive", "Walk"]


@pytest.mark.parametrize("gap", ["\n", "\n\n"], ids=["close", "with empty lines"])
@pytest.mark.parametrize(
    ("no", "yes", "lines"),
    [
        ("✗", "✓", ["Drive ✗", "Walk ✓"]),
        ("No", "Yes", ["Drive: No", "Walk: Yes"]),
        ("Not OK", "OK", ["Drive: Not OK", "Walk: OK"]),
    ],
)
def test_signs_that_come_last_belong_to_the_row_above(
    no: str, yes: str, lines: list[str], gap: str
):
    assert lines_of(gap.join(["Drive", no, "Walk", yes])) == lines
    assert [is_avoid_line(each) for each in lines] == [True, False]


@pytest.mark.parametrize(
    "sheet",
    [
        "Drive\n✗\nWalk\n✓\nShower",
        "✓\nWalk\n✗\nDrive\n✓",
        "Walk every day\n✗\nDrive\nSwim",
        "Drive\nSwim\n✗",
        "Driving\nNo\nWalking\nYes\nShowering",
        "Drive\nNot OK\nWalk\nOK\nSwim",
        "Shower\n✓\nUse a heating pad",
    ],
)
def test_signs_that_could_belong_to_either_row_are_a_problem(sheet: str):
    assert lines_of(sheet) == [sheet]
    assert is_a_problem(sheet)


def test_a_subject_with_a_sign_behind_it_is_a_line_and_no_heading():
    assert lines_of("Driving ✗\nWalking ✓") == ["Driving ✗", "Walking ✓"]


def test_rows_after_an_empty_line_stay_with_unclear_signs():
    sheet = "Walk every day\n✗\nDrive\n\nSwim"
    assert lines_of(sheet) == ["Walk every day\n✗\nDrive\nSwim"]


@pytest.mark.parametrize("gap", ["\n", "\n\n"], ids=["close", "with empty lines"])
@pytest.mark.parametrize("text", ["Keep the bandage dry.", "Wound care"])
def test_a_text_below_signs_does_not_make_them_unclear(text: str, gap: str):
    lines = lines_of(gap.join(["Drive", "✗", "Walk", "✓", text]))
    assert lines[:2] == ["Drive ✗", "Walk ✓"]


def test_ticks_can_be_the_bullets_above_each_item():
    sheet = "Tips from our nurses\n✓\nKeep the bandage dry\n✓\nWash your hands"
    assert not any(map(is_a_problem, lines_of(sheet)))


@pytest.mark.parametrize("heading", ["ACTIVITY", "First 2 weeks:", "Going Home After Surgery"])
def test_a_heading_above_signs_does_not_make_them_unclear(heading: str):
    lines = lines_of(f"{heading}\n✗\nDrive\n✓\nWalk")
    assert not any(map(is_a_problem, lines))
    assert is_avoid_line(lines[0]) and "Drive" in lines[0]


@pytest.mark.parametrize("text", ["Drive ✓ Walk", "✗ Drive þ Walk"])
def test_a_tick_between_words_is_a_problem(text: str):
    assert is_a_problem(text)


@pytest.mark.parametrize("text", ["✓ Walk ✓ Shower", "Walk ✓ Shower ✓", "Safe: ✓ Walk"])
def test_ticks_that_all_come_first_or_last_are_clear(text: str):
    assert not is_a_problem(text)


# Lists with an empty line below every item


def test_a_sentence_after_a_spaced_list_of_donts_is_a_problem():
    sheet = "Avoid:\n\nDriving\n\nSwimming\n\nWalk every day."
    assert lines_of(sheet) == ["Avoid:\nDriving\nSwimming\nWalk every day."]
    assert is_a_problem("Avoid:\nDriving\nSwimming\nWalk every day.")
