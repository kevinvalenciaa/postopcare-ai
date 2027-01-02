""" "Alcohol should be avoided" says "avoid alcohol", and "salt should be limited" says less."""

from __future__ import annotations

import pytest

from core.avoid_rule import is_avoid_line, is_clear_dont
from tests.test_answers import is_a_problem

THINGS = ["Driving", "Alcohol", "Tub baths", "Heavy lifting", "Medicines", "Golf", "Spicy food"]
AVOIDED = [
    "should be avoided",
    "must be avoided",
    "should always be avoided",
    "should be strictly avoided",
    "ought to be avoided",
]


@pytest.mark.parametrize(
    "rest", ["", " for 6 weeks", " until your visit", " while you take opioids"]
)
@pytest.mark.parametrize("avoided", AVOIDED)
@pytest.mark.parametrize("thing", THINGS)
def test_what_should_be_avoided_is_a_clear_dont(thing: str, avoided: str, rest: str):
    assert is_clear_dont(f"{thing} {avoided}{rest}.")


@pytest.mark.parametrize(
    "text",
    [
        "Alcohol is to be avoided.",
        "Hot tubs are to be avoided for 6 weeks.",
        "Hot tubs are best avoided.",
        "Alcohol would be best avoided.",
        "Stairs need to be avoided.",
        "Alcohol needs to be avoided until your visit.",
        "Tub baths have to be avoided for 2 weeks.",
        "Diet: alcohol should be avoided",
        "If you feel dizzy, stairs should be avoided.",
    ],
)
def test_other_ways_to_say_it_are_clear_donts_too(text: str):
    assert is_clear_dont(text)


@pytest.mark.parametrize("thing", THINGS)
@pytest.mark.parametrize("case", ["when you take opioids", "if you have a drain"])
def test_a_case_in_the_middle_leaves_it_a_dont(thing: str, case: str):
    assert is_avoid_line(f"{thing} {case} should be avoided.")


@pytest.mark.parametrize(
    "text",
    [
        "Dehydration can be avoided by drinking water.",
        "To avoid constipation, drink water.",
        "Some pain can't be avoided.",
        "Some swelling cannot always be avoided.",
        "Aspirin no longer needs to be avoided.",
        "Medicines do not have to be avoided.",
        "Your bandage should be changed every day.",
        "Your activity will be limited.",
    ],
)
def test_words_that_forbid_nothing_stay_without_a_question(text: str):
    assert not is_avoid_line(text) and not is_a_problem(text)


@pytest.mark.parametrize(
    "text",
    [
        "Go to the ER, driving should be avoided.",
        "Call us if the pain can't be avoided.",
        "Use a walker because stairs should be avoided.",
        "Ask us which medicines should be avoided.",
        "Ask us which medicines are off limits.",
    ],
)
def test_a_step_with_it_in_another_part_stays_a_step(text: str):
    assert not is_avoid_line(text)


@pytest.mark.parametrize(
    "text",
    [
        "Driving should be avoided, so take a taxi.",
        "Falls should be avoided by using a walker.",
        "Walking helps and driving should be avoided.",
    ],
)
def test_a_step_beside_it_is_asked_about(text: str):
    assert is_a_problem(text)


@pytest.mark.parametrize("less", ["limited", "skipped", "stopped"])
@pytest.mark.parametrize("more", ["", " for 6 weeks", " when you take opioids"])
@pytest.mark.parametrize("thing", ["Salt", "Breakfast", "Your blood thinner", "Golf"])
def test_what_should_be_less_stays_where_it_is_and_is_asked_about(thing: str, more: str, less: str):
    for text in (f"{thing} should be {less}{more}.", f"{thing}{more} needs to be {less}."):
        assert not is_avoid_line(text) and is_a_problem(text)


@pytest.mark.parametrize("ban", ["are off limits", "should be avoided"])
@pytest.mark.parametrize("things", ["Alcohol and smoking", "Driving, lifting and hot tubs"])
def test_a_ban_on_several_things_never_stands_under_do(things: str, ban: str):
    assert is_avoid_line(f"{things} {ban}.")


def test_nothing_is_off_limits_is_asked_about():
    assert is_a_problem("Nothing is off limits.")
