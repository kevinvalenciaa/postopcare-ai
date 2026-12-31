"""The question about a line that may be a reason to call the clinic, but doesn't say so clearly."""

import json
from datetime import date
from pathlib import Path

import pytest

from core.checks import Kind, Problem
from core.checks.rules import check_guide
from db.models import ActionLevel, GuideVersion, Origin, Statement, Topic

LINES = json.loads((Path(__file__).parent / "fixtures" / "help_lines.json").read_text("utf-8"))
HIVES = "The office will want to know about hives."


def asked_about(text: str, level: ActionLevel = ActionLevel.none) -> list[Problem]:
    line = Statement(
        position=0, topic=Topic.other, text=text, action_level=level, origin=Origin.clinic
    )
    problems = check_guide(
        GuideVersion(statements=[line]), packet=None, today=date.today()
    ).problems
    return [problem for problem in problems if problem.kind is Kind.warning_level]


def is_a_question(problem: Problem) -> bool:
    return ":unclear:" in problem.key


@pytest.mark.parametrize("text", LINES["unclear"])
def test_line_that_may_be_a_reason_to_call_is_asked_about(text: str):
    assert len(asked_about(text)) == 1


@pytest.mark.parametrize("text", LINES["none"])
def test_plain_advice_raises_no_question(text: str):
    assert not any(map(is_a_question, asked_about(text)))


def test_question_names_the_sentence_it_means():
    [question] = asked_about(f"Rest today. {HIVES} Drink a lot.")
    assert question.words == (HIVES,)


def test_line_that_is_called_normal_is_asked_about():
    assert len(asked_about(HIVES, ActionLevel.normal)) == 1


@pytest.mark.parametrize("level", [ActionLevel.call_clinic, ActionLevel.call_911])
def test_line_on_get_help_is_not_asked_about(level: ActionLevel):
    assert asked_about(HIVES, level) == []


def test_clear_call_that_a_reviewer_took_off_get_help_is_not_asked_about():
    assert asked_about("Give us a ring if your bandage gets soaked.") == []


def test_line_with_a_wrong_action_is_not_asked_about_twice():
    [problem] = asked_about("Severe chest pain is something the surgeon wants to hear about.")
    assert not is_a_question(problem)
