"""Which lines send the patient to emergency care, and which say to call the clinic."""

import pytest

from core.action_words import (
    action_level_of,
    says_to_call_the_clinic,
    sends_to_emergency_care,
)
from db.models import ActionLevel


@pytest.mark.parametrize(
    "text",
    [
        "Call 911 for chest pain.",
        "CALL 911 IF: you can’t breathe",
        "Don’t hesitate to call 911.",
        "Go to the nearest emergency room if you faint.",
        "Go to the ER for chest pain.",
        "Get emergency help if you can’t breathe.",
        "Have someone drive you to the emergency room if your belly gets hard.",
        "Have a family member bring you to the ER if you faint.",
        "You need emergency care if your lips turn blue.",
        "Be seen in the ER for a fever over 103.",
        "Call EMS if you faint.",
        "Call emergency services if you faint.",
        "Dial 9 1 1 if you faint.",
        "Do not call 911 unless you can’t breathe.",
        "Do not go to the ER alone if you feel faint.",
    ],
)
def test_sends_to_emergency_care(text: str):
    assert sends_to_emergency_care(text)


@pytest.mark.parametrize(
    "text",
    [
        "Chest pain.",
        "Emergency: chest pain",
        "Do not call 911 for refills.",
        "If you go to the emergency room, bring this sheet.",
        "Call us right away for chest pain.",
        "Go to her follow-up visit.",
        "You don’t need to go to the emergency room for a small bruise.",
        "Take metformin ER 500 mg once a day.",
        "The desk is open from 9-11 am.",
    ],
)
def test_does_not_send_to_emergency_care(text: str):
    assert not sends_to_emergency_care(text)


@pytest.mark.parametrize(
    "text",
    [
        "Call us for a fever.",
        "When to call your doctor: Fever",
        "Call Dr. Lee at (555) 555-0100 with questions.",
        "Let us know if the cut is red.",
        "Call if you have a fever.",
    ],
)
def test_says_to_call_the_clinic(text: str):
    assert says_to_call_the_clinic(text)


@pytest.mark.parametrize(
    "text",
    [
        "You don’t need to call us about bruises.",
        "Bring this sheet to your doctor.",
        "Call 911.",
    ],
)
def test_does_not_say_to_call_the_clinic(text: str):
    assert not says_to_call_the_clinic(text)


@pytest.mark.parametrize(
    ("text", "suggested", "level"),
    [
        ("Call 911 for chest pain.", ActionLevel.none, ActionLevel.call_911),
        ("Chest pain is an emergency.", ActionLevel.none, ActionLevel.call_911),
        ("Do not call 911 for refills.", ActionLevel.none, ActionLevel.none),
        ("Your skin turns yellow.", ActionLevel.call_clinic, ActionLevel.call_clinic),
        ("Your skin turns yellow.", ActionLevel.call_911, ActionLevel.call_clinic),
        ("Your skin turns yellow.", ActionLevel.none, ActionLevel.none),
        ("Call us for a fever.", ActionLevel.none, ActionLevel.call_clinic),
        ("Call us for a fever.", ActionLevel.call_911, ActionLevel.call_clinic),
        ("Call us with questions.", ActionLevel.none, ActionLevel.none),
        (
            "Call us if your fingers turn blue.",
            ActionLevel.call_clinic,
            ActionLevel.call_clinic,
        ),
        ("Some bruising is normal.", ActionLevel.normal, ActionLevel.normal),
        ("Eat your normal diet.", ActionLevel.none, ActionLevel.none),
        ("A fever is not normal.", ActionLevel.normal, ActionLevel.none),
        ("Rest.", ActionLevel.normal, ActionLevel.none),
        ("Rest.", None, ActionLevel.none),
    ],
)
def test_action_level_comes_from_the_words(
    text: str, suggested: ActionLevel | None, level: ActionLevel
):
    assert action_level_of(text, suggested) is level
