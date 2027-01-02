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


@pytest.mark.parametrize(
    "text",
    [
        "Come back with any redness.",
        "Report back if you have a rash.",
        "Bring your child back right away if she won't drink.",
        "Return after 24 hours if you can't pee.",
        "Come back after 2 days if the bleeding hasn't stopped.",
        "If your toes turn blue, come straight back.",
        "Hurry back if you have shaking chills.",
        "Move your visit up if the wound smells.",
        "Have someone look at it if it smells bad.",
        "Have someone drive you home, or back if you faint.",
        "Have someone stay with you and bring you back if you faint.",
        "Bring your mother back if she gets confused.",
        "Don't stay home if you have shortness of breath.",
        "Drive back if it bleeds again.",
        "Until your visit, come back with any redness.",
        "Let your driver bring you back if you throw up.",
    ],
)
def test_going_for_help_without_naming_anyone_is_asked_about(text: str):
    [question] = asked_about(text)
    assert is_a_question(question)


@pytest.mark.parametrize(
    "text",
    [
        "Come back in 2 weeks for your stitches.",
        "Come back in 10 days to have your stitches out.",
        "Return in 7 days to check the swelling.",
        "Bring your child back in 1 week for a check.",
        "Return to sports after 6 weeks if you have no pain.",
        "Go back to bed if you feel dizzy.",
        "Go back to clear liquids if you throw up.",
        "Have someone help you if you feel weak.",
        "Have someone drive you home if you feel dizzy.",
        "Slow down if the pain comes back.",
        "Take them off if your toes feel numb.",
        "Take your child's temperature if she feels hot.",
        "Can I type? Yes, after 2 days if it does not hurt.",
        "Strong pain pills only if those don't help.",
        "Nap if you want, but not so much that you can't sleep at night.",
    ],
)
def test_planned_visits_and_care_at_home_are_not_asked_about(text: str):
    assert not any(map(is_a_question, asked_about(text)))


LABELS = ["You may:", "Activity: for 2 weeks:", "Follow-up:"]


@pytest.mark.parametrize("label", LABELS)
@pytest.mark.parametrize(
    "text",
    [
        "Come back with any redness.",
        "Head back if the cut opens.",
        "Drive your child back if the cut opens.",
    ],
)
def test_going_for_help_behind_a_label_is_asked_about(label: str, text: str):
    [question] = asked_about(f"{label} {text}")
    assert is_a_question(question)


@pytest.mark.parametrize("label", LABELS)
@pytest.mark.parametrize(
    "text",
    [
        "Come back in 2 weeks for your stitches.",
        "Go back to work if you feel well.",
        "Go back to bed if you feel dizzy.",
        "Drive back to work if you have no pain.",
    ],
)
def test_planned_visits_and_care_at_home_behind_a_label_are_not_asked_about(label: str, text: str):
    assert not any(map(is_a_question, asked_about(f"{label} {text}")))


def test_what_is_banned_is_not_read_without_its_ban():
    assert not any(map(is_a_question, asked_about("Do not: Rub your eye if it itches.")))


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
