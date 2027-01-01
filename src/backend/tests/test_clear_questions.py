"""Which questions of a form a "Yes" surely answers with "allowed"."""

from __future__ import annotations

import pytest

from core.clear_questions import asks_if_it_is_ok, may_turn_answers


@pytest.mark.parametrize(
    "question",
    [
        "Driving",
        "OK to drive",
        "May I take a bath",
        "You may now play golf",
        "Is driving allowed",
        "Tub baths OK now",
        "Return to work",
        "Lifting over 10 pounds",
        "Full weight bearing",
        "Resume blood thinners",
    ],
)
def test_yes_allows_what_a_plain_question_asks_about(question: str):
    assert asks_if_it_is_ok(question)


@pytest.mark.parametrize(
    "question",
    [
        "Avoid driving",
        "Driving prohibited",
        "Refrain from driving",
        "Cannot drive",
        "Too soon for driving",
        "Put off driving",
        "Driving discouraged",
        "Driving is risky",
        "Unable to drive",
        "Off work",
        "Drive only with help",
    ],
)
def test_yes_may_ban_what_any_other_question_asks_about(question: str):
    assert not asks_if_it_is_ok(question)


@pytest.mark.parametrize(
    "question",
    ["Do you drive", "Alcohol use", "Stairs at home", "Help with bathing", "Fever", "Insulin"],
)
def test_a_question_about_the_patient_asks_for_no_permission(question: str):
    assert not asks_if_it_is_ok(question)


@pytest.mark.parametrize(
    "heading",
    ["Restrictions:", "Problem activities", "Things that can harm you:", "Defer", "Needs our OK"],
)
def test_an_answer_can_mean_the_opposite_below_a_ban_or_an_unknown_heading(heading: str):
    assert may_turn_answers(heading)


@pytest.mark.parametrize("heading", ["Activities:", "Week 1:", "What is OK:", "Sports and work"])
def test_an_answer_means_what_it_says_below_a_harmless_heading(heading: str):
    assert not may_turn_answers(heading)
