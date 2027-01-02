"""How amounts are read out of a line."""

import pytest

from core.quantities import Bound, Measure, quantities, sets_a_limit, vague_lengths


def test_two_days_and_48_hours_are_the_same_amount():
    days, hours = quantities("2 days")[0], quantities("48 hours")[0]
    assert days.same_amount(hours)


@pytest.mark.parametrize(
    ("text", "hours"),
    [
        ("Wait two weeks.", 336),
        ("Wait a week.", 168),
        ("On day 3, take it off.", 72),
        ("On the third day, take it off.", 72),
        ("The day after surgery, walk.", 24),
        ("Wait for 2 more days.", 48),
    ],
)
def test_time_is_read_in_hours(text: str, hours: float):
    assert quantities(text)[0].low == hours


def test_range_has_a_low_and_a_high():
    weeks = quantities("1 to 2 weeks")[0]
    assert (weeks.low, weeks.high) == (168, 336)


@pytest.mark.parametrize(
    "text",
    ["weeks 1-2", "weeks 1 – 2", "weeks 1‑2", "weeks 1--2", "1−2 weeks"],
)
def test_range_can_have_any_dash(text: str):
    (weeks,) = quantities(text)
    assert (weeks.low, weeks.high) == (168, 336)


@pytest.mark.parametrize("dash", [" – ", " — ", " - ", " -- ", "–"])
def test_dash_between_a_week_and_a_weight_makes_no_range(dash: str):
    amounts = quantities(f"Week 2{dash}10 pounds")
    assert [amount.words for amount in amounts] == ["Week 2", "10 pounds"]


@pytest.mark.parametrize("text", ["fever over 101", "101°F", "101 degrees"])
def test_temperature_is_read(text: str):
    assert quantities(text)[0].measure is Measure.temperature


@pytest.mark.parametrize("text", ["10 pounds", "10 lb", "ten lbs", "10-pound"])
def test_weight_is_read_in_pounds(text: str):
    assert [(q.measure, q.low) for q in quantities(text)] == [(Measure.weight, 10)]


@pytest.mark.parametrize(
    "text", ["Call 911.", "Call (555) 555-0100.", "Call us 24/7.", "Open 8 am."]
)
def test_phone_numbers_and_clock_times_are_not_amounts(text: str):
    assert quantities(text) == ()


@pytest.mark.parametrize(
    ("text", "bound"),
    [
        ("at least 6 weeks", Bound.at_least),
        ("6 weeks or longer", Bound.at_least),
        ("up to 6 weeks", Bound.at_most),
        ("6 weeks", None),
    ],
)
def test_bound_says_which_way_a_limit_runs(text: str, bound: Bound | None):
    assert quantities(text)[0].bound is bound


@pytest.mark.parametrize("text", ["Walk every 4 hours.", "Walk for 10 minutes.", "3 times a day"])
def test_schedule_is_not_a_limit(text: str):
    assert not sets_a_limit(text)


@pytest.mark.parametrize("text", ["for a few days", "a couple of weeks", "for a while"])
def test_length_without_a_number_is_vague(text: str):
    assert vague_lengths(text)


def test_few_days_before_running_out_is_not_a_limit():
    assert vague_lengths("Call a few days before you run out.") == []
