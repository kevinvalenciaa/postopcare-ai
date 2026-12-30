"""What is listed under "Warning signs" tells the patient to get in touch."""

import pytest

from core.action_words import action_level_of
from core.guide_days import EVERY_DAY, days_in
from core.sheets.assembly import SheetLine, assemble
from core.sheets.pieces import split_into_pieces
from core.sheets.reply import SortedLine, SortReply
from core.sheets.wording import opens_a_list
from db.models import ActionLevel, Topic

WARNING_HEADINGS = [
    "Warning signs",
    "WARNING SIGNS (any of these)",
    "5. Warning signs",
    "Know the warning signs",
    "Watch for these warning signs",
    "Danger signs",
    "Danger signs after surgery",
    "Serious symptoms",
    "Red flags",
    "Signs of infection",
    "Signs and symptoms of a blood clot",
    "Infection symptoms",
    "Symptoms to report",
    "Things to watch for",
    "What to look out for",
    "Watch for",
    "Report any of these",
    "Symptoms that are not normal",
    "Reasons to worry",
    "When to get help",
    "When should I get help?",
    "When to worry",
    "When to seek care",
    "When should I call?",
    "Get help right away",
    "Seek care if",
]
OTHER_HEADINGS = [
    "Warning",
    "Emergency contact",
    "Normal signs of healing",
    "Common symptoms",
    "What is normal",
    "To avoid serious problems",
    "Managing symptoms at home",
    "Help at home",
    "Get help with",
    "When to shower",
    "When to see your surgeon",
    "What to expect",
    "Things to avoid",
    "Do not",
    "Wound care",
    "If you have no warning signs",
]


def with_a_colon(heading: str) -> str:
    return heading if heading.endswith("?") else f"{heading}:"


def lines_the_model_calls_advice(sheet: str) -> list[SheetLine]:
    """The lines when the model misses every warning."""
    pieces = split_into_pieces(sheet)
    lines = [
        SortedLine(
            pieces=[piece.number], topic=Topic.other, action_level=ActionLevel.none
        )
        for piece in pieces
    ]
    return list(assemble(pieces, SortReply(lines=lines, left_out=[])).lines)


@pytest.mark.parametrize(
    "suggested", [ActionLevel.none, ActionLevel.normal, ActionLevel.call_911]
)
@pytest.mark.parametrize("heading", WARNING_HEADINGS)
def test_listed_warning_says_to_call_the_clinic(heading: str, suggested: ActionLevel):
    line = f"{with_a_colon(heading)} Yellow skin or eyes"
    assert action_level_of(line, suggested) is ActionLevel.call_clinic


@pytest.mark.parametrize("heading", OTHER_HEADINGS)
def test_other_heading_does_not_say_to_call(heading: str):
    line = f"{with_a_colon(heading)} Yellow skin or eyes"
    assert action_level_of(line, ActionLevel.none) is ActionLevel.none


@pytest.mark.parametrize(
    "text",
    [
        "Warning signs: Call 911 for chest pain",
        "Danger signs: Go to the emergency room if you faint",
        "When to get emergency help: Chest pain",
        "Emergencies: Chest pain",
    ],
)
def test_listed_warning_goes_under_911_only_if_its_words_say_so(text: str):
    assert action_level_of(text, ActionLevel.none) is ActionLevel.call_911


@pytest.mark.parametrize(
    "text",
    [
        "Watch for signs of infection.",
        "Watch for signs of infection. Change the bandage every day.",
        "Signs of infection are redness and pus. Keep the cut clean.",
    ],
)
def test_sentence_about_warnings_is_no_heading(text: str):
    assert action_level_of(text, ActionLevel.none) is ActionLevel.none


@pytest.mark.parametrize("heading", WARNING_HEADINGS)
def test_warning_heading_opens_a_list(heading: str):
    assert opens_a_list(heading)


@pytest.mark.parametrize(
    "sheet",
    [
        "Warning signs\n• Yellow skin or eyes\n• No bowel movement for 3 days",
        "Warning signs:\n- Yellow skin or eyes\n- No bowel movement for 3 days",
        "WARNING SIGNS\nYellow skin or eyes\nNo bowel movement for 3 days",
        "DANGER SIGNS AFTER SURGERY\n• Yellow skin or eyes\n• No bowel movement for 3 days",
        "When to get help\n\n• Yellow skin or eyes\n• No bowel movement for 3 days",
    ],
)
def test_whole_list_is_filed_under_call_us_whatever_the_model_says(sheet: str):
    lines = lines_the_model_calls_advice(sheet)
    assert "Yellow skin or eyes" in lines[0].text
    assert "No bowel movement for 3 days" in lines[-1].text
    assert {line.action_level for line in lines} == {ActionLevel.call_clinic}


def test_list_of_warnings_ends_at_the_next_heading():
    *_, last = lines_the_model_calls_advice(
        "Warning signs\n• Yellow skin or eyes\n\nActivity\n• Walk every day"
    )
    assert (last.text, last.action_level) == ("Walk every day", ActionLevel.none)


@pytest.mark.parametrize(
    "text",
    [
        "Warning signs: No bowel movement for 3 days",
        "Problems: No bowel movement for 3 days",
        "No bowel movement for 3 days.",
        "Fever for 2 days",
        "Can’t keep fluids down for 24 hours",
    ],
)
def test_symptom_that_lasts_is_shown_every_day(text: str):
    assert days_in(text, Topic.other) == EVERY_DAY
