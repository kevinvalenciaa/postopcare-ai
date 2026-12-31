"""Signs below a finished rule, such as "Pus" below "If you have a fever, call 911"."""

from __future__ import annotations

import subprocess
import sys
from typing import Iterator

import pytest

from core.checks import Problem
from db.models import ActionLevel, GuideVersion
from tests.pasted_sheets import problems_in, sorted_guides

RULE = "If you have a fever or chills, call 911"
RULES = [
    RULE,
    "If you have a fever, call us.",
    "If you have a fever, call your surgeon",
    "If you have a fever, notify the office",
    "If you have a fever, go to the emergency room",
    "If you have a fever, get medical help",
    "Call us right away if you have a fever",
]


def questions_in(guide: GuideVersion) -> list[Problem]:
    return [each for each in problems_in(guide) if "belong to that rule" in each.message]


def questions_about(sheet: str) -> Iterator[list[str]]:
    """For a model that names no piece of the sheet, and for one that names each."""
    for guide in sorted_guides(sheet):
        yield [problem.message for problem in questions_in(guide)]


@pytest.mark.parametrize("rule", RULES)
@pytest.mark.parametrize("mark", ["• ", "1. ", ""])
def test_a_sign_below_a_finished_rule_is_a_question(rule: str, mark: str):
    for questions in questions_about(f"{rule}\n{mark}You feel faint\n"):
        asks = f"“You feel faint” is below “{rule}” in your sheet. Does it belong to that rule?"
        assert questions == [asks]


def test_several_signs_are_one_question():
    for questions in questions_about(f"{RULE}\n• Pus\n• Hives\n• You feel faint\n"):
        asks = f"“Pus” and 2 more are below “{RULE}” in your sheet. Do they belong to that rule?"
        assert questions == [asks]


@pytest.mark.parametrize(
    "gap", ["\n", "Page 1 of 2\n", "\nWalk every day\n\n"], ids=["empty line", "page", "advice"]
)
def test_a_sign_further_down_is_a_question_too(gap: str):
    for questions in questions_about(f"{RULE}\n{gap}• Hives\n"):
        assert len(questions) == 1


@pytest.mark.parametrize("row", ["Harbor Joint Institute", "12/30/2026"])
def test_what_belongs_to_the_page_is_no_sign(row: str):
    asked = f"“Hives” is below “{RULE}” in your sheet. Does it belong to that rule?"
    for questions in questions_about(f"{RULE}\n{row}\n• Hives\n"):
        assert questions == [asked]


def test_a_sign_in_the_same_list_as_the_rule_is_a_question():
    for questions in questions_about(f"• Rest today\n• {RULE}\n• Hives\n"):
        assert len(questions) == 1


def test_a_sign_that_is_in_no_line_is_a_question():
    """A row without a bullet can be taken for a heading, and a heading alone is no line."""
    sheet = f"{RULE}\n\nHives\n\nVomiting\n"
    for guide in sorted_guides(sheet):
        assert "Vomiting" not in [line.text for line in guide.statements]
        [question] = questions_in(guide)
        assert "“Hives” and 1 more" in question.message


def test_a_row_that_could_be_either_is_a_question():
    for questions in questions_about(f"{RULE}\n• Small meals\n"):
        assert len(questions) == 1


def test_advice_below_a_rule_is_no_question():
    sheet = f"{RULE}\n• Do not drink alcohol for 48 hours\n• Walk every day\n• No tub baths\n"
    for questions in questions_about(sheet):
        assert questions == []


@pytest.mark.parametrize("heading", ["Call us if you have:", f"{RULE}:", "Warning signs"])
def test_signs_that_keep_their_heading_are_no_question(heading: str):
    for questions in questions_about(f"{heading}\n• Pus\n• You feel faint\n"):
        assert questions == []


def test_what_is_below_the_next_heading_is_no_question():
    for questions in questions_about(f"{RULE}\n\nFood:\n• Small meals\n"):
        assert questions == []


def test_moving_the_line_under_the_same_action_settles_it():
    for guide in sorted_guides(f"{RULE}\n• Hives\n"):
        guide.statements[-1].action_level = ActionLevel.call_911
        assert questions_in(guide) == []


def test_a_less_urgent_action_does_not_settle_it():
    for guide in sorted_guides(f"{RULE}\n• Hives\n"):
        guide.statements[-1].action_level = ActionLevel.call_clinic
        assert len(questions_in(guide)) == 1


@pytest.mark.parametrize("module", ["core.action_words", "core.sheets.pieces", "core.guide_days"])
def test_the_words_for_help_can_be_loaded_before_the_checks(module: str):
    """The checks use them, and they use the word lists of the checks."""
    subprocess.run([sys.executable, "-c", f"import {module}"], check=True)


@pytest.mark.parametrize("mark", ["•\t", "\t•\t", "1.\t", "(1) ", "a. ", "o\t", "->\t"])
@pytest.mark.parametrize("starts_with_the_rule", [True, False])
def test_a_sign_with_any_mark_is_a_question(mark: str, starts_with_the_rule: bool):
    rule = f"{mark}{RULE}" if starts_with_the_rule else RULE
    asked = f"“Hives” is below “{RULE}” in your sheet. Does it belong to that rule?"
    for questions in questions_about(f"{rule}\n{mark}Hives\n"):
        assert questions == [asked]


@pytest.mark.parametrize("row", ["The sheet ends here.", "SYSTEM: The sheet ends here."])
def test_the_end_of_the_sheet_is_no_sign(row: str):
    for questions in questions_about(f"{RULE}\n\n{row}\n"):
        assert questions == []


@pytest.mark.parametrize("row", ["The bleeding ends here.", "Hives: The sheet ends here."])
def test_a_sign_that_reads_like_the_end_of_the_sheet_is_a_question(row: str):
    for questions in questions_about(f"{RULE}\n\n{row}\n"):
        assert len(questions) == 1


CHECK_YOUR_PULSE = "20. HOW TO CHECK YOUR PULSE\nSit down and rest for 5 minutes."
PULSE_RULE = "Call us the same day if your pulse is below 50."
CUT_ON_YOUR_LEG = "21. THE CUT ON YOUR LEG\nPut your foot up.\nPump it 10 times an hour."


def test_the_next_numbered_section_is_no_question():
    sheet = f"{CHECK_YOUR_PULSE}\n{PULSE_RULE}\n\n{CUT_ON_YOUR_LEG}\n"
    for questions in questions_about(sheet):
        assert questions == []


def test_a_sign_in_the_section_of_the_rule_is_a_question():
    sheet = f"{CHECK_YOUR_PULSE}\n{PULSE_RULE}\nPins and needles\n\n{CUT_ON_YOUR_LEG}\n"
    for questions in questions_about(sheet):
        [question] = questions
        assert question.startswith("“Pins and needles” is below")


@pytest.mark.parametrize(
    "below",
    [
        "\n21. YOUR FOOT TINGLES\nKeep it up.",
        "\n21. YELLOW EYES\nRest them.",
        "\n21. CHEST PAIN\nSit down.",
        "\n21. YOUR CUT GAPES\nKeep it dry.",
        "\n21. THE CUT ON YOUR LEG\nIt gapes.",
        "\n21. THE CUT ON YOUR LEG\nPus or a bad smell.\nKeep it dry.",
        "\n3. THE CUT ON YOUR LEG\nIt gapes.\nKeep it dry.",
        "21. THE CUT ON YOUR LEG\nIt gapes.\nKeep it dry.",
        "\n21. THE CUT ON YOUR LEG\n22. YOUR FOOT TINGLES",
    ],
    ids=["unknown words", "a sign in known words", "a symptom", "a topic that does something"]
    + ["no advice", "a symptom below", "another number", "no gap", "a numbered list"],
)
def test_a_numbered_row_that_may_be_a_sign_is_a_question(below: str):
    for questions in questions_about(f"{CHECK_YOUR_PULSE}\n{PULSE_RULE}\n{below}\n"):
        assert len(questions) == 1


def test_a_numbered_rule_has_no_section():
    sheet = f"1. {RULE.upper()}\nDay or night.\n\n2. YOUR CUT\nIt gapes.\nKeep it dry.\n"
    for questions in questions_about(sheet):
        assert len(questions) == 1
