"""Offering the two ways to read a list below an unclear heading."""

from __future__ import annotations

import pytest

from core.avoid_rule import is_avoid_line
from core.guide_days import EVERY_DAY, days_in
from core.review.list_readings import readings_of
from core.sides import Side
from db.models import ActionLevel, Statement, Topic


def readings(text: str, action_level: ActionLevel = ActionLevel.none) -> dict[Side, str]:
    return dict(readings_of(Statement(text=text, action_level=action_level)))


def test_list_can_be_ok_or_what_not_to_do():
    assert readings("At home:\nDriving\nSwimming") == {
        Side.do: "At home: These are OK:\nDriving\nSwimming",
        Side.dont: "At home: Avoid these:\nDriving\nSwimming",
    }


def test_heading_keeps_its_limit():
    assert readings("First 2 weeks\nDriving\nSwimming") == {
        Side.do: "First 2 weeks: These are OK:\nDriving\nSwimming",
        Side.dont: "First 2 weeks: Avoid these:\nDriving\nSwimming",
    }


def test_item_behind_its_heading_goes_below_it():
    assert readings("Common mistakes: drive") == {
        Side.dont: "Common mistakes: Avoid these:\ndrive"
    }


@pytest.mark.parametrize("heading", ["At home", "First 2 weeks", "Wound care", "Common mistakes"])
def test_only_the_donts_go_under_avoid(heading: str):
    found = readings(f"{heading}\nDriving\nSwimming")
    assert {side for side, text in found.items() if is_avoid_line(text)} == {Side.dont}


@pytest.mark.parametrize(
    "heading",
    [
        "Common mistakes",
        "What could hurt your healing",
        "Things that may open your cut",
        "Can raise the pressure in your eye:",
        "Problem positions",
        "Lifting and straining restrictions after hernia repair",
        "For your safety:",
    ],
)
def test_heading_about_a_risk_or_a_limit_has_no_ok(heading: str):
    assert set(readings(f"{heading}\nDriving\nSwimming")) == {Side.dont}


@pytest.mark.parametrize("item", ["Lifting more than 10 lb", "Driving for 2 weeks"])
def test_item_that_names_a_limit_on_a_dont_has_no_ok(item: str):
    assert set(readings(f"At home:\nSwimming\n{item}")) == {Side.dont}


def test_time_of_one_item_leaves_the_others_in_the_guide_every_day():
    text = readings("At home:\nSwimming\nDriving for 2 weeks")[Side.dont]
    assert days_in(text, Topic.activity) == EVERY_DAY


def test_item_that_nobody_forbids_can_only_be_ok():
    assert set(readings("At home:\nDriving\nWalking")) == {Side.do}


@pytest.mark.parametrize(
    "heading",
    [
        "After your surgeon’s okay:",
        "First heal, then:",
        "Call our office before:",
        "Take a rest from:",
        "Once the numbness wears off",
        "Ask a family member to do these for you:",
        "Not yet!",
        "Not a problem",
        "Limit",
        "Questions for your surgeon",
    ],
)
def test_heading_that_says_more_than_its_subject_has_no_button(heading: str):
    assert readings(f"{heading}\nDriving\nSwimming") == {}


@pytest.mark.parametrize(
    "item",
    [
        "Swim in a pool",
        "Heavy lifting",
        "Lifting your baby",
        "Hot tub or pool",
        "Light housework",
        "Reaching overhead",
        "Air travel",
        "Spicy foods",
        "Aspirin",
    ],
)
def test_item_that_only_names_something_can_be_both(item: str):
    assert set(readings(f"At home:\nDriving\n{item}")) == {Side.do, Side.dont}


@pytest.mark.parametrize(
    "item",
    [
        "Limit stairs",
        "Fewer stairs",
        "Reduce salt",
        "Protect your cut",
        "Remove the bandage",
        "Swim, rarely",
        "Any exercise that hurts",
        "Lifting anything heavier",
        "than 10 lb",
        "or swimming",
        "Lifting 10 lb",
        "Swimming*",
        "No baths",
        "✗ Swimming",
        "Ø swimming",
        "Never swim alone",
        "Call us if you bleed",
        "Chest pain",
        "Pus",
        "Take your pills",
        "Rest",
        "Shower after 2 days",
        "Shower, 2 days",
        "Lift up to 10 lb",
        "Stairs with help",
        "Stairs, slowly",
        "Swimming only if your cut is closed",
        "Driving: 2 weeks",
        "Drive until your visit",
        "Rest for 2 days",
        "Drive. Swim",
        "Swimming for",
    ],
)
def test_item_that_could_be_turned_around_leaves_no_button(item: str):
    assert readings(f"At home:\nDriving\n{item}") == {}


def test_list_that_sends_for_help_has_no_button():
    assert readings("Common mistakes\nDriving\nSwimming", ActionLevel.call_clinic) == {}


@pytest.mark.parametrize(
    "text",
    [
        "Do not:\nDriving\nSwimming",
        "You may:\nDriving\nSwimming",
        "Activity\tYes\tNo\nDriving\t\t✓",
        "DO DON'T\nRest Lift a child",
        "Do not drive.",
    ],
)
def test_other_lines_have_no_button(text: str):
    assert readings(text) == {}
