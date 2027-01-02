"""Answers that say "no" in other words, and answers that no rule can read."""

from __future__ import annotations

import pytest

from core.avoid_rule import is_avoid_line
from tests.test_answers import is_a_problem
from tests.test_sheet_tables import lines_of

OTHER_WAYS_TO_SAY_NO = [
    "not OK yet",
    "not allowed yet",
    "not safe yet",
    "not fine",
    "not right now",
    "off limits",
    "off-limits",
    "forbidden",
    "prohibited",
    "unsafe",
    "too soon",
    "nope",
    "later",
]
BEHIND_A_GAP = ["not OK yet", "not allowed yet", "not right now", "off limits", "forbidden"]
NO_FOR_A_WHILE = ["not until Friday", "not before your visit", "off limits for 2 weeks"]
SEPARATORS = [": ", " - ", " – ", "—", "–", "--", " ("]


@pytest.mark.parametrize("separator", SEPARATORS)
@pytest.mark.parametrize("no", [*OTHER_WAYS_TO_SAY_NO, *NO_FOR_A_WHILE])
def test_a_no_in_other_words_is_a_dont(no: str, separator: str):
    line = f"Driving{separator}{no}"
    assert is_avoid_line(line) and not is_a_problem(line)


@pytest.mark.parametrize("no", BEHIND_A_GAP)
def test_a_no_in_other_words_is_a_dont_without_a_mark(no: str):
    assert is_avoid_line(f"Driving {no}") and not is_a_problem(f"Driving {no}")


@pytest.mark.parametrize("row", ["Can I drive? Not right now.", "Driving (off limits)"])
def test_a_no_in_other_words_answers_a_question(row: str):
    assert is_avoid_line(row)


@pytest.mark.parametrize(
    "line",
    [
        "Driving has to wait.",
        "Tub baths have to wait.",
        "Driving will have to wait until your visit.",
        "Lifting has to wait 6 weeks.",
    ],
)
def test_what_has_to_wait_is_a_dont(line: str):
    assert is_avoid_line(line) and not is_a_problem(line)


@pytest.mark.parametrize("line", ["Hot yoga has to wait.", "Work and sports have to wait."])
def test_something_unknown_that_has_to_wait_is_a_problem(line: str):
    assert is_a_problem(line)


def test_patients_who_have_to_wait_are_told_no_dont():
    line = "You may have to wait for your ride."
    assert not is_avoid_line(line) and not is_a_problem(line)


@pytest.mark.parametrize(
    "row",
    [
        "Driving not allowed yet",
        "Driving off limits",
        "Driving: forbidden",
        "Driving: later",
        "Driving has to wait",
    ],
)
@pytest.mark.parametrize("heading", ["Avoid", "OK to do"])
def test_a_row_with_its_own_no_is_no_item_of_the_list_above_it(heading: str, row: str):
    lines = lines_of(f"{heading}:\n- Alcohol\n- {row}")
    assert lines == [f"{heading}: Alcohol", row]


@pytest.mark.parametrize("no", [*OTHER_WAYS_TO_SAY_NO, *NO_FOR_A_WHILE, "not for 2 weeks"])
def test_a_no_in_other_words_to_something_unknown_is_a_problem(no: str):
    assert is_a_problem(f"Hot yoga class: {no}")


@pytest.mark.parametrize("activity", ["Driving", "Drive", "Tub baths", "Return to work"])
@pytest.mark.parametrize(
    "answer",
    [
        "OK?",
        "fine later",
        "OK, but not now",
        "maybe",
        "bad idea",
        "out of the question",
        "still not OK after surgery",
        "until Friday",
        "dangerous with opioids",
        "TBD",
    ],
)
def test_an_answer_that_no_rule_can_read_is_a_problem(activity: str, answer: str):
    assert is_a_problem(f"{activity}: {answer}")


@pytest.mark.parametrize(
    "line", ["Driving – maybe", "Driving—maybe", "Driving (maybe)", "Can I drive? Maybe."]
)
def test_an_unread_answer_is_found_behind_other_marks(line: str):
    assert is_a_problem(line)


@pytest.mark.parametrize(
    "line", ["Breathing exercises: later", "Eat: later", "Walking - later", "Shower (later)"]
)
def test_later_may_say_when_to_start_what_is_rarely_forbidden(line: str):
    assert not is_avoid_line(line) and is_a_problem(line)


def test_a_doubtful_yes_to_something_unknown_is_a_problem():
    assert is_a_problem("Hot yoga class: OK?")


@pytest.mark.parametrize(
    "line",
    [
        "Diet: regular",
        "Diet: soft foods",
        "Activity: light",
        "Shower: after 2 days",
        "Shower: daily",
        "Ice: 20 minutes",
        "Driving: OK after 2 weeks",
        "Driving: yes, but not on highways",
        "Driving: short trips only",
        "Driving: when you no longer take opioids",
        "Driving: ask your surgeon",
        "Driving: your surgeon will tell you",
        "Driving: starting Friday",
        "Driving: No driving while you wear the sling.",
        "Smoking: quit",
        "Lifting: 10 lbs max",
        "Lifting: no limits",
        "Bathing: sponge baths only",
        "Work: desk job after 1 week",
        "Swimming: with a waterproof cover",
        "Driving: ____",
        "When can I drive? Most people can after 2 weeks.",
        "Follow-up: later",
        "Blood pressure: no change for 2 weeks.",
        "EYE DROPS: Wait 5 minutes between drops.",
    ],
)
def test_an_answer_that_says_when_or_how_is_no_problem(line: str):
    assert not is_a_problem(line)


@pytest.mark.parametrize("line", ["Driving: wait 2 weeks", "Driving: wait until Friday"])
def test_a_wait_with_its_end_stays_where_it_reads_right(line: str):
    assert not is_avoid_line(line) and not is_a_problem(line)
