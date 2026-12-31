"""Lines for one stage of recovery, such as "Week 1:" or "DAYS 2 TO 10:"."""

import pytest

from core.checks import Kind
from core.guide_days import EVERY_DAY, days_in
from db.models import Topic
from tests.test_check_rules import kinds, line


def contradict(*texts: str) -> bool:
    return Kind.contradiction in kinds(*map(line, texts))


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Weeks 1 to 5: Do not drive.", "Week 6: You may drive."),
        ("Do not drive for 5 weeks.", "Week 6: You may drive."),
        ("Weeks 1 to 2: Do not drive.", "Weeks 3 to 6: Do not drive."),
        ("Days 1 to 2: Keep the cuts dry.", "Day 3: You may shower."),
        ("Weeks 1 to 2: Use two crutches.", "Weeks 3 to 4: Use one crutch."),
    ],
    ids=["ban, then permission", "for 5 weeks", "the same ban", "kept dry", "worn or used"],
)
def test_rules_for_different_stages_can_both_be_right(one: str, other: str):
    assert not contradict(one, other)


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (
            "For the first 2 weeks, do not lift more than 5 pounds.",
            "After 2 weeks, do not lift more than 20 pounds.",
        ),
        (
            "Do not lift more than 5 pounds for 2 weeks.",
            "After 2 weeks you may lift up to 20 pounds.",
        ),
        (
            "DAYS 1 TO 3: No lifting with the arm.",
            "✗ Lift anything heavier than a coffee cup for 6 weeks",
        ),
    ],
)
def test_a_later_stage_can_allow_more_lifting(one: str, other: str):
    assert not contradict(one, other)


def test_stages_of_one_line_can_differ():
    assert not contradict("Weeks 1 to 2: do not drive; week 3: you may drive.")


def test_other_stages_can_fill_the_weeks_between_two():
    assert not contradict(
        "Weeks 1 to 2: Do not lift more than 5 pounds.",
        "Weeks 3 to 4: Do not lift more than 5 pounds.",
        "Weeks 5 to 6: Do not lift more than 5 pounds.",
    )


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Week 2: You may drive.", "Week 6: You may drive."),
        ("Week 2: You may drive.", "Week 3: You may drive."),
        ("Week 1: You may drive.", "Week 2: Do not drive."),
        ("Week 1: Do not drive.", "Week 6: You may drive."),
        ("DAYS 1 TO 3: No driving.", "Do not drive for 6 weeks."),
        ("Do not drive for 2 weeks.", "Weeks 3 to 6: Do not drive."),
        ("Wear the sling for 2 weeks.", "Weeks 3 to 6: Wear the sling."),
        ("Days 1 to 5: Do not drive.", "Week 6: You may drive."),
    ],
    ids=[
        "two starts",
        "two starts in a row",
        "permission, then ban",
        "weeks left open",
        "a short stage and a longer limit",
        "two ends",
        "two ends for something worn",
        "days and weeks",
    ],
)
def test_stages_that_do_not_fit_together_are_a_contradiction(one: str, other: str):
    assert contradict(one, other)


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (
            "For the first 2 weeks, do not lift more than 20 pounds.",
            "After 2 weeks, do not lift more than 5 pounds.",
        ),
        (
            "For the first 6 weeks, do not lift more than 5 pounds.",
            "After 2 weeks, do not lift more than 20 pounds.",
        ),
        (
            "Do not lift children for 2 weeks.",
            "Do not lift anything heavier than a coffee cup for 6 weeks.",
        ),
        (
            "Week 3: No lifting.",
            "Do not lift anything heavier than a coffee cup for 6 weeks.",
        ),
    ],
    ids=["less later", "at the same time", "only children", "stricter in the middle"],
)
def test_lifting_limits_that_do_not_fit_together_are_a_contradiction(one: str, other: str):
    assert contradict(one, other)


@pytest.mark.parametrize(
    "text",
    [
        "Do not drive until 1 week after your follow-up visit.",
        "Come back 3 weeks after your first post-op visit.",
    ],
)
def test_time_counted_from_the_visit_does_not_date_it(text: str):
    assert not contradict(text, "See us 2 weeks after surgery.")


def test_time_counted_from_surgery_still_dates_the_visit():
    assert contradict(
        "See us 6 weeks after the surgery for your follow-up visit.",
        "See us 2 weeks after surgery.",
    )


def test_time_counted_from_the_visit_is_still_a_limit_on_driving():
    assert contradict(
        "Do not drive until 1 week after your follow-up visit.", "Do not drive for 6 weeks."
    )


@pytest.mark.parametrize(
    "text",
    ["In week 1, walk 5 minutes 3 times a day.", "In weeks 1 to 2, rest.", "Swim in week 3."],
)
def test_numbered_week_does_not_count_from_today(text: str):
    assert Kind.counts_from_today not in kinds(line(text))


@pytest.mark.parametrize("text", ["In 2 weeks, see us.", "In 1 week, see us.", "See us in 3 days."])
def test_length_still_counts_from_today(text: str):
    assert Kind.counts_from_today in kinds(line(text))


def test_walks_can_differ_before_and_after_a_time():
    assert not contradict(
        "For the first 2 weeks, walk 4 times a day.", "After 2 weeks, walk twice a day."
    )


@pytest.mark.parametrize(
    ("text", "days"),
    [
        ("DAYS 2 TO 10: No lifting.", (2, 10)),
        ("Days 1 to 3: Do not drive.", (0, 3)),
        ("Week 1: Do not drive.", (0, 6)),
        ("Weeks 2 to 6: No contact sports or gym class.", (7, 41)),
        ("Second week: Do not drive.", (7, 13)),
        ("In week 1, walk 5 minutes 3 times a day.", (0, 6)),
        ("Weeks 3 to 4: You may lift up to 10 pounds.", (14, 27)),
        ("In week 1, do not: drive", (0, 6)),
    ],
)
def test_stage_in_front_gives_the_first_and_last_day(text: str, days: tuple[int, int]):
    assert days_in(text, Topic.other) == days


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("Week 6: You may drive.", 35),
        ("Third week: Drive.", 14),
        ("Day 3: Take off your bandage.", 3),
        ("Day 2: Shower.", 2),
    ],
)
def test_what_begins_in_a_stage_does_not_end_with_it(text: str, first: int):
    assert days_in(text, Topic.other) == (first, None)


@pytest.mark.parametrize(
    "text",
    [
        "Day 2: No driving.",
        "Week 2 and later: No lifting.",
        "From week 2: No lifting.",
        "Weeks 1, 2 and 3: No lifting.",
        "Weeks 0 to 2: No lifting.",
        "Weeks 2 to 2.5: Do not drive.",
        "Week 2.5: You may drive.",
        "Days 10 to 2: No lifting.",
        "Month 2: No lifting.",
        "DAYS 2 TO 10: No lifting for 3 weeks.",
        "DAYS 2 TO 10: No lifting unless we say so.",
        "DAYS 2 TO 10: No lifting. Wear the sling.",
        "DAYS 2 TO 10: AVOID: gripping hard",
        "DAYS 2 TO 10: AVOID: lifting more than 1 pound",
        "Weeks 1 to 6: DO NOT: smoke",
        "Week 6: You may: drive",
        "Week 1: Do not drive while taking opioids.",
        "Days 2 to 5: Take ibuprofen.",
        "Week 2: See us.",
        "Week 2: Call us if you have a fever.",
        "Week 2: You may feel tired.",
        "After 2 weeks, do not lift more than 20 pounds.",
    ],
)
def test_stage_with_any_doubt_shows_every_day(text: str):
    assert days_in(text, Topic.other) == EVERY_DAY


def test_medicine_for_a_stage_shows_every_day():
    assert days_in("Week 1: Wear the patch at night.", Topic.medicines) == EVERY_DAY
