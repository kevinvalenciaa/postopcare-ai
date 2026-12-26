"""A heading that may say what not to do is a don't or a problem to settle, and never a do."""

from __future__ import annotations

import pytest

from core.avoid_rule import is_avoid_line
from core.checks.findings import Kind
from tests.test_check_rules import kinds, line, problems
from tests.test_sheet_tables import lines_of

BANS = [
    "What you can't do",
    "Things you can’t do for 2 weeks:",
    "It is not safe to:",
    "Refrain from:",
    "Stay away from:",
    "Wait 6 weeks before you:",
    "Off-limits activities",
    "Restricted activities",
    "Banned for 6 weeks",
    "Contraindicated:",
    "Please don’t:",
    "Don’t do these until we see you in the office",
    "NO-NO'S AFTER SURGERY",
    "Things to stay away from",
    "Restricted Activities (First 6 Weeks)",
    "AVOID X 6 WKS:",
    "HIP PRECAUTIONS: NEVER",
    "Keep from doing the following",
    "Stay out of:",
    "Put these off for 6 weeks",
    "PUT ON HOLD FOR 6 WEEKS",
    "Not Yet: Wait Until Your Follow-Up",
]
UNCLEAR = [
    "Too soon for:",
    "Your body isn’t ready for:",
    "Save these for later:",
    "Nothing like this for 4 weeks:",
    "Red light",
    "Common mistakes",
    "COMMON MISTAKES",
    "What could hurt your healing",
    "Too soon for",
    "Leave these to someone else for now",
    "What Will Hurt Your Repair",
    "Not yet!",
    "Ask a family member to do these for you:",
    "How to undo your surgeon's hard work",
    "If you do any of these, your incision could open:",
    "Jobs for your helper, rather than you",
    "Keep these out of your routine for 6 weeks",
    "Lifting and straining restrictions after hernia repair",
    "Can raise the pressure in your eye:",
    "Things that may open your cut",
]
HARMLESS = [
    "You may:",
    "Wound care",
    "At home",
    "To prevent constipation:",
    "Preventing Blood Clots",
    "Every day:",
    "Goals",
    "Don't forget to:",
    "Things you don't need to worry about",
    "No restrictions on",
    "Allowed from day 3 on:",
    "In your sling you can still:",
    "If you can't sleep:",
    "Once the numbness wears off",
    "Before you leave the hospital",
    "After your cholecystectomy",
]
in_every_list_style = pytest.mark.parametrize("mark", ["", "• ", "- "], ids=["bare", "•", "-"])


def is_a_problem(text: str) -> bool:
    return Kind.mixed_sides in kinds(line(text))


@pytest.mark.parametrize("heading", BANS)
@in_every_list_style
def test_items_below_a_ban_are_donts(heading: str, mark: str):
    lines = lines_of(f"{heading}\n{mark}Drive\n{mark}Swim in a pool")
    assert all(map(is_avoid_line, lines))
    assert "Drive" in lines[0] and "Swim in a pool" in lines[-1]


@pytest.mark.parametrize("heading", UNCLEAR)
@in_every_list_style
def test_items_below_an_unclear_heading_are_a_problem(heading: str, mark: str):
    [whole] = lines_of(f"{heading}\n{mark}Drive\n{mark}Swim in a pool")
    assert whole == f"{heading}\nDrive\nSwim in a pool"
    assert is_a_problem(whole)


def test_the_problem_names_the_heading():
    [problem] = problems(line("Red light\nDrive\nSwim"))
    assert "whether “Red light” says what to do or what not to do" in problem.message


@pytest.mark.parametrize("heading", HARMLESS)
@in_every_list_style
def test_items_below_a_harmless_heading_are_no_problem(heading: str, mark: str):
    lines = lines_of(f"{heading}\n{mark}Walk every day\n{mark}Take a shower")
    assert not any(map(is_a_problem, lines))


@in_every_list_style
def test_what_nobody_forbids_is_clear_below_any_heading(mark: str):
    lines = lines_of(f"Pearls from our nurses:\n{mark}Drink plenty of water\n{mark}Rest often")
    assert not any(map(is_a_problem, lines))


@pytest.mark.parametrize("gap", ["\n", "\n\n"], ids=["right above", "with a gap"])
@pytest.mark.parametrize("heading", ["Common mistakes", "What will hurt your repair"])
def test_a_table_below_an_unclear_heading_is_a_problem(heading: str, gap: str):
    [whole] = lines_of(f"{heading}{gap}Exercise\tHow often\nSquats\tEvery day")
    assert whole.startswith(heading) and is_a_problem(whole)


def test_a_known_ban_above_rows_in_one_line_is_a_problem():
    assert is_a_problem("Activity restrictions\nDriving\nLifting")


@pytest.mark.parametrize("item", ["Prednisolone, 1 drop 4 times a day", "Billing, 555-0142"])
def test_a_dose_or_a_phone_number_is_clear_below_any_heading(item: str):
    assert not any(map(is_a_problem, lines_of(f"Pearls from our nurses:\n• {item}")))


def test_a_task_is_no_heading_of_the_rows_below_it():
    lines = lines_of("Massage the scar twice a day\nUse silicone sheets at night")
    assert not any(map(is_a_problem, lines))


def test_not_yet_as_an_answer_stays_with_its_question():
    assert lines_of("Can I drive?\nNot yet!\nRest often.") == [
        "Can I drive? Not yet!",
        "Rest often.",
    ]


@pytest.mark.parametrize("item", ["No driving", "Never drive", "Call us first"])
def test_an_item_that_speaks_for_itself_needs_no_clear_heading(item: str):
    assert not any(map(is_a_problem, lines_of(f"Common mistakes:\n{item}")))


@pytest.mark.parametrize("heading", ["Red light", "Too soon for", "Do not"])
def test_items_with_small_letters_are_no_wrapped_sentence(heading: str):
    assert lines_of(f"{heading}\ndrive\nswim")[0].startswith(f"{heading}\ndrive")


def test_a_wrapped_sentence_is_still_one_line():
    sheet = "Do not take a long bath or a hot\nshower until we have seen you."
    assert lines_of(sheet) == [sheet.replace("\n", " ")]


def test_an_item_after_an_empty_line_stays_below_an_unclear_heading():
    assert lines_of("Red light:\nDrive\n\nSwim") == ["Red light:\nDrive\nSwim"]


@pytest.mark.parametrize("item", ["Contact sports", "Go to the gym", "Watch TV", "Get wet"])
@pytest.mark.parametrize("sheet", ["Do not:\n• {}\n• Drive", "✗ {}\n✗ Drive"])
def test_an_activity_is_no_call_for_help(sheet: str, item: str):
    lines = lines_of(sheet.format(item))
    assert len(lines) == 2 and all(map(is_avoid_line, lines))


@pytest.mark.parametrize("title", ["LEE SURGICAL CENTER", "Discharge Instructions: Knee"])
def test_the_title_of_a_sheet_is_no_unclear_heading(title: str):
    lines = lines_of(f"{title}\nDriving\nNo driving for 2 weeks.")
    assert not any(map(is_a_problem, lines))
