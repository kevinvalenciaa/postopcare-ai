"""Lines for one stage of recovery, such as "Week 1:" or "DAYS 2 TO 10:"."""

import pytest

from core.checks import Kind
from core.guide_days import EVERY_DAY, days_in
from core.named_stages import is_only_a_time
from db.models import Topic
from tests.test_check_rules import kinds, line, problems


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


# Also what Word, a PDF and a keyboard without a long dash make of it.
DASHES = [" – ", " — ", " - ", " ‒ ", " ― ", " − ", " ‐ ", " ‑ ", " -- ", "—", "–", "-", " –", "– "]


@pytest.mark.parametrize("dash", DASHES)
def test_rule_behind_a_dash_is_compared(dash: str):
    assert contradict(f"Weeks 1 to 5{dash}Do not drive.", "You may drive after 2 weeks.")


@pytest.mark.parametrize("dash", DASHES)
def test_weight_behind_a_dash_is_compared(dash: str):
    assert contradict(f"Week 2{dash}10 pounds at most.", "Week 2: You may lift up to 20 pounds.")


@pytest.mark.parametrize("dash", [" – ", " — ", " - ", " -- "])
def test_weeks_with_the_same_dash_between_and_behind_them_are_compared(dash: str):
    assert contradict(f"Weeks 2{dash}6{dash}Do not drive.", "You may drive after 3 weeks.")


@pytest.mark.parametrize("dash", [" – ", " — ", " - ", " -- "])
def test_time_behind_an_aside_between_two_dashes_is_compared(dash: str):
    ends = f"Wear the sling{dash}day and night{dash}for 6 weeks."
    assert contradict(ends, "You may take off the sling after 2 weeks.")


@pytest.mark.parametrize("dash", [" – ", " — ", " - ", " -- "])
@pytest.mark.parametrize("rule", ["Wear the sling", "Wear the sling{dash}day and night"])
@pytest.mark.parametrize("more", [", then ask us.", " or until your visit.", " unless we say so."])
def test_time_behind_a_dash_is_compared_whatever_follows_it(rule: str, dash: str, more: str):
    text = f"{rule.format(dash=dash)}{dash}for 6 weeks{more}"
    assert contradict(text, "You may take off the sling after 2 weeks.")


@pytest.mark.parametrize("dash", [" – ", " — ", " - ", " -- "])
def test_time_behind_a_dash_belongs_to_the_weight_before_it(dash: str):
    limit = f"Do not lift more than 10 pounds{dash}for 2 weeks."
    assert contradict(limit, "Do not lift anything for 6 weeks.")
    assert not contradict(limit, "You may lift 20 pounds after 2 weeks.")


def test_a_long_row_of_times_is_not_one_time():
    """Reading it again behind each of its dashes kept the server busy for seconds."""
    assert is_only_a_time("week 2 - ")
    assert not is_only_a_time("week 2 - " * 160)


@pytest.mark.parametrize("dash", DASHES)
def test_rules_behind_a_dash_can_follow_each_other(dash: str):
    assert not contradict(f"Weeks 1 to 5{dash}Do not drive.", f"Week 6{dash}You may drive.")


@pytest.mark.parametrize("dash", DASHES)
def test_rule_behind_a_dash_has_the_same_days_as_behind_a_colon(dash: str):
    assert days_in(f"Weeks 1 to 5{dash}Do not drive.", Topic.other) == (0, 34)


@pytest.mark.parametrize(
    "text",
    ["For 2 weeks – Do not drive.", "No driving – 2 weeks.", "Do not drive for 2 – 3 weeks."],
    ids=["a time in front", "a time behind", "a range"],
)
def test_time_beside_a_dash_belongs_to_the_rule(text: str):
    assert contradict(text, "Do not drive for 6 weeks.")


def test_dash_between_two_rules_keeps_their_times_apart():
    text = "You may shower after 2 days – no baths for 2 weeks."
    assert not contradict(text, "You may shower after 2 days.")


@pytest.mark.parametrize(
    "allowed",
    ["Weeks 2 to 6: You may lift up to 20 pounds.", "Weeks 2 to 4: You may lift up to 20 pounds."],
    ids=["the same weeks", "some of the weeks"],
)
def test_weight_for_weeks_without_any_lifting_is_a_contradiction(allowed: str):
    assert contradict("Weeks 2 to 6: No lifting.", allowed)


def test_weeks_without_any_lifting_can_be_the_first_of_a_limit():
    assert not contradict(
        "Weeks 1 to 2: No lifting.", "Weeks 1 to 6: You may lift up to 20 pounds."
    )


def test_stages_of_one_line_can_differ():
    assert not contradict("Weeks 1 to 2: do not drive; week 3: you may drive.")


@pytest.mark.parametrize(
    "texts",
    [
        ("Weeks 1 to 2: Do not drive.", "Weeks 3 to 6: Do not drive.", "Week 6: You may drive."),
        ("Week 1: Do not drive.", "Weeks 2 to 5: Do not drive.", "After 2 weeks, you may drive."),
    ],
    ids=["the week it ends in", "a time with no end"],
)
def test_stage_that_says_the_opposite_fills_no_gap(texts: tuple[str, ...]):
    assert contradict(*texts)


@pytest.mark.parametrize(
    "texts",
    [
        (
            "Week 1: Do not drive.",
            "Weeks 2 to 8: You may drive.",
            "After 2 weeks, you may drive.",
        ),
        (
            "Week 1: Do not drive.",
            "Weeks 2 to 8: You may drive.",
            "Weeks 3 to 8: You may drive.",
        ),
        (
            "Do not drive for 2 weeks.",
            "Weeks 3 to 6: You may drive.",
            "You may drive after 5 weeks.",
        ),
    ],
    ids=["a time with no end", "two stages", "a start in the last weeks"],
)
def test_two_starts_for_one_permission_are_a_contradiction(texts: tuple[str, ...]):
    assert contradict(*texts)


@pytest.mark.parametrize(
    "texts",
    [
        (
            "Do not drive for 2 weeks.",
            "Weeks 3 to 6: You may drive.",
            "Week 6: You may start driving.",
        ),
        (
            "Do not work for 2 weeks.",
            "Weeks 3 to 6: You may go back to work.",
            "Week 6: You can return to work.",
        ),
        (
            "Wear the sling for 2 weeks.",
            "Weeks 3 to 6: You may take off the sling.",
            "Week 6: You can remove the sling.",
        ),
        (
            "Do not drive for 2 weeks.",
            "Weeks 3 to 6: You may drive once you can walk with a cane.",
            "Week 6: You may start driving.",
        ),
        (
            "Do not drive for 2 weeks.",
            "Weeks 3 to 6: You may drive.",
            "You may drive after 5 weeks if you feel well.",
        ),
        (
            "Do not drive for 2 weeks.",
            "Weeks 3 to 6: You may drive.",
            "Week 6: You may drive your car.",
        ),
        (
            "Do not drive for 2 weeks.",
            "Weeks 3 to 6: You may drive.",
            "You may start driving after 5 weeks.",
        ),
        (
            "Wear the sling for 2 weeks.",
            "Weeks 3 to 6: You may take off the sling.",
            "Remove the sling 5 weeks after surgery.",
        ),
        (
            "Do not drive for 2 weeks.",
            "Weeks 3 to 6: You may drive.",
            "Week 6: You may drive short distances.",
        ),
        (
            "No lifting for 2 weeks.",
            "Weeks 3 to 6: You may lift.",
            "You may lift up to 10 pounds after 5 weeks.",
        ),
        (
            "No lifting for 2 weeks.",
            "Weeks 3 to 6: You may lift up to 10 pounds.",
            "Week 3: You may lift up to 20 pounds.",
        ),
    ],
    ids=[
        "drive",
        "work",
        "sling",
        "a condition first",
        "a condition next",
        "your car",
        "after 5 weeks",
        "5 weeks after surgery",
        "less later",
        "no stage",
        "two weights",
    ],
)
def test_two_starts_in_other_words_are_a_contradiction(texts: tuple[str, ...]):
    assert contradict(*texts)


@pytest.mark.parametrize(
    ("first", "next_one"),
    [
        ("You may drive short distances", "You may drive"),
        ("You may go back to work part-time", "You may return to work"),
        ("You may work from home", "You may go back to work"),
        ("You may climb stairs with a handrail", "You can use the stairs"),
        ("You may do light lifting", "You may lift again"),
        ("You may lift up to 10 pounds", "You may lift again"),
        ("You may drive", "You may drive long distances"),
        ("You may drive short distances", "You may drive any distance"),
        ("You may drive short distances", "You may drive without restrictions"),
        ("You may climb stairs with a handrail", "You may climb stairs without a handrail"),
    ],
    ids=[
        "distance",
        "time",
        "place",
        "aid",
        "light weights",
        "pounds",
        "more later",
        "any distance",
        "no restrictions",
        "no aid",
    ],
)
def test_later_permission_can_allow_more(first: str, next_one: str):
    ban = "No lifting" if "lift" in first else "Do not drive, work or climb stairs"
    assert not contradict(f"{ban} for 2 weeks.", f"Weeks 3 to 6: {first}.", f"Week 6: {next_one}.")


@pytest.mark.parametrize(
    ("ban", "first", "next_one"),
    [
        ("Do not drive", "You may drive", "You may drive, except at night"),
        ("Do not drive", "You may drive", "You may drive, except on highways"),
        ("Do not drive", "You may drive", "You may drive when you can walk without help"),
        ("Do not drive", "You may drive", "You may drive on local roads instead of highways"),
        ("Do not drive", "You may drive", "You may drive provided you can walk without help"),
        ("Do not drive", "You may drive", "You may drive without highways"),
        ("Do not drive", "You may drive", "You may drive, highways are not OK"),
        ("Do not drive", "You may drive", "You may drive only on highways"),
        ("Do not drive", "You may drive short distances", "You may drive with care"),
        ("Wear the sling", "You may take off the sling", "You may take off the sling at night"),
        ("Do not shower", "You may put on a light bandage and shower", "You may shower"),
        ("Do not shower", "You may shower with the brace off", "You may shower"),
    ],
    ids=[
        "at night",
        "highways",
        "a condition",
        "local roads",
        "provided",
        "without highways",
        "not OK",
        "only",
        "with care",
        "only at night",
        "a light bandage",
        "no brace",
    ],
)
def test_later_permission_that_allows_no_more_is_a_contradiction(
    ban: str, first: str, next_one: str
):
    assert contradict(f"{ban} for 2 weeks.", f"Weeks 3 to 6: {first}.", f"Week 6: {next_one}.")


@pytest.mark.parametrize(
    "less", ["not on highways", "not at night", "avoid highways", "no long trips"]
)
def test_permission_that_is_cut_down_begins_at_the_time_behind_it(less: str):
    later = f"You may drive, but {less} 5 weeks after surgery."
    texts = ["Do not drive for 2 weeks.", "Weeks 3 to 6: You may drive.", later]
    (problem,) = problems(*map(line, texts))
    assert "“5 weeks”" in problem.message


@pytest.mark.parametrize(
    "text",
    [
        "You may shower, but no baths 2 weeks after surgery.",
        "You may shower, but not with soap for 2 weeks.",
    ],
    ids=["another activity", "a length"],
)
def test_time_behind_a_second_rule_does_not_date_the_first(text: str):
    assert not contradict(text, "You may shower after 2 days.")


@pytest.mark.parametrize(
    "goes_on",
    ["Do not take off the sling", "Keep the sling on", "The sling stays on", "Leave the sling on"],
)
def test_two_ends_for_a_sling_in_other_words_are_a_contradiction(goes_on: str):
    assert contradict("Wear the sling for 2 weeks.", f"Weeks 3 to 6: {goes_on}.")


@pytest.mark.parametrize(
    "less",
    ["Wear the sling only at night", "Do not wear the sling", "No sling", "Take off the sling"],
)
def test_sling_can_be_worn_less_from_one_stage_to_the_next(less: str):
    assert not contradict("Wear the sling for 2 weeks.", f"Weeks 3 to 6: {less}.")


def test_stage_for_some_patients_fills_no_gap_for_the_others():
    texts = ["Week 1: Do not shower.", "Weeks 2 to 5: Do not shower.", "Week 6: You may shower."]
    first, for_a_drain, last = map(line, texts)
    assert Kind.contradiction in kinds(first, for_a_drain | {"option": "drain"}, last)


def test_stage_for_everyone_fills_a_gap_for_some_patients():
    texts = ["Week 1: Do not shower.", "Weeks 2 to 5: Do not shower.", "Week 6: You may shower."]
    first, for_everyone, last = map(line, texts)
    for_a_drain = {"option": "drain"}
    assert Kind.contradiction not in kinds(first | for_a_drain, for_everyone, last | for_a_drain)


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
    ("one", "other"),
    [
        ("Weeks 1 to 5: Do not drive.", "You may drive after 2 weeks."),
        ("Weeks 1 to 5: Do not drive.", "You may drive 2 weeks after surgery."),
        ("Do not drive for 6 weeks.", "Week 6: You may drive."),
        ("Week 6: Do not drive.", "Week 6: You may drive."),
        ("Weeks 1 to 4: No driving.", "Week 3: Start driving."),
        ("Weeks 1 to 4: Do not take off the sling.", "Take off the sling after 2 weeks."),
        ("Weeks 1 to 4: Do not shower or bathe.", "Week 3: You may shower."),
        ("Days 1 to 5: Do not shower.", "Day 5: You may shower."),
        ("Weeks 1 to 5: Do not: drive", "You may drive after 2 weeks."),
        ("Weeks 1 to 5: Do not drive.", "Weeks 3 to 6: You may: drive"),
    ],
    ids=[
        "after 2 weeks",
        "2 weeks after surgery",
        "the last week of a length",
        "the same week",
        "start",
        "removal",
        "two things banned",
        "the last day",
        "an item of a don't list",
        "an item of a list of what is allowed",
    ],
)
def test_week_that_is_both_forbidden_and_allowed_is_a_contradiction(one: str, other: str):
    assert contradict(one, other)


@pytest.mark.parametrize(
    "ban",
    [
        "You should not: drive",
        "You must not drive.",
        "You cannot drive.",
        "You are not allowed to drive.",
        "Please do not drive.",
        "Refrain from driving.",
        "No driving yet.",
        "Do not start driving.",
    ],
)
def test_ban_in_any_words_contradicts_a_permission(ban: str):
    assert contradict(f"Weeks 1 to 5: {ban}", "You may drive after 2 weeks.")


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Weeks 1 to 2: No lifting.", "Weeks 2 to 6: Do not lift more than 10 pounds."),
        (
            "Weeks 1 to 3: Do not lift more than 5 pounds.",
            "Weeks 2 to 6: Do not lift more than 20 pounds.",
        ),
        (
            "After 2 weeks, do not lift more than 20 pounds.",
            "Weeks 6 to 12: Do not lift more than 10 pounds.",
        ),
        (
            "Weeks 2 to 4: Do not lift more than 20 pounds.",
            "Weeks 4 to 6: Do not lift more than 10 pounds.",
        ),
        (
            "Weeks 1 to 2: No lifting.",
            "Weeks 2 to 6: Do not lift anything heavier than a coffee cup.",
        ),
    ],
    ids=[
        "none and a weight",
        "two weights",
        "less after a time with no end",
        "less from the last week on",
        "none and a thing",
    ],
)
def test_two_lifting_limits_for_one_week_are_a_contradiction(one: str, other: str):
    assert contradict(one, other)


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Weeks 1 to 2: Do not drive.", "You may drive after 2 weeks."),
        ("For the first 2 weeks, do not drive.", "You may drive 2 weeks after surgery."),
        ("Do not shower for 3 days.", "Day 3: You may shower."),
        ("Weeks 0 to 2: Do not drive.", "Week 2: You may drive."),
        ("Weeks 0 to 2: No lifting.", "Weeks 2 to 6: Do not lift more than 10 pounds."),
        (
            "Weeks 2 to 4: Do not lift more than 10 pounds.",
            "Weeks 4 to 6: Do not lift more than 20 pounds.",
        ),
    ],
    ids=[
        "after",
        "after surgery",
        "days from surgery",
        "weeks from 0",
        "lifting from 0",
        "two weights",
    ],
)
def test_stages_that_only_touch_can_both_be_right(one: str, other: str):
    assert not contradict(one, other)


@pytest.mark.parametrize(
    "texts",
    [
        (
            "You may lift up to 10 pounds after 2 weeks.",
            "You may lift up to 20 pounds after 6 weeks.",
        ),
        (
            "After 2 weeks, do not lift more than 10 pounds.",
            "You may lift up to 20 pounds after 6 weeks.",
        ),
        (
            "You may lift up to 10 pounds after 2 weeks.",
            "Weeks 6 to 12: You may lift up to 20 pounds.",
        ),
        (
            "For the first 2 weeks, do not lift more than 5 pounds.",
            "After 2 weeks, do not lift more than 10 pounds.",
            "After 6 weeks, do not lift more than 20 pounds.",
        ),
    ],
    ids=["two permissions", "a limit first", "a stage next", "three steps"],
)
def test_limit_with_no_end_stops_where_a_later_one_allows_more(texts: tuple[str, ...]):
    assert not contradict(*texts)


@pytest.mark.parametrize("later", ["You may lift no more than 20 pounds", "You may lift anything"])
def test_later_permission_can_allow_more_pounds(later: str):
    assert not contradict("Weeks 2 to 5: You may lift up to 10 pounds.", f"Week 6: {later}.")


def test_a_new_condition_instead_of_a_weight_is_a_contradiction():
    assert contradict(
        "Weeks 2 to 5: You may lift up to 10 pounds.", "Week 6: You may lift with help."
    )


def test_weeks_counted_from_0_also_only_touch_later_on():
    assert not contradict(
        "Weeks 0 to 2: No lifting.",
        "Weeks 2 to 6: Do not lift more than 10 pounds.",
        "Weeks 6 to 12: Do not lift more than 20 pounds.",
    )


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Weeks 1 to 5: Do not drive at night.", "Week 3: You may drive."),
        ("Weeks 1 to 5: Do not drive or ride at night.", "Week 3: You may drive."),
        ("Weeks 1 to 5: Do not drive.", "Week 3: Ask us when you can drive."),
        ("Weeks 1 to 5: Do not drive.", "Week 3: You may drive if you feel well."),
        ("Weeks 1 to 4: Do not lift children.", "Weeks 2 to 6: Do not lift more than 10 pounds."),
        ("Weeks 1 to 4: No heavy lifting.", "Weeks 2 to 6: Do not lift more than 10 pounds."),
        ("For 2 weeks, no lifting.", "Do not lift more than 10 pounds for 6 weeks."),
        ("No lifting for 2 weeks.", "Weeks 1 to 6: Do not lift more than 10 pounds."),
    ],
    ids=[
        "only at night",
        "both only at night",
        "no permission",
        "only sometimes",
        "only children",
        "only heavy things",
        "stricter at first",
        "stricter in the first of the weeks",
    ],
)
def test_rules_for_one_week_that_both_hold_are_no_contradiction(one: str, other: str):
    assert not contradict(one, other)


@pytest.mark.parametrize(
    "text",
    [
        "You may lift up to 5 pounds until 2 weeks after surgery.",
        "You may lift up to 5 pounds until after 2 weeks.",
        "You may lift up to 5 pounds the first 2 weeks after surgery.",
        "You may lift up to 5 pounds within 2 weeks after surgery.",
        "You may lift up to 5 pounds 2 weeks after surgery.",
    ],
    ids=["until", "until after", "the first", "within", "maybe for 2 weeks"],
)
def test_permission_that_may_end_after_2_weeks_does_not_begin_then(text: str):
    assert not contradict(text, "Weeks 3 to 6: Do not lift more than 10 pounds.")


def test_days_counted_from_0_say_nothing_about_weeks():
    assert contradict(
        "Weeks 1 to 6: Do not drive.", "Week 6: You may drive.", "Days 0 to 42: Do not drive."
    )


def test_question_about_one_week_names_both_times():
    texts = ["Weeks 1 to 5: Do not drive.", "You may drive after 2 weeks."]
    (problem,) = problems(*map(line, texts))
    assert problem.message == (
        "2 lines give different rules for driving at the same time: “Weeks 1 to 5” and “2 weeks”."
    )


@pytest.mark.parametrize(
    "text",
    [
        "Do not drive until 1 week after your follow-up visit.",
        "Come back 3 weeks after your first post-op visit.",
    ],
)
def test_time_counted_from_the_visit_does_not_date_it(text: str):
    assert not contradict(text, "See us 2 weeks after surgery.")


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (
            "Come back 2 weeks after your first visit.",
            "Come back 6 weeks after your first visit.",
        ),
        ("See us 2 weeks after your hospital visit.", "See us 4 weeks after your hospital visit."),
    ],
)
def test_two_times_counted_from_the_same_visit_are_a_contradiction(one: str, other: str):
    assert contradict(one, other)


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
        ("Weeks 3 to 4: You may lift up to 10 pounds.", (14, 27)),
        ("Weeks 3 to 4: You may lift only light things.", (14, 27)),
    ],
)
def test_permission_for_a_stage_has_a_first_and_a_last_day(text: str, days: tuple[int, int]):
    assert days_in(text, Topic.other) == days


# Under "Not yet", "No lifting" would read as if lifting were fine until then.
@pytest.mark.parametrize(
    ("text", "last"),
    [
        ("DAYS 2 TO 10: No lifting.", 10),
        ("Days 1 to 3: Do not drive.", 3),
        ("Week 1: Do not drive.", 6),
        ("Weeks 2 to 6: No contact sports or gym class.", 41),
        ("Second week: Do not drive.", 13),
        ("In week 1, do not: drive", 6),
        ("Weeks 3 to 6, do not: remove the bandage", 41),
        ("Weeks 3 to 6: You may not drive.", 41),
        ("DAYS 2 TO 10: Keep the bandage clean and dry.", 10),
        ("Weeks 3 to 6: Stay out of the pool.", 41),
        ("Weeks 3 to 6: Wear the sling.", 41),
        ("Weeks 3 to 6: Soft foods only.", 41),
        ("Weeks 3 to 6: Lift no more than 10 pounds.", 41),
        ("In week 1, walk 5 minutes 3 times a day.", 6),
        ("Week 2: Walk 10 minutes 3 times a day.", 13),
    ],
)
def test_only_what_is_new_waits_for_its_stage(text: str, last: int):
    assert days_in(text, Topic.other) == (0, last)


@pytest.mark.parametrize(
    ("text", "first"),
    [
        ("Week 6: You may drive.", 35),
        ("Third week: You can go back to work.", 14),
        ("Week 3: Start driving.", 14),
        ("Day 3: Take off your bandage.", 3),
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
        "Weeks 3-6 – You should not: drive",
        "Weeks 3-6 – You should not: take off the sling",
        "Weeks 1-6 – Things to avoid: smoking",
        "Week 1: DO NOT… smoke",
        "Week 1 You should not: smoke",
        "Week 1 after surgery You should not: smoke",
        "Week 6: You may: drive",
        "Third week: Drive.",
        "Day 2: Shower.",
        "Weeks 3 to 6: Do leg lifts.",
        "Weeks 3 to 6: Stop driving.",
        "Weeks 3 to 6: Continue Brilinta.",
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
