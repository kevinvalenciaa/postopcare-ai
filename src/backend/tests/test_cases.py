"""A finished rule for a case is no heading for the rows below it."""

from __future__ import annotations

import pytest

from core.cases import (
    is_advice_for_a_case,
    is_surely_advice_for_a_case,
    names_a_case,
    tells_about_a_case,
)

FINISHED_RULES = [
    "If you have a drain, keep it dry",
    "If you take a blood thinner, call us",
    "If you have a drain - pin it up",
    "If you take narcotics, rest",
    "While you take opioids, avoid alcohol",
    "If you have a fever call the office",
    "If you have a fever, notify the office",
    "If you pass out, dial 911",
    "If you have a drain, rinse it daily",
    "Once the drain is out, cover the spot",
]
CONDITIONS = ["If you have a drain", "If you have a drain:", "Patients with a drain"]
LONGER_CONDITIONS = [
    "If you have a drain, stitches or a cast",
    "If you have a drain, cut or cast",
    "If you get constipated, try",
]
HEADINGS_WITH_A_VERB = [
    "If you take opioids, do not",
    "If you have pain, take these",
    "If you have any problems, call us",
    "If you take a blood thinner, follow these steps",
    "If you take a blood thinner, do the following for 2 weeks",
    "If you notice the following, call 911",
    "If you have a cast, be careful",
    "If you have a cast, be extra careful at home",
    "If you take a blood thinner, there are a few rules",
    "If you take narcotics, do as follows",
]
OTHER_HEADINGS = ["Week 2", "Wound care:", "Do not:", "When to call us", "When you should call us"]


@pytest.mark.parametrize("text", FINISHED_RULES)
def test_a_finished_rule_holds_its_advice(text: str):
    assert is_advice_for_a_case(text)


@pytest.mark.parametrize(
    "text", CONDITIONS + LONGER_CONDITIONS + HEADINGS_WITH_A_VERB + OTHER_HEADINGS
)
def test_a_heading_needs_the_rows_below_it(text: str):
    assert not is_advice_for_a_case(text)


@pytest.mark.parametrize("text", CONDITIONS)
def test_a_condition_names_a_case(text: str):
    assert names_a_case(text)


@pytest.mark.parametrize(
    "text", FINISHED_RULES + LONGER_CONDITIONS + HEADINGS_WITH_A_VERB + OTHER_HEADINGS
)
def test_no_other_words_name_a_case(text: str):
    assert not names_a_case(text)


@pytest.mark.parametrize(
    "text",
    [
        "If you have a drain, keep it dry",
        "If you take a blood thinner, call us",
        "If you take narcotics, rest",
        "If you take opioids, take them with food",
        "If you have a cast, get help right away",
        "If you have a fever, get medical help",
    ],
)
def test_a_rule_surely_says_enough(text: str):
    assert is_surely_advice_for_a_case(text)


@pytest.mark.parametrize(
    "text",
    [
        "If you take opioids, it is not safe",
        "Until your stitches are out, wait",
        "Before surgery, stop.",
        "If you take opioids, do not take them with",
        "If you take opioids, never take them before driving",
        "If you have a drain, do not clean it with:",
        "If you have a drain, call us before",
        "If you have a cast, call your doctor before you",
        "If you have a cast, get help",
    ],
)
def test_a_rule_that_may_go_on_below_is_not_sure(text: str):
    assert not is_surely_advice_for_a_case(text)


@pytest.mark.parametrize("text", FINISHED_RULES + HEADINGS_WITH_A_VERB)
def test_a_verb_tells_about_the_case(text: str):
    assert tells_about_a_case(text)


@pytest.mark.parametrize("text", CONDITIONS + LONGER_CONDITIONS + OTHER_HEADINGS)
def test_a_heading_without_a_verb_tells_nothing(text: str):
    assert not tells_about_a_case(text)
