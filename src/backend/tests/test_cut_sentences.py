"""A time, a condition or a "with …" that a page break cut off from what it limits.

"You may drive" reads like a whole sentence, so nothing but the second half can give the cut away.
"""

from __future__ import annotations

import pytest

from core.checks import Kind, Problem
from tests.pasted_sheets import guides_of_many_answers, pasted, problems_in, sorted_guides

HALVES = [
    ("You may drive", "after 6 weeks if you are off pain medicine."),
    ("You may shower", "after 2 days."),
    ("Take the blood thinner", "for 30 days."),
    ("Use stairs", "with someone beside you."),
    ("Take off the sling", "when you are in bed."),
    ("Go back to work", "if your surgeon agrees."),
    ("Walk", "using your crutches."),
    ("Wear the boot", "during the day."),
    ("Change the bandage", "every other day."),
    ("You may lift your baby", "provided someone hands him to you."),
    ("You may have sex", "2 weeks after surgery."),
    ("Take the pills", "With food."),
    ("YOU MAY DRIVE", "AFTER 6 WEEKS IF YOUR SURGEON AGREES."),
    ("You may drive", "not before 6 weeks."),
    ("You may shower", "not sooner than 2 days after surgery."),
    ("Take ibuprofen", "not more than 3 times a day."),
    ("Take Tylenol", "not to exceed 4 pills a day."),
    ("You may eat", "not until the numbness is gone."),
    ("Ice your knee", "not directly on the skin."),
    ("Take Advil", "Not more than 4 a day."),
    ("Take Advil", "Max 4 a day"),
    ("You may drive", "NOT before 6 weeks"),
    ("You may drive", "Not until your surgeon says so and you no longer take opioids."),
    ("You may shower", "Only after 2 days"),
]


def questions(sheet: str, *lines: str) -> list[str]:
    guide = pasted(sheet, [{"topic": "other", "text": line} for line in lines])
    return [each.message for each in problems_in(guide) if each.kind is Kind.lost_words]


def is_always_asked_about(first: str, second: str, sheet: str) -> bool:
    asked = f"“{first}” may go on with “{second}” in your sheet, but no line has both."
    return all(
        any(asked == problem.message for problem in problems_in(guide))
        for guide in sorted_guides(sheet)
    )


@pytest.mark.parametrize(("first", "second"), HALVES)
@pytest.mark.parametrize(
    "between", ["Rivertown Ortho", "Get well soon!", "Your partner in healing", "Page 1 of 2"]
)
def test_halves_in_two_lines_are_a_problem(first: str, second: str, between: str):
    asked = questions(f"{first}\n{between}\n{second}", first, f"{between}: {second}")
    assert asked == [f"“{first}” may go on with “{second}” in your sheet, but no line has both."]


@pytest.mark.parametrize("between", ["Rivertown Ortho\n", "\n"])
@pytest.mark.parametrize("second", ["after 6 weeks.", "not before 6 weeks."])
def test_time_limit_below_a_page_break_is_never_lost_in_silence(between: str, second: str):
    first = "You may drive"
    assert is_always_asked_about(first, second, f"ACTIVITY\n{first}\n{between}{second}")


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("Take Tylenol for pain.", "(not more than 4 a day)."),
        ("You may shower.", "(after 2 days)"),
        ("You may drive.", "NOT before 6 weeks"),
        ("When can I drive?", "Not until your surgeon says so."),
    ],
)
def test_limit_can_take_back_a_whole_sentence_on_the_page_before(first: str, second: str):
    [asked] = questions(f"{first}\n\nPage 1 of 2\n\n{second}", first, second)
    assert f"“{first}” may go on with" in asked


@pytest.mark.parametrize(
    "page_end", ["\n\nRivertown Ortho\n\f\n", "\n\nPage 1 of 2\nRivertown Ortho\n\n"]
)
def test_clinic_name_at_the_end_of_a_page_is_not_what_a_limit_is_about(page_end: str):
    first, second = "You may shower.", "Only after 2 days"
    assert is_always_asked_about(first, second, f"{first}{page_end}{second}")


@pytest.mark.parametrize("above", ["Rest often. Use stairs", "• Use stairs", "2.\tUse stairs"])
def test_layout_around_the_first_half_does_not_matter(above: str):
    [asked] = questions(
        f"{above}\nwith someone beside you.", "Use stairs", "with someone beside you."
    )
    assert "“with someone beside you.”" in asked


def test_sentence_behind_the_second_half_does_not_matter():
    [asked] = questions(
        "Take Advil\nRivertown Ortho\nNot more than 4 a day. Rest often.",
        "Take Advil",
        "Not more than 4 a day.",
        "Rest often.",
    )
    assert "“Take Advil” may go on with" in asked


def test_half_that_waits_for_a_not_comes_before_other_advice():
    sheet = "Please do\nUse stairs\nnot remove the tape."
    [asked] = questions(sheet, "Please do", "Use stairs", "not remove the tape.")
    assert "“Please do” may go on with “not remove the tape.”" in asked


def test_second_half_that_is_in_no_line_is_lost():
    asked = questions("Take the pills\nRivertown Ortho\nwith food.", "Take the pills")
    assert asked == ["“with food” from your sheet is in no line."]


def test_time_limit_without_its_heading_is_a_problem():
    [asked] = questions("DRIVING\nafter 6 weeks.", "after 6 weeks.")
    assert "“DRIVING” may go on with" in asked


@pytest.mark.parametrize(("first", "second"), HALVES)
def test_halves_in_one_line_are_no_problem(first: str, second: str):
    assert questions(f"{first}\nRivertown Ortho\n{second}", f"{first} {second}") == []


@pytest.mark.parametrize(
    "sheet",
    [
        "Rest often.\nafter 2 days you may shower.",
        "Bathing\nafter 2 days you may shower.",
        "Use stairs\nAfter 2 days you may shower.",
        "Use stairs\nIf it hurts, stop.",
        "Use stairs\nNot sure how? Ask us.",
        "Use stairs\nNot all pain is bad.",
        "Call us if:\nyour cut opens\nafter 2 days it still hurts",
        "You can go home:\nafter you drink\nwhen you feel well\nwith a friend",
        "• Use stairs\n• with someone beside you",
        "Take 1 pill every 6 hours.\nMaximum 8 pills a day.",
        "Drink water.\nAt least 8 glasses a day.",
        "Use stairs.\n(See the picture.)",
    ],
)
def test_row_that_can_stand_alone_is_no_second_half(sheet: str):
    first, *others = sheet.split("\n")
    lines = [f"{first} {row}" for row in others] if first.endswith(":") else [first, *others]
    assert questions(sheet, *lines) == []


# A name that got into a sentence


def questions_about_a_name(sheet: str) -> list[list[Problem]]:
    """For several answers of the model."""
    return [
        [problem for problem in problems_in(guide) if "got into a sentence" in problem.message]
        for guide in guides_of_many_answers(sheet)
    ]


@pytest.mark.parametrize("name", ["Rivertown Ortho", "RIVERTOWN ORTHO"])
@pytest.mark.parametrize("page_end", ["", "\f\n", "Page 1 of 2\n"])
@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("Do not drive until", "you see us."),
        ("Do not lift more than", "10 pounds for 6 weeks."),
        ("Take the pills with", "food."),
    ],
)
def test_name_in_the_middle_of_a_sentence_is_a_problem(
    first: str, second: str, page_end: str, name: str
):
    for problems in questions_about_a_name(f"{first}\n{name}\n{page_end}{second}"):
        assert [problem.message for problem in problems] == [
            f"“{name}” got into a sentence: “{first}” may go on with “{second}” in your sheet."
        ]


def test_name_of_a_doctor_in_the_middle_of_a_sentence_is_a_problem():
    assert all(questions_about_a_name("Do not drive until\nDr. Ana Miller, MD\nyou see us."))


def test_question_about_a_name_shows_all_three_rows():
    sheet = "Do not drive until\nRivertown Ortho\nyou see us."
    for [problem] in questions_about_a_name(sheet):
        assert problem.sheet_rows == sheet


def test_line_without_the_name_settles_the_question():
    sheet = "Do not drive until\nRivertown Ortho\nyou see us."
    assert questions(sheet, "Do not drive until you see us.") == []


@pytest.mark.parametrize(
    "sheet",
    [
        "Call\nRivertown Ortho\nif you bleed.",
        "Follow up with\nDr. Ana Miller\nin 2 weeks.",
        "Wear your\nTED Stockings\nat night.",
        "Do not take\nExtra Strength Tylenol\nfor 2 days.",
        "Rest at home.\nRivertown Ortho\nwalk every day.",
        "Expect\nfor 30 days",
    ],
)
def test_name_that_belongs_to_the_sentence_is_no_problem(sheet: str):
    assert not any(questions_about_a_name(sheet))


@pytest.mark.parametrize(
    "nearest", ["Gabapentin 300 mg", "Xarelto 10 Mg", "Lisinopril 10 Mg", "Insulin"]
)
def test_limit_is_about_the_nearest_medicine(nearest: str):
    sheet = f"Take Tylenol for pain\n{nearest}\n\nPage 1 of 2\n\nNot more than 3 a day"
    [asked] = questions(sheet, "Take Tylenol for pain", nearest, "Not more than 3 a day")
    assert f"“{nearest}” may go on with" in asked
