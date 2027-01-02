"""What a page repeats at its top or bottom goes, and a warning sign that comes back stays.

"Your leg turns blue" can stand beside every page number, because it is in a list on each page.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

import pytest

from core.checks import Kind, Problem
from core.checks.rules import check_guide
from core.licences import Licence
from core.sheets.page_breaks import on_one_page
from db.models import (
    ActionLevel,
    Guide,
    GuideVersion,
    Option,
    Origin,
    Source,
    Statement,
    Topic,
)
from tests.test_sheet_page_breaks import results_of

TODAY = date(2026, 12, 30)


def pages(*texts: str) -> str:
    """Each with its number at the bottom."""
    of_all = len(texts)
    return "\n".join(f"{text}\nPage {n} of {of_all}" for n, text in enumerate(texts, start=1))


def taken_out_of(sheet: str) -> set[str]:
    rows = on_one_page(sheet).page_furniture
    return {row for row in rows if not row.startswith("Page ")}


def questions_about_headers(sheet: str) -> list[list[Problem]]:
    """For several answers of the model."""
    return [
        [problem for problem in _problems_in(sheet, result) if "page header" in problem.message]
        for result in results_of(sheet)
    ]


def _problems_in(sheet: str, result) -> tuple[Problem, ...]:
    source = Source(
        publisher="Your clinic",
        title="The sheet you pasted",
        licence=Licence.clinic,
        credit="Your clinic",
        text=sheet,
        fetched_on=TODAY,
        left_out=list(result.left_out),
    )
    lines = [
        Statement(
            position=position,
            topic=line.topic,
            text=line.text,
            action_level=line.action_level,
            origin=Origin.clinic,
            source=source,
        )
        for position, line in enumerate(result.lines)
    ]
    guide = GuideVersion(guide=Guide(operation_name="Hip"), sources=[source], statements=lines)
    return check_guide(guide, None, TODAY).problems


# Rows that stay


def test_a_sign_beside_one_page_number_and_near_the_end_of_the_text_stays():
    sheet = (
        "Walk every day.\nPage 1 of 2\nCall us if:\nYou have a rash.\nYour leg turns blue.\n\n"
        "Call us if:\nYour leg turns blue.\nYou feel faint."
    )
    for result in results_of(sheet):
        assert any("Your leg turns blue" in line.text for line in result.lines)


@pytest.mark.parametrize(
    "row",
    [
        "Your leg turns blue",
        "Heavy Bleeding",
        "Yellow Discharge",
        "You feel faint",
        "Pus",
        "Racing Heart",
        "Blurry Vision",
        "Pain Following Surgery",
        "Redness Around the Repair",
        "Bulge Over the Hernia Repair",
        "Fever Post-Surgery",
        "Chest Pain / Heart Surgery",
        "Infected Repair",
    ],
)
def test_a_symptom_is_never_taken_for_a_header(row: str):
    assert taken_out_of(pages(f"Rest.\n\n{row}", f"Walk.\n\n{row}", f"Sit.\n\n{row}")) == set()


@pytest.mark.parametrize("row", ["Do not drive", "No tub baths", "Walk every hour", "Avoid stairs"])
def test_what_to_do_or_not_is_never_taken_for_a_header(row: str):
    assert taken_out_of(pages(f"Rest.\n\n{row}", f"Sit.\n\n{row}")) == set()


@pytest.mark.parametrize("opening", ["Call us if:", "Call 911 if:", "Do not:", "Avoid:"])
@pytest.mark.parametrize("row", ["Arm goes limp", "Chew gum", "Stitches pop open"])
@pytest.mark.parametrize("gap", ["", "\n"])
def test_a_row_in_a_list_is_never_taken_for_a_header(opening: str, row: str, gap: str):
    page = f"{opening}\n{gap}Golf\n{row}"
    assert taken_out_of(pages(page, page)) == set()


def test_a_row_in_a_list_that_goes_on_after_a_page_break_stays():
    sheet = (
        "Call us if:\nGolf\n\nPage 1 of 3\n\nArm goes limp\nPage 2 of 3\nArm goes limp\nPage 3 of 3"
    )
    assert taken_out_of(sheet) == set()


@pytest.mark.parametrize("above", ["Do not drive until", "Your visit:", "See us on"])
def test_a_date_that_the_row_above_needs_stays(above: str):
    page = f"{above}\nJanuary 3, 2027"
    assert taken_out_of(pages(page, page)) == set()


# Rows that go


@pytest.mark.parametrize("page_count", [2, 3])
@pytest.mark.parametrize("is_at_the_top", [True, False], ids=["header", "footer"])
@pytest.mark.parametrize(
    "row",
    [
        "Harbor Joint Institute",
        "Harbor Joint Institute • 402-555-0136",
        "Harbor Pain Center",
        "Discharge Instructions: Total Hip Replacement",
        "Breast Lump Removal",
        "Breast Lump Removal Surgery",
        "Phone: 402-555-0136",
        "Questions? 402-555-0136",
        "Printed 12/29/2026 10:32 AM",
        "December 29, 2026",
        "1200 Main Street, Omaha, NE 68114",
        "www.harborjoint.example",
    ],
)
def test_what_a_page_repeats_still_goes(row: str, is_at_the_top: bool, page_count: int):
    texts = ["Rest at home.\nSit up.", "Call us if:\n• Chills\n• Pus", "Wear the boot.\nSleep."]
    bodies = [f"{row}\n{text}" if is_at_the_top else f"{text}\n{row}" for text in texts]
    sheet = pages(*bodies[:page_count])
    assert row not in on_one_page(sheet).text
    assert questions_about_headers(sheet) == [[]] * 4


def test_a_name_we_do_not_know_goes_from_the_top_of_every_page():
    sheet = pages("Rivertown Ortho\nRest at home.", "Rivertown Ortho\nSit up.")
    assert "Rivertown Ortho" not in on_one_page(sheet).text


# Rows that go with a question


@pytest.mark.parametrize(
    ("row", "sheet"),
    [
        (
            "Metallic Taste",
            pages("Call us if:\nPus\nMetallic Taste", "Call 911 if:\nMetallic Taste"),
        ),
        ("Fall Risk", pages("Fall Risk\nRest at home.", "Fall Risk\nSit up.")),
        ("Up to 2 pillows", pages("Rest.\n\nUp to 2 pillows", "Sit up.\n\nUp to 2 pillows")),
        ("Arm goes limp", "Call us if:\nPus\nArm goes limp    Page 1 of 2\nSit up.\nPage 2 of 2"),
    ],
)
def test_a_header_that_may_be_advice_is_a_question(row: str, sheet: str):
    for questions in questions_about_headers(sheet):
        assert [(each.kind, each.message.split("”")[0]) for each in questions] == [
            (Kind.missing, f"“{row}")
        ]


def test_a_header_that_may_be_advice_is_listed_as_left_out():
    sheet = pages("Fall Risk\nRest at home.", "Fall Risk\nSit up.")
    for result in results_of(sheet):
        assert "Fall Risk" in result.left_out


def is_asked_beside(line: Statement, row: str) -> bool:
    sheet = pages(f"Rest at home.\n\n{row}", f"Sit up.\n\n{row}")
    source = Source(text=sheet, licence=Licence.clinic, publisher="", title="", credit="")
    guide = GuideVersion(guide=Guide(operation_name="Hip"), sources=[source], statements=[line])
    return any(
        "We took it for" in each.message for each in check_guide(guide, None, TODAY).problems
    )


def own_line(text: str, option: Optional[Option] = None) -> Statement:
    return Statement(
        position=0,
        topic=Topic.other,
        text=text,
        action_level=ActionLevel.none,
        origin=Origin.clinician,
        option=option,
    )


@pytest.mark.parametrize(
    ("row", "line"),
    [
        ("Fall Risk", "You have a high risk of a fall."),
        ("Up to 2 pillows", "Sleep on up to 2 pillows."),
    ],
)
def test_a_line_with_its_words_answers_the_question(row: str, line: str):
    assert not is_asked_beside(own_line(line), row)


@pytest.mark.parametrize("line", ["Use 4 pillows.", "Use at least 2 pillows.", "Use pillows."])
def test_a_line_with_another_amount_does_not_answer_the_question(line: str):
    assert is_asked_beside(own_line(line), "Up to 2 pillows")


def test_a_line_for_some_patients_does_not_answer_the_question():
    line = own_line("Opioids raise your risk of a fall.", Option.opioid)
    assert is_asked_beside(line, "Fall Risk")


@pytest.mark.parametrize(
    "row",
    [
        "Lakeshore Orthopedics, knee replacement",
        "Cedar Valley Heart Center booklet HB-12,",
        "Harbor Pain Center - hip replacement",
        "Lakeshore Orthopedics, left knee replacement, form 118",
        "knee replacement",
        "Breast Lump Removal",
        "booklet HB-12",
    ],
)
def test_name_of_the_clinic_the_surgery_or_the_booklet_is_no_question(row: str):
    assert not is_asked_beside(own_line("Rest at home."), row)


@pytest.mark.parametrize(
    "row",
    [
        "Lakeshore Orthopedics, fall risk",
        "Lakeshore Orthopedics, metallic taste",
        "Lakeshore Orthopedics, knee precautions",
        "Lakeshore Orthopedics, up to 2 pillows",
        "Lakeshore Orthopedics, latex allergy",
        "High-Risk Medical Group, knee replacement",
        "knee replacement, left leg",
        "booklet HB-12, two pillows",
        "Sore joint, knee replacement",
        "Fall Risk, Hip Surgery",
        "Latex Allergy, Knee Surgery",
        "Caution: hernia repair",
        "Weight bearing only following surgery",
    ],
)
def test_name_with_anything_else_is_a_question(row: str):
    assert is_asked_beside(own_line("Rest at home."), row)
