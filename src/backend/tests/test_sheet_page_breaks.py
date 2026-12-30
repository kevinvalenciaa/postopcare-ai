"""A sentence that a page break cuts in two is one sentence, and "do not" keeps its other half.

"Do not", a page number and "put cream on it." must never become a line that says to use cream.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

import pytest

from core.avoid_rule import is_avoid_line
from core.checks.findings import Kind as ProblemKind
from core.llm_client import ModelReply
from core.sheets import sorter
from core.sheets.assembly import SortedSheet, assemble
from core.sheets.page_breaks import on_one_page
from core.sheets.pieces import split_into_pieces
from core.sheets.reply import SortedLine, SortReply
from db.models import ActionLevel, Topic
from tests.test_check_rules import kinds, line
from tests.test_sheet_tables import lines_of

BREAKS = {
    "one empty line": "\n",
    "two empty lines": "\n\n",
    "a number": "1\n",
    "a number between empty lines": "\n1\n\n",
    "a number between dashes": "- 1 -\n",
    "Page 2 of 3": "Page 2 of 3\n",
    "Page 2 of 3 between empty lines": "\nPage 2 of 3\n\n",
    "a clinic with its phone number": "Harbor Joint Institute • 402-555-0136\n",
    "a clinic with its phone number behind a comma": "Harbor Joint Institute, 402-555-0136\n",
    "a clinic with its page number": "Harbor Joint Institute              Page 2 of 3\n",
    "a date": "12/29/2026\n",
    "a date between empty lines": "\nDecember 29, 2026\n\n",
    "when it was printed": "Printed 12/29/2026 10:32 AM\n",
    "a footer and a header": "\n1\nHarbor Joint Institute • 402-555-0136\n\n",
}
FIRST_HALF_AND_REST = [
    ("Do not", "put cream, oil or powder near the wound."),
    ("Do", "not put cream, oil or powder near the wound."),
    ("Do not take", "Tylenol with your pain medicine."),
    ("Do not take Tylenol with", "your pain medicine."),
    ("Never take Advil or", "Motrin while you are using Eliquis."),
    ("Avoid the", "hot tub for 6 weeks."),
    ("Do not bend your hip past", "90 degrees for 6 weeks."),
    ("Do not bend your hip past 90", "degrees for 6 weeks."),
    ("For 6", "weeks, do not cross your legs."),
]
LAYOUTS = {
    "numbered sections": "1. Rest at home.\n2. Wound care. Keep it dry. {}\n3. See us in 2 weeks.",
    "a list": "• Rest at home.\n• {}\n• See us in 2 weeks.",
    "plain text": "Rest at home. Keep it dry. {}\nSee us in 2 weeks.",
    "a row of its own": "Keep it dry.\n{}\nSee us in 2 weeks.",
}

at_every_break = pytest.mark.parametrize(
    "page_break", BREAKS.values(), ids=BREAKS.keys()
)
in_every_layout = pytest.mark.parametrize(
    "layout", LAYOUTS.values(), ids=LAYOUTS.keys()
)
for_every_half = pytest.mark.parametrize(
    ("first_half", "rest"),
    FIRST_HALF_AND_REST,
    ids=[first for first, _ in FIRST_HALF_AND_REST],
)


def answers(sheet: str) -> Iterator[SortReply]:
    """Every piece forgotten, left out, in a line of its own, or in one line with the next."""
    numbers = [piece.number for piece in split_into_pieces(sheet)]
    yield SortReply(lines=[], left_out=[])
    yield SortReply(lines=[], left_out=numbers)
    yield _reply([[number] for number in numbers])
    yield _reply([list(pair) for pair in zip(numbers, numbers[1:])])


def _reply(groups: list[list[int]]) -> SortReply:
    return SortReply(
        lines=[
            SortedLine(pieces=group, topic=Topic.other, action_level=ActionLevel.none)
            for group in groups
        ],
        left_out=[],
    )


def results_of(sheet: str) -> Iterator[SortedSheet]:
    return (assemble(split_into_pieces(sheet), reply) for reply in answers(sheet))


def words_of(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


@at_every_break
@in_every_layout
@for_every_half
def test_the_two_halves_of_a_dont_are_one_sentence_again(
    first_half: str, rest: str, layout: str, page_break: str
):
    sheet = layout.format(f"{first_half}\n{page_break}{rest}")
    for result in results_of(sheet):
        shown = [words_of(line.text) for line in result.lines]
        assert any(words_of(f"{first_half} {rest}") in line for line in shown), shown


# Rows that may or may not belong to the page


UNKNOWN_ROWS = [
    "Rivertown Ortho",
    "Questions? Call 402-555-0136",
    "Call us with questions.",
]


@pytest.mark.parametrize("between", UNKNOWN_ROWS)
@pytest.mark.parametrize(
    ("first_half", "rest"),
    [
        ("Do not", "put cream, oil or powder near the wound."),
        ("Do not take", "Tylenol with your pain medicine."),
        ("Never take Advil or", "Motrin while you are using Eliquis."),
        ("Avoid the", "hot tub for 6 weeks."),
        ("Don't drive for", "2 weeks or while you take opioids."),
    ],
)
def test_halves_that_may_belong_together_are_one_problem_to_settle(
    first_half: str, rest: str, between: str
):
    sheet = (
        f"1. Rest at home.\n2. Wound care. Keep it dry. {first_half}\n{between}\n{rest}"
    )
    for result in results_of(sheet):
        [cut] = [
            each.text for each in result.lines if words_of(rest) in words_of(each.text)
        ]
        assert first_half in cut
        assert is_avoid_line(cut) or ProblemKind.mixed_sides in kinds(line(cut))


@pytest.mark.parametrize("opening", ["Do not", "Never take", "Avoid the"])
def test_what_follows_half_a_dont_is_never_advice(opening: str):
    for result in results_of(
        f"Keep it dry. {opening}\n\nTylenol PM\n\nSee us in 2 weeks."
    ):
        [line_] = [each.text for each in result.lines if "Tylenol PM" in each.text]
        assert opening in line_


@pytest.mark.parametrize(
    "sheet",
    [
        "Do not\nDrive\nSwim",
        "Never take\nAdvil\nMotrin",
        "HOLD OFF ON\nTake aspirin after 3 days.\nDriving.\nSmoking.",
    ],
)
def test_half_a_dont_above_a_list_is_its_heading(sheet: str):
    heading, *items = sheet.split("\n")
    text = "\n".join(lines_of(sheet))
    assert text.startswith(heading) and all(item in text for item in items)
    assert len(split_into_pieces(sheet)) == 1 + len(items)


# Lists of don'ts


ITEMS = ["Drive", "Swim in a pool", "Lift a child"]
LISTS = {
    "bullets below Do not:": ("Do not:", "• {}"),
    "sentences with bullets below Never": ("Never", "• {}."),
    "bare rows below Things to avoid": ("Things to avoid", "{}"),
    "bare sentences below Avoid": ("Avoid", "{}."),
}
FOOTERS_OF_A_LIST = {
    **BREAKS,
    "a clinic with its phone number behind a colon": "Harbor Joint Institute: 402-555-0136\n",
    "a clinic with its address": "Harbor Joint Institute\n1200 Main Street, Omaha, NE 68114\n",
    "a clinic's website": "www.harborjoint.example\n",
    "a phone number for questions": "Questions? Call 402-555-0136\n",
    "a sentence about questions": "Call us with questions.\n",
}


@pytest.mark.parametrize(
    "footer", FOOTERS_OF_A_LIST.values(), ids=FOOTERS_OF_A_LIST.keys()
)
@pytest.mark.parametrize(("heading", "row"), LISTS.values(), ids=LISTS.keys())
@pytest.mark.parametrize("rows_above", [1, 2, 3])
def test_a_page_break_in_a_list_of_donts_makes_none_of_them_advice(
    heading: str, row: str, footer: str, rows_above: int
):
    rows = [heading, *map(row.format, ITEMS)]
    above, below = "\n".join(rows[:rows_above]), "\n".join(rows[rows_above:])
    for result in results_of(
        f"Rest at home.\n\n{above}\n{footer}{below}\n\nSee us in 2 weeks."
    ):
        for text in (each.text for each in result.lines):
            if any(item in text for item in ITEMS):
                assert is_avoid_line(text) or ProblemKind.mixed_sides in kinds(
                    line(text)
                ), text


def test_an_unknown_row_above_the_items_does_not_take_their_heading():
    for result in results_of("Do not:\nRivertown Ortho\n• Drive\n• Swim in a pool"):
        assert all(is_avoid_line(each.text) for each in result.lines), result.lines


def test_a_phone_number_for_questions_goes_to_the_end():
    sheet = "Do not:\n• Drive\nQuestions? Call 402-555-0136\n• Swim"
    assert lines_of(sheet) == ["Do not:\nDrive\nSwim", "Questions? Call 402-555-0136"]


@pytest.mark.parametrize("item", ["Tylenol 3", "Group Sports", "Hospital Visits"])
def test_an_item_that_looks_like_a_name_stays_in_its_list(item: str):
    assert on_one_page(f"Avoid:\nDriving\n{item}\nSwimming").page_furniture == ()


# "Do" and "not"


def test_not_goes_with_do_across_a_page_break():
    sheet = on_one_page(
        "Do\n\nPage 2 of 3\nHarbor Joint Institute\n\nnot put cream on it."
    )
    assert sheet.text == "Do not\nput cream on it."


@pytest.mark.parametrize("advice", ["Walk every hour but", "Short walks outside"])
def test_not_stays_with_the_advice_right_above_it(advice: str):
    sheet = f"DO\n{advice}\nnot on stairs."
    assert on_one_page(sheet).text == sheet


def test_not_goes_with_do_at_the_end_of_a_paragraph_whatever_is_in_between():
    sheet = on_one_page("Keep it dry. Do\nRivertown Ortho\nnot put cream on it.")
    assert sheet.text.startswith("Keep it dry. Do not\n")


# What a page adds


HIP_SHEET = """Harbor Joint Institute • 402-555-0136
Rest at home.
Page 1 of 2
Harbor Joint Institute • 402-555-0136
Walk every hour.
Page 2 of 2"""


def test_what_a_page_adds_is_left_out_whatever_the_model_says():
    for result in results_of(HIP_SHEET):
        assert (
            " ".join(each.text for each in result.lines)
            == "Rest at home. Walk every hour."
        )
        assert result.left_out == (
            "Harbor Joint Institute • 402-555-0136",
            "Page 1 of 2",
            "Harbor Joint Institute • 402-555-0136",
            "Page 2 of 2",
        )


def test_the_model_does_not_see_what_a_page_adds(monkeypatch: pytest.MonkeyPatch):
    prompts: list[str] = []

    def answer(prompt: str, **_: object) -> ModelReply:
        prompts.append(prompt)
        return ModelReply(text=_reply([[1], [2]]).model_dump_json(), model="a-model")

    monkeypatch.setattr(sorter, "generate_json", answer)
    sorter.sort_sheet(HIP_SHEET)
    assert prompts == ["[1] Rest at home.\n[2] Walk every hour."]


def test_a_page_break_does_not_end_a_list():
    lines = lines_of("Do not:\n• Drive\nPage 1 of 2\n• Swim")
    assert lines == ["Do not: Drive", "Do not: Swim"]


@pytest.mark.parametrize(
    "sheet",
    [
        "Do not lift more than\n10\npounds for 2 weeks.",
        "Do not drive until\nMarch 3, 2026\nor lift.",
        "If you have a fever, call us at\n402-555-0136\nright away.",
        "Take these:\nTylenol 500 mg\nTylenol 500 mg",
        "Call us:\nHarbor Joint Institute\n402-555-0136",
        "Do not walk\non\nyour left foot.",
        "Do not take\nTylenol 3\nwith alcohol.",
        "Do not take\nExtra Strength Tylenol\nwith alcohol.",
        "Do not use\nMedical Grade Adhesive\non the cut.",
    ],
)
def test_a_row_that_belongs_to_the_text_stays(sheet: str):
    assert on_one_page(sheet).page_furniture == ()


@pytest.mark.parametrize(
    ("above", "row", "below"),
    [
        ("Do not drive until", "March 3, 2026", "or lift."),
        (
            "If you have a fever, call",
            "Harbor Joint Institute, 402-555-0136",
            "right away.",
        ),
        ("Take these:", "Tylenol 500 mg", "Tylenol 500 mg"),
        ("Do not take", "Tylenol 3", "with alcohol."),
    ],
)
def test_only_the_page_number_is_taken_out_of_such_a_text(
    above: str, row: str, below: str
):
    sheet = on_one_page(f"{above}\nPage 1 of 2\n{row}\n{below}")
    assert sheet == (f"{above}\n{row}\n{below}", ("Page 1 of 2",))


def test_numbers_that_do_not_count_up_are_no_page_numbers():
    assert on_one_page("Pain score\n7\nSwelling score\n3").page_furniture == ()
