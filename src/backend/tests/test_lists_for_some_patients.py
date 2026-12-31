"""Which rows of a pasted sheet are only for some patients.

A row is for everyone, unless its own words or a heading that clearly belongs to it say otherwise. A
patient who doesn't see "No tub baths for 2 weeks" can't know that something is missing.
"""

from __future__ import annotations

from itertools import product
from typing import Optional, Sequence

import pytest

from db.models import ActionLevel, Option
from tests.pasted_sheets import guides_of_many_answers, problems_in, sorted_guides

FOR_DRAINS = {
    "If you have a drain: Empty it twice a day": Option.drain,
    "If you have a drain: Write down how much comes out": Option.drain,
}
FOR_EVERYONE = {
    "Eat more fiber": None,
    "Do not drink alcohol for 48 hours": None,
    "No tub baths for 2 weeks after surgery": None,
}
DRAIN_LIST = "If you have a drain:\n• Empty it twice a day\n• Write down how much comes out\n"
OTHER_ROWS = "\n".join(f"• {row}" for row in FOR_EVERYONE)

GAPS = {
    "an empty line": "\n",
    "two empty lines": "\n\n",
    "a page number": "Page 1 of 2\n",
    "a page number between empty lines": "\nPage 1 of 2\n\n",
    "a form feed": "\f\n",
    "stars": "***\n",
    "spaced stars": "* * *\n",
    "dashes": "- - -\n",
}


def marks_of(sheet: str) -> list[dict[str, Optional[Option]]]:
    """The mark of each line, for a model that names no piece and for one that names each."""
    return [{line.text: line.option for line in guide.statements} for guide in sorted_guides(sheet)]


def copies_for_the_others(sheet: str) -> list[str]:
    """What a patient without any of the conditions can read, for many answers of a model."""
    return [
        "\n".join(line.text for line in guide.statements if line.option is None)
        for guide in guides_of_many_answers(sheet)
    ]


def assert_rows_keep_their_heading(sheet: str, heading: str, rows: Sequence[str]) -> None:
    for guide in guides_of_many_answers(sheet):
        for row in rows:
            [line] = [line for line in guide.statements if row in line.text]
            assert line.text.startswith(heading)
            assert line.option is None


@pytest.mark.parametrize(
    "rule, option",
    [
        ("If you take a blood thinner, call us", Option.blood_thinner),
        ("If you have a drain, keep it dry", Option.drain),
        ("If you have a drain - pin it to your shirt", Option.drain),
        ("• If you take a blood thinner, call us", Option.blood_thinner),
        ("• If you have a drain, keep it dry", Option.drain),
        ("• If you have a drain - pin it to your shirt", Option.drain),
    ],
)
def test_only_the_finished_rule_is_for_some(rule: str, option: Option):
    for marks in marks_of(f"{rule}\n{OTHER_ROWS}\n"):
        assert marks == {rule.removeprefix("• "): option} | FOR_EVERYONE


@pytest.mark.parametrize("bullet", ["", "• "])
def test_a_list_that_may_belong_to_a_rule_is_asked_about(bullet: str):
    rule = "While you take opioids, avoid alcohol"
    for guide in sorted_guides(f"{bullet}{rule}\n{OTHER_ROWS}\n"):
        assert all(line.option is None for line in guide.statements)
        assert any(f"whether “{rule}” says" in problem.message for problem in problems_in(guide))


@pytest.mark.parametrize(
    "heading, items",
    [
        (
            "If you take a blood thinner, some pills are not safe",
            ["Aspirin", "Ibuprofen", "Naproxen"],
        ),
        ("If you have a cast, there are things you can't do", ["Swim", "Lift your child"]),
        ("Until your visit, avoid strenuous activity", ["Jogging", "Yard work"]),
        ("After 2 weeks, you can do more", ["Drive", "Swim"]),
        ("If you have a drain, take care of it", ["Pin it up", "Do not swim"]),
        ("If you have a drain, store it safely", ["Swim", "Take a bath"]),
        ("Until your stitches are out, wait", ["Swim", "Take a bath"]),
        ("If you take opioids, it is not safe", ["Drive", "Drink alcohol"]),
        ("If you take opioids, do not take them with", ["Alcohol", "Sleeping pills"]),
        ("If you have a cast, get help before you", ["Shower", "Climb stairs"]),
    ],
)
def test_a_list_stays_with_a_heading_that_has_a_verb(heading: str, items: Sequence[str]):
    rows = "\n".join(f"• {item}" for item in items)
    assert_rows_keep_their_heading(f"{heading}\n{rows}\n", heading, items)


@pytest.mark.parametrize("mark, mark_below", [("•", "o"), ("•", "-"), ("1.", "•"), ("-", "•")])
@pytest.mark.parametrize(
    "heading",
    [
        "If you take opioids, it is not safe",
        "After surgery, you must wait 6 weeks",
        "While you heal, you can't do everything",
        "Until your stitches are out, wait",
        "Before surgery, stop.",
        "If you take opioids, do not take them before",
    ],
)
def test_a_list_with_other_bullets_stays_with_its_heading(
    heading: str, mark: str, mark_below: str
):
    """As Word pastes a list within a list, without the spaces in front of it."""
    items = ["Drive", "Drink alcohol"]
    rows = "\n".join(f"{mark_below} {item}" for item in items)
    assert_rows_keep_their_heading(f"{mark} {heading}\n{rows}\n", heading, items)


def test_a_list_without_bullets_stays_with_a_heading_that_stops_in_the_middle():
    sheet = "If you take opioids, never take them before\n\nDriving\nWork\n"
    for guide in guides_of_many_answers(sheet):
        [line] = [line for line in guide.statements if "Work" in line.text]
        assert "never take them before Driving" in line.text


def test_a_list_with_the_same_bullets_stays_with_a_heading_that_leaves_it_open():
    heading, items = "If you take opioids, it is not safe", ["Drive", "Drink alcohol"]
    rows = "\n".join(f"• {item}" for item in items)
    assert_rows_keep_their_heading(f"• {heading}\n{rows}\n", heading, items)


@pytest.mark.parametrize("mark_below", ["o", "-"])
def test_a_finished_rule_leaves_rows_with_other_bullets_alone(mark_below: str):
    rule = "If you have a drain, keep it dry"
    rows = "\n".join(f"{mark_below} {row}" for row in FOR_EVERYONE)
    for marks in marks_of(f"• {rule}\n{rows}\n"):
        assert marks == {rule: Option.drain} | FOR_EVERYONE


@pytest.mark.parametrize(
    "heading",
    [
        "If you take a blood thinner, follow these steps",
        "If you take a blood thinner, be careful",
        "If you take a blood thinner, there are a few rules",
    ],
)
def test_the_review_page_asks_about_rows_that_lose_their_heading(heading: str):
    rows = ["Do not take it for 2 days", "Start it again on day 3"]
    for guide in guides_of_many_answers("\n".join([heading, *rows])):
        has_lost_it = any(
            row in line.text and heading not in line.text
            for row, line in product(rows, guide.statements)
        )
        assert not has_lost_it or any(heading in each.message for each in problems_in(guide))


def test_a_finished_rule_is_never_a_title():
    rule = "When you leave the hospital, keep it dry"
    for guide in guides_of_many_answers(f"{rule}\nPage 1 of 2\n• Eat fruit\n• Walk every day\n"):
        assert any(rule in line.text for line in guide.statements)


@pytest.mark.parametrize("clause", ["your skin needs care", "no heavy meals", "cover the spot"])
def test_the_review_page_asks_below_a_rule_that_may_be_a_heading(clause: str):
    """No list has every heading. So only a rule that surely says enough gets no question."""
    heading = f"If you had a skin graft, {clause}"
    for guide in sorted_guides(f"{heading}\n• Travel by plane\n"):
        [line] = [line for line in guide.statements if "Travel by plane" in line.text]
        is_asked = any(heading in problem.message for problem in problems_in(guide))
        assert heading in line.text or is_asked


def test_signs_below_the_following_keep_their_call():
    signs = ["Chest pain", "Trouble breathing"]
    sheet = "\n".join(["If you notice the following, call 911", *(f"• {sign}" for sign in signs)])
    for guide in sorted_guides(sheet):
        for sign in signs:
            [line] = [line for line in guide.statements if sign in line.text]
            assert line.action_level is ActionLevel.call_911


@pytest.mark.parametrize("gap", GAPS.values(), ids=GAPS)
def test_each_row_after_a_gap_is_for_everyone(gap: str):
    for marks in marks_of(f"{DRAIN_LIST}{gap}{OTHER_ROWS}\n"):
        assert marks == FOR_DRAINS | FOR_EVERYONE


def test_the_review_page_asks_about_rows_after_a_gap():
    asked = "“Eat more fiber” and 2 more are below “If you have a drain:” in your sheet"
    for guide in sorted_guides(f"{DRAIN_LIST}\n{OTHER_ROWS}\n"):
        assert [asked in problem.message for problem in problems_in(guide)].count(True) == 1


@pytest.mark.parametrize(
    "drain_list, other_rows",
    [
        ("   • Empty it\n   • Pin it up", "• Eat more fiber\n• Walk every day"),
        ("1. Empty it\n2. Pin it up", "1. Eat more fiber\n2. Walk every day"),
        ("a. Empty it\nb. Pin it up", "a. Eat more fiber\nb. Walk every day"),
        ("\n• Empty it\n\n• Pin it up", "\n\n• Eat more fiber\n\n• Walk every day"),
        ("\n• Empty it\n\n• Pin it up", "\nPage 1 of 2\n\n• Eat more fiber\n\n• Walk every day"),
    ],
    ids=[
        "further out",
        "numbers from 1 again",
        "letters from a again",
        "wider gap",
        "page break in a spaced list",
    ],
)
def test_rows_of_another_list_are_for_everyone(drain_list: str, other_rows: str):
    for marks in marks_of(f"If you have a drain:\n{drain_list}\n{other_rows}\n"):
        assert marks == {
            "If you have a drain: Empty it": Option.drain,
            "If you have a drain: Pin it up": Option.drain,
            "Eat more fiber": None,
            "Walk every day": None,
        }


@pytest.mark.parametrize(
    "rows",
    [
        "\n• Empty it\n\n• Pin it up\n\n• Keep it dry",
        "1. Empty it\n2. Pin it up\n3. Keep it dry",
        "o Empty it\no Pin it up\no Keep it dry",
        "a) Empty it\nb) Pin it up\nc) Keep it dry",
    ],
    ids=["spaced list", "numbers", "round bullets", "letters"],
)
def test_one_whole_list_keeps_its_condition(rows: str):
    for marks in marks_of(f"If you have a drain:\n{rows}\n"):
        assert marks == {
            "If you have a drain: Empty it": Option.drain,
            "If you have a drain: Pin it up": Option.drain,
            "If you have a drain: Keep it dry": Option.drain,
        }


def test_a_ban_goes_on_after_a_gap():
    """Without "Do not:", "Swim" would allow it."""
    for guide in guides_of_many_answers("Do not:\n• Drive\n• Lift\n\n• Swim\n• Smoke\n"):
        assert not {"Swim", "Smoke"} & {line.text for line in guide.statements}


def test_a_rule_between_two_other_rows_is_a_line_of_its_own():
    rows = [
        "Take ibuprofen with food",
        "If you have a drain, empty it daily",
        "Call 911 for chest pain or trouble breathing",
        "Walk every day",
    ]
    for marks in marks_of("\n".join(f"• {row}" for row in rows)):
        assert marks["If you have a drain, empty it daily"] is Option.drain


def test_rows_below_a_sentence_that_a_page_may_have_cut_are_for_everyone():
    sheet = (
        "If you take acetaminophen:\n• Do not take more than 3,000 mg in 24 hours\nPage 1 of 2\n"
        f"Food and drink\n{OTHER_ROWS}\n"
    )
    for marks in marks_of(sheet):
        assert FOR_EVERYONE.items() <= marks.items()


def test_rows_without_bullets_after_a_page_break_are_for_everyone():
    sheet = (
        "If you have stitches to take out:\nSee us 10 days after surgery\nPage 1 of 2\n"
        "Do not lift your child for 2 weeks\nEat more fiber\n"
    )
    for copy in copies_for_the_others(sheet):
        assert "Do not lift your child for 2 weeks" in copy
        assert "Eat more fiber" in copy


def test_a_list_below_a_paragraph_for_everyone_is_for_everyone_too():
    sheet = (
        "• If you take a blood thinner:\nAsk us when to start it again.\n\n"
        "Eat more fiber.\n   o Bring this sheet to your visit\n"
    )
    for copy in copies_for_the_others(sheet):
        assert "Bring this sheet to your visit" in copy


def test_rows_without_bullets_below_a_bulleted_list_are_for_everyone():
    sheet = (
        "If you have stitches to take out\n• See us 10 days after surgery\n"
        "Use ice for 20 minutes at a time\nDo not drink alcohol for 48 hours\nEat more fiber\n"
    )
    for copy in copies_for_the_others(sheet):
        assert "Use ice for 20 minutes at a time" in copy
        assert "Do not drink alcohol for 48 hours" in copy
        assert "Eat more fiber" in copy


CONDITIONS = [
    "If you have a drain:\nEmpty it\nPin it up",
    "• If you have a drain:\nEmpty it\nPin it up",
    "If you have a drain:\n{0} Empty it\n{1} Pin it up",
    "If you have a drain\n{0} Empty it\n{1} Pin it up",
    "• If you have a drain:\n{0} Empty it\n{1} Pin it up",
    "If you have a drain, keep it dry",
    "{0} If you have a drain, keep it dry",
    "{0} Rest today\n{1} If you take a blood thinner, call us",
]
MARKS = {
    "bullets": "••••",
    "dashes": "----",
    "other bullets": "••--",
    "numbers": ("1.", "2.", "1.", "2."),
}


@pytest.mark.parametrize("marks", MARKS.values(), ids=MARKS)
@pytest.mark.parametrize("condition", CONDITIONS)
def test_no_mix_of_conditions_gaps_and_lists_hides_a_row(condition: str, marks: Sequence[str]):
    gaps = ["\n", "Page 1 of 2\n", "***\n"]
    for gap, (first, second) in product(gaps, [marks[2:], "••", ("   o", "   o"), ("", "")]):
        other_rows = f"{first} Eat more fiber\n{second} No tub baths for 2 weeks after surgery"
        sheet = f"{condition.format(*marks)}\n{gap}{other_rows}\n"
        for copy in copies_for_the_others(sheet):
            assert "Eat more fiber" in copy, sheet
            assert "No tub baths for 2 weeks after surgery" in copy, sheet
