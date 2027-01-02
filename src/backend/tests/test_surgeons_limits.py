"""Which lines say when patients may do something, and which only name it."""

from __future__ import annotations

import pytest

from core.checks.subjects import Subject
from core.checks.surgeons_limits import is_limited_by


@pytest.mark.parametrize(
    ("subject", "line"),
    [
        (Subject.driving, "Do not drive after you take a sleeping pill."),
        (Subject.driving, "Do not drive while you take medicine that makes you sleepy."),
        (Subject.driving, "Do not drive if you feel dizzy."),
        (Subject.driving, "Do not drink alcohol and drive."),
        (Subject.driving, "Do not drive at night."),
        (Subject.driving, "Do not drive on busy roads."),
        (Subject.driving, "Do not drive at night for the next ____ weeks."),
        (Subject.driving, "Do not drive without your glasses."),
        (Subject.lifting, "Do not lift with your back."),
        (Subject.work, "Do not go to work with a fever."),
        (Subject.bathing, "Do not take a bath alone."),
        (Subject.getting_wet, "Take short showers."),
        (Subject.getting_wet, "Avoid long, hot showers."),
        (Subject.getting_wet, "Use mild soap in the shower."),
        (Subject.getting_wet, "Use a shower chair for 2 weeks."),
        (Subject.getting_wet, "Wash your cut gently with mild soap."),
        (Subject.getting_wet, "Take only sponge baths."),
        (Subject.getting_wet, "Take only sponge baths every day."),
        (Subject.getting_wet, "Take only sponge baths after surgery."),
        (Subject.getting_wet, "Take only sponge baths for now."),
        (Subject.getting_wet, "Take sponge baths only if you feel weak."),
        (Subject.getting_wet, "Until then, take only sponge baths."),
        (Subject.bathing, "Do not use bath salts."),
        (Subject.bathing, "Do not use bath salts or bubble bath for 2 weeks."),
        (Subject.bathing, "Take only sponge baths every day."),
        (Subject.bathing, "Take only sponge baths for 5 days."),
        (Subject.bathing, "Take only sponge baths for ____ after surgery."),
        (Subject.bathing, "Take sponge baths for 5 days."),
        (Subject.visit, "Bring your medicine list to your visit."),
        (Subject.visit, "Bring your medicine list to every visit."),
        (Subject.visit, "Ask about work at your first visit."),
    ],
)
def test_line_that_names_the_subject_leaves_the_limit_open(subject: Subject, line: str):
    assert not is_limited_by(subject, [line])


@pytest.mark.parametrize(
    ("subject", "line"),
    [
        (Subject.driving, "Do not drive for 2 weeks or while you take sleeping pills."),
        (Subject.driving, "Do not drive until you no longer feel dizzy."),
        (Subject.driving, "Do not drive or drink alcohol for 24 hours."),
        (Subject.driving, "Do not drive for 1 week, even if you feel well."),
        (Subject.driving, "No driving for at least 1 week at home."),
        (Subject.driving, "Do not drive for the next ____ weeks."),
        (Subject.driving, "Do not drive in the first 24 hours after anesthesia."),
        (Subject.lifting, "Do not lift anything over 10 pounds with either arm."),
        (Subject.lifting, "Nothing heavier than a cup with the arm that had surgery."),
        (Subject.getting_wet, "Take short showers after 2 days."),
        (Subject.getting_wet, "You may take short showers."),
        (Subject.getting_wet, "Shower every day with mild soap."),
        (Subject.getting_wet, "Do not get in the shower for 2 days."),
        (Subject.getting_wet, "Take only sponge baths for 5 days."),
        (Subject.getting_wet, "Take only sponge baths for ____ after surgery."),
        (Subject.getting_wet, "Take sponge baths only until your drain is out."),
        (Subject.getting_wet, "Shower with the bandage on."),
        (Subject.bathing, "Do not take a bath or use bath salts for 2 weeks."),
        (Subject.bathing, "Take showers, not baths."),
        (Subject.visit, "Bring your medicine list to your visit in 2 weeks."),
        (Subject.visit, "Call to make an appointment."),
        (Subject.visit, "Go to all your follow-up visits."),
    ],
)
def test_line_with_a_rule_on_the_subject_sets_the_limit(subject: Subject, line: str):
    assert is_limited_by(subject, [line])
