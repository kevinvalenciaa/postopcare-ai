"""Sentences that a page or a list number cuts in two, and that come out whole all the same."""

from __future__ import annotations

from typing import Optional

import pytest

from core.checks import Kind
from core.patient_groups import LineGroup, group_of
from db.models import GuideVersion
from tests.pasted_sheets import problems_in, sorted_guides

_IS_NOT_WHOLE = {Kind.lost_words, Kind.dropped_dont, Kind.mixed_sides}


def lines_of(sheet: str) -> list[str]:
    """The guide's lines, if they are the same whatever the model answers."""
    one, other = ([line.text for line in guide.statements] for guide in sorted_guides(sheet))
    assert one == other
    return one


def avoided(sheet: str) -> list[str]:
    guide = next(sorted_guides(sheet))
    return [line.text for line in guide.statements if group_of(line) is LineGroup.avoid]


def first_day_of(sheet: str, words: str) -> Optional[int]:
    guide = next(sorted_guides(sheet))
    return next(line.first_day for line in guide.statements if words in line.text)


def is_whole(guide: GuideVersion) -> bool:
    return not any(problem.kind in _IS_NOT_WHOLE for problem in problems_in(guide))


_NOTICES = [
    "Please turn over",
    "please turn over",
    "\nPlease turn over\n",
    "Please turn over.",
    "Please see the other side",
    "Please turn over\nPage 1 of 2",
    "Please turn over\n\nPage 2 of 2\nHarbor Joint Institute\n",
    "(over)",
    "Continued on the next page",
    "Page 1 of 2",
]


@pytest.mark.parametrize("notice", _NOTICES)
@pytest.mark.parametrize(
    ("opening", "rest"),
    [
        ("Do not", "put weight on your left leg."),
        ("Never", "put weight on your left leg."),
        ("Avoid", "putting weight on your left leg."),
        ("Try not to", "put weight on your left leg."),
        ("Try not to", "lift."),
        ("Be careful not to", "put weight on your left leg."),
        ("You should try not to", "put weight on your left leg."),
        ("Try to avoid", "putting weight on your left leg."),
        ("Do not drive until", "you see your surgeon."),
        ("Do not lift more than", "10 pounds."),
    ],
)
def test_notice_is_taken_out_of_a_dont(opening: str, notice: str, rest: str):
    [line] = avoided(f"{opening}\n{notice}\n{rest}")
    assert line.replace(":", "") == f"{opening} {rest}"


@pytest.mark.parametrize("notice", [*_NOTICES, "Questions? Call 555-0100"])
def test_notice_in_a_dont_leaves_nothing_to_settle(notice: str):
    sheet = f"Try not to\n{notice}\nput weight on your left leg."
    assert all(map(is_whole, sorted_guides(sheet)))


@pytest.mark.parametrize(
    "between", ["", "Please turn over\n", "Call us with questions: 402-555-0136\n"]
)
def test_capital_letter_below_try_not_to_does_not_matter(between: str):
    sheet = f"Try not to\n{between}Put weight on your left leg."
    assert avoided(sheet) == ["Try not to: Put weight on your left leg."]


@pytest.mark.parametrize("advice", ["Rest at home.", "Take your pills with food."])
def test_good_advice_below_try_not_to_is_no_dont(advice: str):
    assert avoided(f"Try not to\n{advice}") == []


@pytest.mark.parametrize(
    "sheet",
    [
        "{}\nRest often.",
        "1. Keep the cut dry.\n2. {}\n3. Rest often.",
        "• Keep the cut dry.\n• {}\n• Rest often.",
        "Rest often. {}",
    ],
)
def test_layout_around_a_cut_dont_does_not_matter(sheet: str):
    cut = sheet.format("Try not to\nPlease turn over\nput weight on your left leg.")
    [line] = avoided(cut)
    assert line.replace(":", "") == "Try not to put weight on your left leg."


@pytest.mark.parametrize("opening", ["Do", "Keep it dry. Do"])
def test_notice_does_not_tear_do_and_not_apart(opening: str):
    sheet = f"{opening}\nPlease turn over\nnot put cream on the wound."
    [line] = avoided(sheet)
    assert line.replace(":", "") == "Do not put cream on the wound."


def test_turn_over_can_be_advice():
    assert "Turn over every 2 hours." in lines_of("Rest in bed.\nTurn over every 2 hours.")


@pytest.mark.parametrize(
    ("sheet", "line"),
    [
        (
            "You may drive after week\n6. You may shower after 2 days.",
            "You may drive after week 6.",
        ),
        ("You may drive after week\n6.\nYou may shower daily.", "You may drive after week 6."),
        ("You may drive after week\n6.\tYou may shower daily.", "You may drive after week 6."),
        ("You may drive after week\n6.\tYou may shower daily.", "You may shower daily."),
        ("You may drive after week\n6\nYou may shower daily.", "You may drive after week 6"),
        ("You may drive again after week\n12.\nCall us.", "You may drive again after week 12."),
        ("Keep it dry. You may drive after week\n6. Call us.", "You may drive after week 6."),
        (
            "You can go back to sports after week\n12. Ask us.",
            "You can go back to sports after week 12.",
        ),
        ("Start your Eliquis again on day\n5.\nCall us.", "Start your Eliquis again on day 5."),
        ("Remove the bandage on day\n3.\nKeep it dry.", "Remove the bandage on day 3."),
        ("Wear the sling until week\n6.\nKeep it dry.", "Wear the sling until week 6."),
        (
            "Your follow-up visit is on December\n12.\nCall us.",
            "Your follow-up visit is on December 12.",
        ),
        ("You may lift up to\n10.\nRest at home.", "You may lift up to 10."),
        ("Do not drive until week\n6. You may shower daily.", "Do not drive until week 6."),
        ("No lifting until week\n12.\nRest at home.", "No lifting until week 12."),
        ("Do not lift more than\n10.\npounds", "Do not lift more than 10 pounds"),
    ],
)
def test_number_goes_back_into_its_sentence(sheet: str, line: str):
    assert line in lines_of(sheet)


def test_number_in_its_sentence_sets_the_first_day():
    sheet = "You may drive after week\n6. You may shower after 2 days."
    assert first_day_of(sheet, "drive") == 42


@pytest.mark.parametrize(
    "sheet",
    [
        "5. Wear the sling until week\n6. Keep the cut dry.",
        "1. You may drive after week\n2. Keep the cut dry.\n3. Rest.",
    ],
)
def test_number_of_a_list_that_goes_on_is_no_part_of_a_sentence(sheet: str):
    assert "Keep the cut dry." in lines_of(sheet)


@pytest.mark.parametrize(
    "sheet",
    [
        "11. Keep it dry.\n12.\nDo not drive.",
        "Rest at home.\n12.\nDo not drive.",
    ],
)
def test_number_below_a_whole_sentence_is_a_list_mark(sheet: str):
    assert not any("12" in line for line in lines_of(sheet))
