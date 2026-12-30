"""Whole sheets like the ones clinics hand out, sorted with good, lazy and wrong answers."""

from __future__ import annotations

import random
import re
from collections import Counter
from functools import lru_cache

import pytest

from core.sheets.assembly import SortedSheet, assemble
from core.sheets.pieces import split_into_pieces
from core.sheets.reply import SortedLine, SortReply
from db.models import ActionLevel, Topic
from tests.sheets import SHEETS, SampleSheet, careful_reply

EMPTY = SortReply(lines=[], left_out=[])
WRONG_ANSWERS_PER_SHEET = 100

# Words that need what introduces them, by sheet. Without it each says the opposite, or nothing.
INTRODUCED = {
    "carpal_tunnel_by_day": {
        "AVOID": [
            "gripping hard",
            "lifting more than 1 pound",
            "using vibrating tools",
        ],
        "DAYS 2 TO 10": ["lifting more than 1 pound", "Keep the bandage clean and dry"],
        "AFTER 2 WEEKS": ["Then you can wash your hand"],
        "WHEN TO CALL": ["Fingers that are blue", "Fever or chills"],
    },
    "gallbladder_dos_and_donts": {
        "DON'TS": ["Drive for 1 week", "Lift over 10 lbs", "Soak in a tub"],
        "Things to watch for": ["If you have any of these"],
    },
    "hernia_bullets_lost": {
        "Do not": ["Drive for 24 hours", "Drink alcohol", "Take a bath"],
        "Call your surgeon": ["Fever over 101", "No bowel movement"],
        "Call 911": ["You have chest pain", "You cannot breathe"],
    },
    "knee_replacement_bullets": {
        "Do not": ["lift more than 10 lb", "kneel", "drive until", "drive while"],
        "CALL THE OFFICE": [
            "a fever over 101",
            "redness that spreads",
            "pain in your calf",
        ],
        "CALL 911": ["you have chest pain", "you have trouble breathing"],
    },
    "knee_replacement_table": {
        "NOT OK": ["Drive until", "Take a tub bath", "Put a pillow", "Kneel"],
        "Call 911": ["chest pain", "trouble breathing"],
    },
    "shoulder_blanks": {
        "NOTIFY US": ["Fever greater", "Numbness", "Drainage"],
        "EMERGENCY ROOM": ["Chest pain", "Shortness of breath"],
    },
}


def lazy_reply(sheet: SampleSheet) -> SortReply:
    """It leaves everything out."""
    return SortReply(
        lines=[], left_out=[p.number for p in split_into_pieces(sheet.text)]
    )


def wrong_reply(sheet: SampleSheet, seed: int) -> SortReply:
    """Pieces in any order, twice, not at all, or that don't exist."""
    chance = random.Random(seed)
    numbers = range(0, len(split_into_pieces(sheet.text)) + 3)
    return SortReply(
        lines=[
            SortedLine(
                pieces=chance.choices(numbers, k=chance.randint(0, 5)),
                topic=chance.choice(list(Topic)),
                action_level=chance.choice(list(ActionLevel)),
            )
            for _ in range(chance.randint(0, len(numbers)))
        ],
        left_out=chance.choices(numbers, k=chance.randint(0, len(numbers))),
    )


@lru_cache
def sorted_with_every_answer(sheet: SampleSheet) -> list[SortedSheet]:
    wrong = (wrong_reply(sheet, seed) for seed in range(WRONG_ANSWERS_PER_SHEET))
    pieces = split_into_pieces(sheet.text)
    return [
        assemble(pieces, reply)
        for reply in [careful_reply(sheet), EMPTY, lazy_reply(sheet), *wrong]
    ]


def words_of(text: str) -> list[str]:
    """The words and blanks, without bullets such as "o" and "1."."""
    without_marks = re.sub(r"^\s*(?:o|\d{1,2}\.)\s", "", text, flags=re.MULTILINE)
    return re.findall(r"[^\W_]+|_+", without_marks)


def is_in_order(words: list[str], sheet_words: list[str]) -> bool:
    rest = iter(sheet_words)
    return all(word in rest for word in words)


@pytest.mark.parametrize("sheet", SHEETS, ids=str)
def test_sheet_is_sorted_as_a_careful_reader_would(sheet: SampleSheet):
    result = assemble(split_into_pieces(sheet.text), careful_reply(sheet))
    assert result.lines == sheet.lines
    assert result.left_out == sheet.left_out


@pytest.mark.parametrize("sheet", SHEETS, ids=str)
def test_every_word_is_in_a_line_or_was_left_out(sheet: SampleSheet):
    for result in sorted_with_every_answer(sheet):
        shown = " ".join([*(line.text for line in result.lines), *result.left_out])
        assert not Counter(words_of(sheet.text)) - Counter(words_of(shown))


@pytest.mark.parametrize("sheet", SHEETS, ids=str)
def test_words_of_a_line_are_in_the_order_of_the_sheet(sheet: SampleSheet):
    for result in sorted_with_every_answer(sheet):
        for line in result.lines:
            assert is_in_order(words_of(line.text), words_of(sheet.text)), line.text


@pytest.mark.parametrize("sheet", [s for s in SHEETS if s.name in INTRODUCED], ids=str)
def test_no_answer_can_take_an_introduction_away(sheet: SampleSheet):
    for result in sorted_with_every_answer(sheet):
        lines = [line.text for line in result.lines]
        for introduction, items in INTRODUCED[sheet.name].items():
            for item in items:
                [text] = [text for text in lines if item in text]
                assert introduction in text[: text.index(item)], text


@pytest.mark.parametrize("sheet", SHEETS, ids=str)
def test_only_the_words_send_the_patient_to_emergency_care(sheet: SampleSheet):
    for result in sorted_with_every_answer(sheet):
        for line in result.lines:
            says_so = (
                re.search(r"911|emergency room", line.text, re.IGNORECASE) is not None
            )
            assert (line.action_level is ActionLevel.call_911) == says_so, line.text


def test_forgotten_piece_becomes_a_line_of_its_own():
    pieces = split_into_pieces("Rest at home. Walk every hour.")
    [first, forgotten] = pieces
    reply = SortReply(
        lines=[
            SortedLine(pieces=[1], topic=Topic.activity, action_level=ActionLevel.none)
        ],
        left_out=[],
    )
    assert [(line.text, line.topic) for line in assemble(pieces, reply).lines] == [
        (first.text, Topic.activity),
        (forgotten.text, Topic.other),
    ]


@pytest.mark.parametrize(
    "advice",
    [
        "Do not smoke.",
        "No driving",
        "Clear liquids only",
        "You may shower.",
        "Call us with questions.",
        "Fever over 101",
        "Bleeding that does not stop",
        "Page ____",
    ],
)
def test_left_out_piece_that_reads_like_advice_becomes_a_line(advice: str):
    result = assemble(split_into_pieces(advice), SortReply(lines=[], left_out=[1]))
    assert [(line.text, line.topic) for line in result.lines] == [(advice, Topic.other)]


@pytest.mark.parametrize(
    "heading",
    [
        "Driving.",
        "Wound care.",
        "What is normal.",
        "Bleeding",
        "EMERGENCIES",
        "A SAMPLE DAY IN YOUR SECOND WEEK",
        "HELP WITH COSTS AND EQUIPMENT",
    ],
)
def test_heading_that_the_model_leaves_out_stays_out(heading: str):
    pieces = split_into_pieces(f"{heading}\nDo not drive for 6 weeks.")
    result = assemble(pieces, SortReply(lines=[], left_out=[1]))
    assert result.left_out == (heading,)


@pytest.mark.parametrize("title", ["Lakeshore Orthopedics", "Page 1 of 2", "Form 118"])
def test_title_or_page_number_can_stay_out(title: str):
    result = assemble(split_into_pieces(title), SortReply(lines=[], left_out=[1]))
    assert (result.lines, result.left_out) == ((), (title,))
