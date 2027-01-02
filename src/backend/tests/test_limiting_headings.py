"""Which headings say when the rows below them count, in which case or for whom."""

from __future__ import annotations

import pytest

from core.limiting_headings import (
    is_only_right_today,
    may_limit_its_rows,
    names_a_limit,
    names_the_operation,
    names_what_is_below,
    reads_as_a_heading,
    starts_with_a_limit,
)


@pytest.mark.parametrize(
    "heading",
    ["Week six", "SECOND WEEK", "2nd visit", "Goals for your third month", "At bedtime"]
    + ["The night before surgery", "Until your stitches are out", "Overnight"],
)
def test_time_is_a_limit(heading: str):
    assert names_a_limit(heading)


@pytest.mark.parametrize(
    "heading",
    ["If you have a drain", "Diabetes", "With a cast", "Staples", "New ileostomy"]
    + ["After an open repair", "Missed a dose?", "Do you take insulin?"],
)
def test_condition_is_a_limit(heading: str):
    assert names_a_limit(heading)


@pytest.mark.parametrize(
    "heading",
    ["For your family", "Parents", "Note to your dentist", "School nurse"]
    + ["Questions to ask at your visit", "Veterans"],
)
def test_somebody_it_is_for_is_a_limit(heading: str):
    assert names_a_limit(heading)


@pytest.mark.parametrize(
    "heading",
    ["Bathing", "Activity", "Diet", "Wound care", "Pain control", "When to call us"]
    + ["Recovery after surgery", "Care at home", "Your next visit", "Every day", "Next steps"]
    + ["Ankle pumps", "Dos and don'ts", "Harbor Joint Institute", "Dr. Osei and team"],
)
def test_harmless_heading_limits_nothing(heading: str):
    assert not may_limit_its_rows(heading)


@pytest.mark.parametrize("heading", ["Dry socket", "Grandparents", "Trouble urinating"])
def test_heading_with_an_unknown_word_may_be_a_limit(heading: str):
    assert may_limit_its_rows(heading)


@pytest.mark.parametrize("heading", ["Do not:", "Things to avoid", "Call 911 if:", "Warning signs"])
def test_dont_or_call_for_help_has_a_rule_of_its_own(heading: str):
    assert not names_a_limit(heading)


@pytest.mark.parametrize(
    "text",
    ["Exercises for week 2", "Take these for a week", "While you are still in the hospital"]
    + ["Before driving", "Give this to your dentist", "Had an emergency C-section?"],
)
def test_text_that_names_what_is_below_reads_as_a_heading(text: str):
    assert reads_as_a_heading(text)


@pytest.mark.parametrize(
    "text",
    ["Drive after 2 weeks", "You may shower after 2 days", "Once you are home you may shower"]
    + ["Swimming", "No lifting for 6 weeks", "Have questions?"],
)
def test_advice_does_not_read_as_a_heading(text: str):
    assert not reads_as_a_heading(text)


@pytest.mark.parametrize(
    "text",
    ["Goals for your third month", "Your plan for the first month", "What to do in week 2"]
    + ["Give this to your dentist", "Show this to your pharmacist"],
)
def test_item_can_name_what_is_below(text: str):
    assert names_what_is_below(text)


@pytest.mark.parametrize(
    "text", ["Bring this to your next visit", "Ice for 2 weeks", "Follow the plan for week 1"]
)
def test_item_that_is_advice_names_nothing_below(text: str):
    assert not names_what_is_below(text)


def test_limit_can_be_at_the_start_or_later_on():
    assert starts_with_a_limit("Parents")
    assert not starts_with_a_limit("Caring for your child")


def test_title_names_the_operation():
    assert names_the_operation("Caring for your child after tonsil surgery")


@pytest.mark.parametrize(
    "heading", ["Week 2 after surgery", "Right leg surgery only", "Had an emergency C-section?"]
)
def test_limit_that_names_the_operation_is_no_title(heading: str):
    assert not names_the_operation(heading)


@pytest.mark.parametrize("text", ["TODAY", "Rest tonight"])
def test_some_words_are_only_right_today(text: str):
    assert is_only_right_today(text)
