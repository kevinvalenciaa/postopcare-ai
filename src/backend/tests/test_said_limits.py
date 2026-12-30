"""Whether a guide's lines say what a page forbids or gives a time."""

from __future__ import annotations

import pytest

from core.checks.guide import Line
from core.checks.said_limits import is_said_in, limits_in
from db.models import Option, Statement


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
    ],
)
def test_line_says_something_else(passage: str, line: str):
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
