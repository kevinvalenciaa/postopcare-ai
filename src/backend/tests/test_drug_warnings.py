"""The two warnings on the ibuprofen label, in a guide that names ibuprofen."""

from __future__ import annotations

from datetime import date

import pytest

from core.checks import Problem
from core.checks.rules import check_guide
from db.models import ActionLevel, GuideVersion, Option, Origin, Statement, Topic
from ingestion.source_importer import packet_for

TAKE_IT = "Take ibuprofen 600 mg every 6 hours with food."
ALLERGY = (
    "If you take ibuprofen, stop and call 911 if you have an allergic reaction, such as hives."
)
BLEEDING = (
    "If you take ibuprofen, stop and call us right away if you feel faint, vomit blood, have"
    " bloody or black stools, or have stomach pain that doesn’t get better."
)


def asked(*lines: str, option: Option | None = None) -> list[Problem]:
    """What is asked about the label's warnings. A line that says to call is a warning sign."""
    version = GuideVersion(sources=[])
    version.statements = [
        Statement(
            text=text,
            position=position,
            topic=Topic.medicines,
            action_level=_level_of(text),
            origin=Origin.clinic,
            option=option,
        )
        for position, text in enumerate(lines)
    ]
    problems = check_guide(version, packet_for("knee-replacement"), date(2026, 12, 30)).problems
    return [each for each in problems if ":ibuprofen:" in each.key]


def _level_of(text: str) -> ActionLevel:
    if "911" in text:
        return ActionLevel.call_911
    return ActionLevel.call_clinic if "all us" in text else ActionLevel.none


def test_guide_with_both_warnings_is_not_asked():
    assert asked(TAKE_IT, ALLERGY, BLEEDING) == []


def test_guide_without_the_warning_of_an_allergic_reaction_is_asked():
    [problem] = asked(TAKE_IT, BLEEDING)
    assert "a severe allergic reaction" in problem.message


def test_guide_without_the_warning_of_stomach_bleeding_is_asked():
    [problem] = asked(TAKE_IT, ALLERGY)
    assert "stomach bleeding" in problem.message


def test_question_shows_what_the_label_says():
    [problem] = asked(TAKE_IT, ALLERGY)
    assert "vomit blood" in problem.passages[0].text


@pytest.mark.parametrize(
    "line",
    [
        TAKE_IT,
        "You can take Advil or Motrin for pain.",
        "Do not take more than 6 ibuprofen caplets in 24 hours.",
        "Do not take ibuprofen on an empty stomach.",
        "Do not take ibuprofen if you have kidney disease.",
        "Ibuprofen 200 mg caplets: “do not exceed 6 caplets in 24 hours”",
        "Do not take over 1200 mg of ibuprofen a day.",
        "Do not take ibuprofen with aspirin.",
        "Ibuprofen: avoid on an empty stomach.",
    ],
)
def test_guide_that_lets_patients_take_ibuprofen_is_asked_about_both(line: str):
    assert len(asked(line)) == 2


@pytest.mark.parametrize(
    "line",
    [
        "Take acetaminophen for pain.",
        "Do not take ibuprofen or naproxen.",
        "No aspirin, ibuprofen (Advil, Motrin) or naproxen (Aleve) for 2 weeks",
        "Avoid ibuprofen: it can cause bleeding.",
        "Do not take naproxen or ibuprofen while you are using enoxaparin.",
        "Take acetaminophen instead of ibuprofen.",
        "Stop taking ibuprofen 7 days before surgery.",
        "Take acetaminophen, not ibuprofen.",
        "Ibuprofen: do not take",
        "Avoid:\n- ibuprofen\n- alcohol",
        "Ibuprofen: avoid.",
        "Ibuprofen: avoid for 2 weeks.",
        "Ibuprofen should be avoided.",
        "Hold ibuprofen for 2 weeks.",
        "Do not take ibuprofen, even if you have pain.",
        "Do not take over-the-counter ibuprofen.",
        "Do not take cold medicines with ibuprofen.",
    ],
)
def test_guide_that_lets_nobody_take_ibuprofen_is_not_asked(line: str):
    assert asked(line) == []


@pytest.mark.parametrize(
    "line",
    [
        "Call 911 if you have an allergic reaction.",
        "Call us right away for signs of an allergic reaction to your medicine.",
        "Call 911 if you have hives and your face or throat swells.",
        "Call 911 if you have an allergic reaction to any medicine, including acetaminophen.",
        "Call 911 if you have an allergic reaction to your medicines, such as oxycodone.",
    ],
)
def test_line_for_everyone_can_warn_of_an_allergic_reaction(line: str):
    assert asked(TAKE_IT, BLEEDING, line) == []


@pytest.mark.parametrize(
    "line",
    [
        "Ibuprofen can cause an allergic reaction.",
        "If you take oxycodone, call 911 if you have an allergic reaction.",
        "Call 911 if you have an allergic reaction to oxycodone.",
        "Oxycodone: call 911 if you have an allergic reaction to your medicine.",
        "If you take oxycodone, call 911 if you have an allergic reaction to any medicine.",
        "Call us if you have an allergic reaction to the tape.",
        "Call us if you have a rash.",
        "Call us if you have a mild allergic reaction, such as a rash.",
    ],
)
def test_line_on_less_does_not_warn_of_an_allergic_reaction(line: str):
    assert len(asked(TAKE_IT, BLEEDING, line)) == 1


@pytest.mark.parametrize(
    "line",
    [
        "Call us before you take ibuprofen if you have ever had stomach bleeding or an allergic"
        " reaction to ibuprofen.",
        "Ibuprofen can cause stomach bleeding or an allergic reaction. Call us if you have"
        " questions about it.",
        "Call us if you have a history of stomach bleeding or an allergic reaction.",
        "Call us with questions about stomach bleeding or an allergic reaction.",
        "Ibuprofen can cause you to feel faint, vomit blood, have bloody or black stools, or have"
        " stomach pain that doesn’t get better. Call us if you have questions.",
    ],
)
def test_line_that_only_names_the_dangers_warns_of_neither(line: str):
    assert len(asked(TAKE_IT, line)) == 2


def test_label_that_only_explains_the_risk_does_not_say_to_call():
    label = "Ibuprofen 200 mg caplets: “Stomach bleeding warning: This product contains an NSAID”"
    assert len(asked(ALLERGY, label)) == 1


def test_warning_of_stomach_bleeding_by_name_is_enough():
    line = "If you take ibuprofen, call us right away if you have signs of stomach bleeding."
    assert asked(TAKE_IT, ALLERGY, line) == []


def test_sign_of_stomach_bleeding_that_is_left_out_is_named():
    line = BLEEDING.replace(", have bloody or black stools", "")
    [problem] = asked(TAKE_IT, ALLERGY, line)
    assert "black stools" in problem.message and "vomit blood" not in problem.message


def test_line_for_some_patients_warns_nobody_else():
    everyone, some = asked(TAKE_IT), asked(TAKE_IT, ALLERGY, BLEEDING, option=Option.opioid)
    assert len(everyone) == len(some) == 2
