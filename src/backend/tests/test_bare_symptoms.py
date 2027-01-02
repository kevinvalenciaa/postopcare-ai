"""A symptom that stands among the things to do, or that was taken for a heading, is asked about."""

from __future__ import annotations

import pytest

from core.checks import Kind, Need, Problem
from core.sheets.assembly import assemble
from core.sheets.pieces import split_into_pieces
from core.sheets.reply import SortReply
from core.symptoms import only_names_a_symptom
from db.models import ActionLevel
from tests.pasted_sheets import pasted, problems_in, sorted_guides

ABOVE = "Take a short walk every day."
BELOW = "Keep the bandage dry."


def questions_about(sheet: str, words: str) -> list[list[Problem]]:
    """The questions that show or quote the words, for each answer of the model."""
    return [
        [problem for problem in problems_in(guide) if words.lower() in _shown_with(problem)]
        for guide in sorted_guides(sheet)
    ]


def _shown_with(problem: Problem) -> str:
    return " ".join([problem.message, *(line.text for line in problem.lines)]).lower()


def is_always_asked(sheet: str, words: str) -> bool:
    return all(questions_about(sheet, words))


def is_never_asked(sheet: str, words: str) -> bool:
    return not any(questions_about(sheet, words))


def questions_about_a_line(text: str, level: ActionLevel = ActionLevel.none) -> list[Problem]:
    line = {"topic": "other", "text": text, "action_level": level.value}
    return [each for each in problems_in(pasted(text, [line])) if "names a symptom" in each.message]


# Below a heading that doesn't sound urgent


@pytest.mark.parametrize(
    "opening",
    [
        "Side effects",
        "Report",
        "Keep an eye out for",
        "Let us know about",
        "Bring up at your visit",
    ],
)
@pytest.mark.parametrize("sign", ["Black stools", "Fainting", "Thoughts of suicide"])
def test_a_sign_below_an_opening_that_is_not_urgent_is_asked_about(opening: str, sign: str):
    sheet = f"{ABOVE}\n\n{opening}\n• {sign}\n• Vomiting\n\n{BELOW}"
    assert is_always_asked(sheet, sign)


def test_signs_in_one_row_with_their_opening_are_asked_about():
    sheet = f"{ABOVE}\n\nPossible problems: Black stools, Vomiting\n\n{BELOW}"
    assert is_always_asked(sheet, "Black stools")


# One line


def test_the_question_asks_what_the_patient_should_do():
    [question] = questions_about_a_line("Black stools")
    assert (question.kind, question.needs) == (Kind.warning_level, (Need.action,))


def test_a_symptom_that_says_to_call_is_no_question():
    assert not questions_about_a_line("Black stools", ActionLevel.call_clinic)


@pytest.mark.parametrize(
    "text",
    [
        "Drainage bag",
        "Pain control",
        "Bleeding precautions",
        "Put ice on the swelling.",
        "Mild swelling is normal.",
        "What to expect: Swelling",
        "Stop and rest if you: Feel dizzy",
    ],
)
def test_care_and_what_is_normal_are_no_question(text: str):
    assert not questions_about_a_line(text)


# Taken for a heading


@pytest.mark.parametrize("sign", ["Blurry Vision", "BLURRY VISION", "Racing Heart"])
@pytest.mark.parametrize("clinic", ["", "Rivertown Ortho\n"])
def test_a_repeated_sign_that_is_set_like_a_name_is_asked_about(sign: str, clinic: str):
    top = f"{clinic}{sign}"
    sheet = f"{top}\nCall us right away.\n\f\n{top}\nGo to the emergency room."
    assert is_always_asked(sheet, sign)


def test_a_sign_above_a_call_for_help_is_asked_about():
    sheet = f"{ABOVE}\n\nBlurry Vision\nCall us right away.\n\n{BELOW}"
    assert is_always_asked(sheet, "Blurry Vision")


def test_a_symptom_above_what_helps_is_a_heading():
    assert is_never_asked(f"{ABOVE}\n\nSwelling\nRaise your leg.\n\nDRIVING\n{BELOW}", "Swelling")


@pytest.mark.parametrize("sign", ["Swelling", "Constipation", "FAINTING"])
def test_a_sign_at_the_end_of_a_list_is_no_heading(sign: str):
    sheet = f"{ABOVE}\n\nCall 911 if you have:\nHives\n{sign}\n\n{BELOW}"
    assert is_always_asked(sheet, f"“{sign}” is in no line")


def test_a_sign_is_asked_about_beside_a_line_that_calls_it_normal():
    sheet = f"{ABOVE}\n\nCall us if:\nPus\nSwelling\n\nSome swelling is normal."
    assert is_always_asked(sheet, "“Swelling” is in no line")


@pytest.mark.parametrize("sign", ["Vomiting", "Swelling", "PUS"])
def test_a_sign_in_a_list_stays_if_the_model_leaves_it_out(sign: str):
    pieces = split_into_pieces(f"Side effects\n• {sign}\n• Black stools")
    everything = SortReply(lines=[], left_out=[piece.number for piece in pieces])
    assert sign in [line.text for line in assemble(pieces, everything).lines]


# The words


@pytest.mark.parametrize(
    "text",
    [
        "Black stools",
        "Slurred speech",
        "A stiff neck",
        "Yellow skin",
        "Thoughts of suicide",
        "Seeing double",
        "Hearing loss",
        "Loss of taste",
        "Foot drop",
        "Shaking",
        "Dry mouth",
        "Crackling under the skin",
        "No urine for 8 hours",
        "Monitor for dizziness",
        "Pain after surgery",
        "Pain following surgery",
        "Pain due to hernia repair",
        "Redness around the repair",
    ],
)
def test_words_that_only_name_a_symptom(text: str):
    assert only_names_a_symptom(text)


@pytest.mark.parametrize(
    "text",
    [
        "Side effects",
        "Blood thinner",
        "When you cough",
        "Tylenol for pain",
        "Cold packs for swelling",
        "Breast Lump Removal",
        "You may have black stools from the iron pills.",
    ],
)
def test_words_that_say_something_else(text: str):
    assert not only_names_a_symptom(text)
