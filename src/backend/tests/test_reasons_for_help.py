"""Which conditions are a reason to get help: "if your cut opens", unlike "if you need a refill"."""

import pytest

from core.action_words import action_level_of
from db.models import ActionLevel

ASKS = [
    "Call us if {}.",
    "Call your surgeon if {}.",
    "Call the office if {}.",
    "Text us if {}.",
    "Let us know if {}.",
    "Tell your doctor if {}.",
    "If {}, call us.",
]
REASONS = [
    "you have an allergic reaction",
    "you have an allergic rash",
    "you have a rash or any questions",
    "you have questions or a new rash",
    "your cut opens or you have questions",
    "your cut opens before your appointment",
    "you have concerns about your wound",
    "you live alone and feel faint",
    "you have a drain and it turns green",
    "you have stairs, pets or a stiff neck",
    "you take the wrong dose",
    "you have trouble getting out of bed",
    "you need to change the bandage every hour",
    "you want to hurt yourself",
    "you are not sure whether your cut looks normal",
]
NO_REASONS = [
    "you have questions, concerns or comments",
    "you have questions about your medicine or your diet",
    "you need a refill or a work note",
    "you need to change your appointment",
    "you want to travel",
    "you take insulin or other medicine",
    "you have any allergies to medicine",
    "you have diabetes or heart disease",
    "you live alone or have stairs",
    "you are pregnant or breastfeeding",
    "you have stitches or staples",
    "your work requires lifting or bending",
    "you are not sure how to take your medicine",
]


@pytest.mark.parametrize("ask", ASKS)
@pytest.mark.parametrize("reason", REASONS)
def test_line_with_a_reason_goes_under_call_us(ask: str, reason: str):
    assert action_level_of(ask.format(reason), ActionLevel.none) is ActionLevel.call_clinic


@pytest.mark.parametrize("ask", ASKS)
@pytest.mark.parametrize("condition", NO_REASONS)
def test_line_without_a_reason_is_plain_advice(ask: str, condition: str):
    assert action_level_of(ask.format(condition), ActionLevel.none) is ActionLevel.none


@pytest.mark.parametrize("start", ["Get help", "Ask someone to help you"])
def test_trouble_with_daily_things_needs_no_clinic(start: str):
    line = f"{start} if you have trouble climbing stairs."
    assert action_level_of(line, ActionLevel.none) is ActionLevel.none


def test_condition_without_its_end_is_a_reason():
    assert action_level_of("Call your surgeon if", ActionLevel.none) is ActionLevel.call_clinic
