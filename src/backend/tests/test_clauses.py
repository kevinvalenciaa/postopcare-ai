"""A ban behind a clause is about the subject in front of it: "Nuts when you ... are off limits"."""

from __future__ import annotations

import pytest

from core.avoid_rule import is_avoid_line, is_clear_dont, read_line
from core.clauses import main_sentence
from tests.test_answers import is_a_problem

MORE_WORDS = [
    "when you have a drain",
    "if you have a drain",
    "while you take opioids",
    "after surgery",
    "until your visit",
    "such as these",
    "because of your drain",
]
BANS = ["not allowed", "not recommended", "not safe", "not advised", "off limits", "on hold"]


@pytest.mark.parametrize("ban", [*BANS, "forbidden", "unsafe", "too soon"])
@pytest.mark.parametrize("more", MORE_WORDS)
@pytest.mark.parametrize("subject", ["Medicines are", "Spicy food is", "Golf is", "Work is"])
def test_a_ban_behind_more_words_never_stands_under_do(subject: str, more: str, ban: str):
    thing, verb = subject.rsplit(" ", 1)
    assert is_avoid_line(f"{thing} {more} {verb} {ban}.")


@pytest.mark.parametrize(
    "text",
    [
        "Foods that contain nuts are off limits.",
        "Use of straws when you drink is off limits.",
        "Diet: nuts when you have a drain are off limits",
        "Nuts when you have a drain aren't for you.",
        "Nuts when you have a drain have to wait.",
        "Contact lenses when your eye is red are off limits.",
        "Medicines when you have a drain are off limits until your visit.",
    ],
)
def test_a_ban_behind_a_clause_is_asked_about(text: str):
    assert is_avoid_line(text) and is_a_problem(text)


@pytest.mark.parametrize("text", ["Golf is off limits.", "Golf is forbidden.", "Golf is not OK."])
def test_a_sport_that_is_off_limits_is_a_clear_dont(text: str):
    assert is_clear_dont(text)


@pytest.mark.parametrize(
    "text",
    [
        "Two pills at once are not safe.",
        "Two patches at once are off limits.",
        "Big meals at once are not recommended.",
        "Two kinds of pain pills at once should be avoided.",
        "Aspirin more than once a day is off limits.",
    ],
)
def test_once_that_counts_opens_no_clause(text: str):
    assert is_avoid_line(text)


@pytest.mark.parametrize("join", ["if", "when", "because", "in case"])
@pytest.mark.parametrize("ban", ["driving is not allowed", "stairs are off limits"])
@pytest.mark.parametrize(
    "step", ["Go to the ER", "Call us", "Ask for help", "Take a taxi", "Your nurse will help"]
)
def test_a_ban_in_its_own_clause_moves_no_step(step: str, ban: str, join: str):
    assert not is_avoid_line(f"{step} {join} {ban}.")


@pytest.mark.parametrize("step", ["Go to the ER", "Take a taxi", "Call 911"])
def test_a_ban_behind_a_comma_moves_no_step(step: str):
    assert not is_avoid_line(f"{step}, driving is off limits.")


@pytest.mark.parametrize(
    "text",
    [
        "Call us if you notice swelling is not going down.",
        "Exercise when your knee is not sore.",
        "Shower once your stitches are out.",
        "Ice if the swelling is not going down.",
        "Pain when your arm is not raised",
        "Pain that is not better",
        "Foods if they are not soft",
    ],
)
def test_a_clause_that_describes_something_is_not_asked_about(text: str):
    assert read_line(text).is_sure and not is_avoid_line(text)


def test_a_dont_with_while_keeps_its_question():
    assert not read_line("Driving while not fully awake").is_sure


@pytest.mark.parametrize(
    ("sentence", "main"),
    [
        ("Nuts when you have a drain are off limits", "Nuts are off limits"),
        ("Use a walker when driving is off limits", "Use a walker"),
        ("Shower once the cut is not open", "Shower"),
        ("It may hurt if walking is not safe, so rest", "It may hurt , so rest"),
    ],
)
def test_the_main_sentence_keeps_only_its_own_words(sentence: str, main: str):
    assert " ".join(main_sentence(sentence).split()) == main
