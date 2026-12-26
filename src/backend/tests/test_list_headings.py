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
]
HARMLESS = ["You may:", "Wound care", "At home", "To prevent constipation:", "Every day:", "Goals"]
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


@pytest.mark.parametrize("item", ["No driving", "Never drive", "Call us first"])
def test_an_item_that_speaks_for_itself_needs_no_clear_heading(item: str):
    assert not any(map(is_a_problem, lines_of(f"Common mistakes:\n{item}")))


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
