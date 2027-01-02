"""Whether a guide's lines say what a page forbids or gives a time."""

from __future__ import annotations

import pytest

from core.checks.guide import Line
from core.checks.said_limits import is_said_in, limits_in
from db.models import Option, Statement

WHILE_ON_PAIN_MEDICINE = "Do NOT drink alcohol while you still take any pain medication."


def is_said(passage: str, *lines: str) -> bool:
    written = [Line(Statement(text=text)) for text in lines]
    return all(is_said_in(limit, written) for limit in limits_in(passage))


# What a passage forbids or gives a time


@pytest.mark.parametrize(
    "text",
    [
        "Do not fly for 48 hours.",
        "Never cross your legs.",
        "Don’t kneel.",
        "Avoid soda.",
        "Use a cane for 3 weeks.",
        "Wait until the wound is dry.",
    ],
)
def test_a_dont_or_a_time_is_a_limit(text: str):
    assert [limit.text for limit in limits_in(text)] == [text.replace("’", "'")]


@pytest.mark.parametrize("text", ["Walk a little more each day.", "Eat small meals."])
def test_plain_advice_is_no_limit(text: str):
    assert limits_in(text) == ()


def test_a_time_without_a_subject_belongs_to_the_sentence_before_it():
    text = "Do NOT have any dental work done. Most people need to wait 4 to 6 months."
    [limit] = limits_in(text)
    assert ("dental work" in limit.text, "4 to 6 months" in limit.text) == (True, True)


# Lines that say it


@pytest.mark.parametrize(
    ("passage", "line"),
    [
        ("Do not drink alcohol for 48 hours.", "Do not drink alcohol for 48 hours."),
        ("Do not drink alcohol for 48 hours.", "Don’t drink alcohol for 2 days after surgery."),
        ("Do NOT smoke for at least 4 weeks.", "Do not smoke."),  # stricter
        (
            "Driving while taking opioids is NOT recommended.",
            "Don’t drive for 2 weeks, or while you take pain medicine.",
        ),
        ("Do not cross your legs for 6 weeks.", "Don’t cross your legs for 6 weeks."),
        ("Do not drink alcohol for 48 hours.", "You may drink alcohol 48 hours after surgery."),
        ("Do not drink alcohol for 48 hours.", "Wait 48 hours before you drink alcohol."),
        ("You may fly after 2 weeks.", "Do not fly for 2 weeks."),
        (
            "Do not sleep with a pillow under your knee (you do not need a special position).",
            "Do not sleep with a pillow under your knee.",
        ),
        ("Do not drink alcohol for 48 hours.", "No alcohol. This is for 48 hours."),
        (
            "Do not drink alcohol for 48 hours.",
            "For 48 hours:\n- Do not fly\n- Do not drink alcohol",
        ),
        ("Do NOT sit for long periods of time.", "Don’t sit for too long."),
        ("Do NOT sit for long periods of time.", "Don’t sit for more than 1 hour at a time."),
        (
            "Do NOT go into a pool until your doctor says it's OK.",
            "Don’t take a bath or swim for ____.",
        ),
        (
            "Driving while taking opioids is NOT recommended.",
            "Do not drive if you take pain pills.",
        ),
        ("Do not drink alcohol for 48 hours.", "Do not drink alcohol or drive for 48 hours."),
        (
            "Do not drink alcohol for 48 hours.",
            "Do not drink alcohol and drive. No alcohol for 48 hours.",
        ),
        ("Do not drink alcohol and drive.", "Do not drink alcohol and drive."),
        ("Do not smoke in bed.", "Do not smoke in bed."),
        ("Do not drive at night.", "Do not drive at night."),
        ("Do not clean your cuts with alcohol.", "Do not clean your cuts with alcohol."),
        ("Do not smoke for 4 weeks.", "Do not smoke during your recovery."),
        ("Do not cross your legs for 6 weeks.", "Do not sit with your legs crossed for 6 weeks."),
        ("Do not kneel for 6 weeks.", "Do not kneel on your new knee."),
        ("Do not smoke for 4 weeks.", "Do not smoke in bed. Do not smoke for 4 weeks."),
        ("Do not drink alcohol for 48 hours.", "No alcohol for 2 days after you go home."),
        (
            "Do not drink alcohol for 48 hours.",
            "Do not drink alcohol, and take your pills with food.",
        ),
        ("Do not use bath salts.", "Do not use bath salts."),
        ("Take only sponge baths for 5 days.", "Do not shower or take a bath for 5 days."),
        ("Do not shower for 5 days.", "Take only sponge baths for 5 days."),
        (
            "Driving while taking opioids is NOT recommended.",
            "Do not drive if you feel dizzy or take opioids.",
        ),
    ],
)
def test_line_says_it(passage: str, line: str):
    assert is_said(passage, line)


@pytest.mark.parametrize(
    ("passage", "line"),
    [
        ("Do not lift anything heavy for 2 weeks.", "Don’t lift more than ____ for ____."),
        ("Do not drive for 6 weeks.", "Don’t drive for ____ after surgery."),
        ("Do not drive for 6 weeks.", "Don’t drive for 2 weeks after surgery."),
        ("Stay off work for 6 weeks.", "You may go back to work ____ after surgery."),
    ],
)
def test_line_for_the_surgeon_to_fill_in_needs_no_time_from_a_page(passage: str, line: str):
    assert is_said(passage, line)


@pytest.mark.parametrize(
    ("passage", "line"),
    [
        ("Do not fly for 48 hours.", "Do not drink alcohol for 48 hours."),  # another subject
        ("Do NOT smoke for at least 4 weeks.", "Do not smoke for 2 days."),  # too short
        (  # another condition
            "Do NOT drink alcohol while you still take any pain medication.",
            "Do not drink alcohol for 48 hours.",
        ),
        ("Do NOT run or jog in the weeks after surgery.", "Don’t play sports for ____."),
        ("Do not drive to the emergency room.", "Don’t drive for ____ after surgery."),
        ("Driving while taking opioids is NOT recommended.", "Don’t drive for 2 weeks."),
        ("Contact sports are off limits for good.", "Don’t play sports for ____ after surgery."),
        ("Do not drink alcohol for 48 hours.", "You may drink alcohol again."),
        ("Do not drink alcohol for 48 hours.", "Drink alcohol for 48 hours."),
        ("Do not drink alcohol for 48 hours.", "You may drink alcohol for 2 days after surgery."),
        ("Do not drink alcohol for 48 hours.", "Drink alcohol for 48 hours without worry."),
        ("Use a cane for 3 weeks.", "Do not use a cane for 3 weeks."),
        ("Contact sports are off limits for good.", "Contact sports are good for you."),
        (  # nothing about the emergency room
            "Do not drive to the emergency room.",
            "Don’t drive for 2 days, and not until you can do an emergency stop without pain.",
        ),
        (  # another place, and nothing about how long at a time
            "Do NOT sit for long periods of time.",
            "Do not sit in a bathtub for 2 weeks after surgery.",
        ),
        (  # the "not" and the time are about lifting
            "Do not fly for 48 hours.",
            "You can fly after your laparoscopy. Do not lift anything heavy for 48 hours.",
        ),
        ("Do not fly for 48 hours.", "Do not fly. You can fly again after 1 day."),
        ("Do NOT go into a pool until your doctor says it's OK.", "Don’t take a bath for 2 weeks."),
        # Each of the two is fine on its own.
        ("Do not drink alcohol for 48 hours.", "Do not drink alcohol and drive."),
        ("Do not drink alcohol for 48 hours.", "Do not mix alcohol with your pills."),
        ("Do not drink alcohol.", "Do not drink alcohol with your pain medicine."),
        ("Do not take a bath for 2 weeks.", "Do not use bath salts."),
        # Each only holds somewhere, in some case or with something.
        ("Do not drink alcohol for 48 hours.", "Do not clean your cuts with alcohol."),
        ("Do not drink alcohol for 48 hours.", "Do not put alcohol on your cuts."),
        ("Do not drink alcohol for 48 hours.", "Do not drink alcohol before bed."),
        ("Do not smoke for 4 weeks.", "Do not smoke in bed."),
        ("Do not smoke for 4 weeks.", "Do not smoke near your oxygen."),
        ("Do not smoke for 4 weeks.", "Stay away from people who smoke."),
        ("Do not fly for 48 hours.", "Do not fly with a drain."),
        ("Do not drive at night.", "Do not drive on busy roads."),
        ("Do not take a bath alone.", "Do not use bath salts."),
        ("Do not take a bath alone.", "Do not swim."),
        ("Do not drive at night.", "Do not drive while you take opioids."),
        (
            "Do not take a bath for 2 weeks.",
            "Take only sponge baths for 2 days. Then you may shower.",
        ),
        (WHILE_ON_PAIN_MEDICINE, "Do not drink alcohol with ibuprofen."),
        (WHILE_ON_PAIN_MEDICINE, "Do not drink alcohol for 48 hours."),
        (WHILE_ON_PAIN_MEDICINE, "No alcohol for 48 hours. Take your pain pills with food."),
        (WHILE_ON_PAIN_MEDICINE, "No alcohol for 48 hours, even if you take no pain pills."),
        (
            WHILE_ON_PAIN_MEDICINE,
            "Do not drink alcohol until your visit, and take your pain pills with food.",
        ),
        (
            WHILE_ON_PAIN_MEDICINE,
            "Do not drive after drinking alcohol or while you take pain pills.",
        ),
        (WHILE_ON_PAIN_MEDICINE, "You do not need to avoid alcohol while you take pain pills."),
        (WHILE_ON_PAIN_MEDICINE, "No alcohol tonight if you take pain pills."),
    ],
)
def test_line_says_something_else(passage: str, line: str):
    assert not is_said(passage, line)


# A limit that the surgeon sets, and a line that only names what it is about


@pytest.mark.parametrize(
    ("passage", "line"),
    [
        ("Do not drive for 6 weeks.", "Do not drive to the emergency room."),
        ("Do not drive for 6 weeks.", "Do not drive yourself home from the hospital."),
        ("Do not drive for 6 weeks.", "Driving while taking opioids is NOT recommended."),
        ("Do not drive for 6 weeks.", "Don’t drive for 24 hours after you take pain pills."),
        (
            "Do not lift anything heavy for 2 weeks.",
            "For the first 3 months, sit in chairs with arms, so you can lift yourself out of them.",
        ),
        (
            "You can shower after 48 hours.",
            "When you shower, make sure the water is not too hot.",
        ),
        ("You can shower after 48 hours.", "Do not use soap on your wound after showering."),
        ("Do not have a bath for 2 weeks.", "Do not go into a pool or lake for 2 weeks."),
        ("Do not have a bath or swim for 2 weeks.", "Do not swim for 2 weeks."),
        ("Avoid strenuous exercise for 6 weeks.", "Do not run or jog for 6 weeks."),
        ("Avoid strenuous exercise for 6 weeks.", "Do NOT play sports where you could get hit."),
        ("Do NOT play sports where you could get hit.", "Do not run or jog for 6 weeks."),
        (
            "You will have a follow-up appointment after 6 weeks.",
            "Do not see your dentist for 3 months, even for a checkup.",
        ),
    ],
)
def test_line_on_one_case_does_not_say_the_limit(passage: str, line: str):
    assert not is_said(passage, line)


def test_two_lines_can_say_two_halves():
    passage = "Do not smoke or fly for 48 hours."
    lines = ("Do not smoke.", "Do not fly for 48 hours.")
    assert [is_said(passage, line) for line in lines] == [False, False]
    assert is_said(passage, *lines)


# Lines for some patients


def is_said_to(option: Option, passage: str, line: str) -> bool:
    marked = Line(Statement(text=line, option=option))
    return all(is_said_in(limit, [marked]) for limit in limits_in(passage))


def test_line_for_some_patients_says_nothing_to_the_others():
    passage = "Do not fly for 48 hours."
    assert not is_said_to(Option.opioid, passage, passage)


def test_line_for_some_patients_says_what_is_about_them():
    passage = "A nurse will take out your stitches after 10 days."
    assert is_said_to(Option.stitches, passage, passage)
