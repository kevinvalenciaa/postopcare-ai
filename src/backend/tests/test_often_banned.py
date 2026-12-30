"""Some activities are a problem below any heading that doesn't clearly allow them."""

from __future__ import annotations

import pytest

from core.often_banned import is_often_banned


@pytest.mark.parametrize(
    "item",
    [
        "Driving",
        "Lift a child",
        "Lifting more than 10 pounds",
        "Go to the gym",
        "Sit in a hot tub",
        "Trampolines",
        "Mow the lawn",
        "Alcohol",
        "Wearing contact lenses",
        "Heavy housework",
        "Contact sports",
    ],
)
def test_what_patients_are_often_told_not_to_do(item: str):
    assert is_often_banned(item)


@pytest.mark.parametrize(
    "item",
    [
        "Lift your arm",
        "Drive after 2 weeks",
        "Climb stairs slowly",
        "Run a humidifier",
        "Football hold",
        "Driving you to visits",
        "Sponge bath",
        "Walk every day",
        "Gauze pads",
    ],
)
def test_what_nobody_forbids_or_what_says_when_or_how(item: str):
    assert not is_often_banned(item)
