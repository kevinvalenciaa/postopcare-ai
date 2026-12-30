"""Lines as US clinics could word them, and the group each goes in if the model misses it.

Most were written before the rules, so they hold wordings that no list was made for. The last ones
join a call for help to something that asks for none: "Take this list and go to the ER".
"""

import json
from pathlib import Path

import pytest

from core.action_words import action_level_of
from core.guide_days import EVERY_DAY, days_in
from db.models import ActionLevel, Topic

LINES = json.loads(
    (Path(__file__).parent / "fixtures" / "help_lines.json").read_text("utf-8")
)


@pytest.mark.parametrize("text", LINES["call_911"])
def test_line_that_names_emergency_care_goes_under_911(text: str):
    assert action_level_of(text, ActionLevel.none) is ActionLevel.call_911


@pytest.mark.parametrize("text", LINES["call_clinic"])
def test_line_that_may_send_for_help_goes_under_call_us(text: str):
    assert action_level_of(text, ActionLevel.none) is ActionLevel.call_clinic


@pytest.mark.parametrize("text", LINES["none"])
def test_line_that_only_sounds_like_help_is_plain_advice(text: str):
    assert action_level_of(text, ActionLevel.none) is ActionLevel.none


@pytest.mark.parametrize(
    "text",
    [
        "Chest pain after 2 days is a medical emergency.",
        "Give us a ring if your bandage is still soaked after 2 days.",
    ],
)
def test_line_on_get_help_shows_every_day(text: str):
    assert days_in(text, Topic.other) == EVERY_DAY
