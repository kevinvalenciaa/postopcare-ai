"""No text may keep the server busy, neither when it is cut nor when its guide is checked.

Everyone else waits meanwhile.
"""

from __future__ import annotations

from itertools import count, cycle, islice
from pathlib import Path
from time import perf_counter

import pytest
from fastapi.testclient import TestClient

from core.sheets.limits import (
    MAX_ROWS,
    MAX_WORDS_AND_SIGNS_WITHOUT_A_BREAK,
    why_it_is_not_read,
)
from core.sheets.pieces import split_into_pieces
from db.models import GuideVersion
from tests.fake_openai import FakeModel
from tests.pasted_sheets import problems_in, sorted_guides

MAX_SHEET_LENGTH = 12_000
# A CI machine takes up to three times as long as a laptop, which needs less than 2 to cut each of
# these, and less than 3 to check a guide.
MAX_SECONDS = 6
MAX_SECONDS_TO_CHECK = 12
MAX_SECONDS_FOR_AN_ORDINARY_SHEET = 2
ROW_ENDS = ["\n", "\r\n", "\r", "\v", "\f", "\u2028", "\u2029"]
SHEETS = sorted((Path(__file__).parent / "evals/sheets/texts").glob("*.txt"))

# The slowest ones found by trying thousands. "#" stands for a word that no other row has, and
# "@" for the number of the row.
SLOW_ROWS = {
    "short rows": ["drive"],
    "different short rows": ["drive #"],
    "the same heading": ["Goals:"],
    "different headings": ["Mistakes #:"],
    "alternating headings": ["Do:", "Do not:"],
    "headings of two kinds": ["swim #:", "Wound care #:", "Wound care #:"],
    "questions": ["  Try #?"],
    "the same question": ["Rest?"],
    "numbered questions": ["Fever pain @?"],
    "numbered headings": ["Pain @:"],
    "the same first word": ["Driving #"],
    "the same last word": ["# lifting"],
    "crosses": ["and # ✗"],
    "rows that allow something": ["Work #: OK after 1 week", "Lifting #"],
    "reasons to get help below a time": ["Week 1 #:", "• Call us if you have a fever #."],
    "one long paragraph": ["drive and do not #,"],
    "one long heading": ["  For your family #,"],
    "lists in lists": ["1. drive # ✗", "• drink or.", "\tdrive and Diet #.", "Ø Wound care:"],
    "the same case": ["if pain:"],
    "ticks below bans": ["✓ OK to!", "Do not take Tylenol with #,", "✓ Never #,"],
}
# Each rule for these is compared with every other one.
SLOW_RULES = {
    "numbered weeks": ["Week @: Do not drive."],
    "numbered weeks with an amount": ["Week @: Do not lift more than 10 pounds."],
    "crosses behind amounts": ["1. 10 lb @ ✗"],
    "fevers without a temperature": ["Ø Fever # or"],
}
# Words that could open a don't, each time anew, in a sentence that goes on below this row.
LONG_ROW = "Before you take the medicine that your doctor has given you for the pain and the\n"
SLOW_BELOW_A_LONG_ROW = [
    "wait stop # or",
    "before surgery until the",
    "for and",
    "if before the or",
    "after",
]
SLOW_WITHOUT_A_BREAK = {
    "dates": "1/2/",
    "spaces": " ",
    "empty rows": "\n",
    "words": "call ",
    "times": "after 2 ",
}
SLOW_SENTENCES = {
    "times under a ban": f"Do not: {'after 2 ' * 200}.\n",
    "headings with dashes": f"For 2 weeks: {'- days ' * 22}.\n",
    "amounts": f"✗ {'if you for week 1 ' * 95}. ",
}


def sheet_of(rows: list[str], row_count: int = MAX_ROWS) -> str:
    told_apart = (_told_apart(row, number) for row, number in zip(cycle(rows), count()))
    return "\n".join(islice(told_apart, row_count))[:MAX_SHEET_LENGTH]


def _told_apart(row: str, number: int) -> str:
    return row.replace("#", _word(number)).replace("@", str(number + 1))


def _word(number: int) -> str:
    return "".join(chr(ord("a") + digit) for digit in divmod(number, 26))


def ordinary_sheet(row_count: int) -> str:
    """Rows of real sheets, each cut short so that this many fit."""
    longest_row = MAX_SHEET_LENGTH // row_count - 1
    rows = [row.strip()[:longest_row].strip() for sheet in SHEETS for row in _rows_of(sheet)]
    return "\n".join(islice(cycle(rows), row_count))


def _rows_of(sheet: Path) -> list[str]:
    return [row.strip() for row in sheet.read_text(encoding="utf-8").splitlines() if row.strip()]


def seconds_to_cut(sheet: str) -> float:
    start = perf_counter()
    split_into_pieces(sheet)
    return perf_counter() - start


def seconds_to_check(guide: GuideVersion) -> float:
    start = perf_counter()
    problems_in(guide)
    return perf_counter() - start


@pytest.mark.parametrize("rows", SLOW_ROWS.values(), ids=SLOW_ROWS)
def test_slowest_sheets_are_cut_in_seconds(rows: list[str]):
    sheet = sheet_of(rows)

    assert why_it_is_not_read(sheet) is None
    assert seconds_to_cut(sheet) < MAX_SECONDS


@pytest.mark.parametrize("rows", SLOW_RULES.values(), ids=SLOW_RULES)
def test_guides_of_many_rules_are_checked_in_seconds(rows: list[str]):
    guide = next(sorted_guides(sheet_of(rows)))

    assert seconds_to_check(guide) < MAX_SECONDS_TO_CHECK


@pytest.mark.parametrize("row", SLOW_BELOW_A_LONG_ROW)
def test_long_sentences_are_cut_in_seconds(row: str):
    sheet = (LONG_ROW + sheet_of([row], MAX_ROWS - 1))[:MAX_SHEET_LENGTH]

    assert why_it_is_not_read(sheet) is None
    assert seconds_to_cut(sheet) < MAX_SECONDS


@pytest.mark.parametrize("unit", SLOW_WITHOUT_A_BREAK.values(), ids=SLOW_WITHOUT_A_BREAK)
def test_long_rows_are_cut_in_seconds(unit: str):
    longest = MAX_WORDS_AND_SIGNS_WITHOUT_A_BREAK
    stretch = f"a{unit * longest}"[: longest - 3] + "a.\n"
    sheet = (stretch * MAX_SHEET_LENGTH)[:MAX_SHEET_LENGTH]

    assert why_it_is_not_read(sheet) is None
    assert seconds_to_cut(sheet) < MAX_SECONDS


@pytest.mark.parametrize("sentence", SLOW_SENTENCES.values(), ids=SLOW_SENTENCES)
def test_slowest_sentences_are_cut_in_seconds(sentence: str):
    sheet = (sentence * MAX_SHEET_LENGTH)[:MAX_SHEET_LENGTH]

    assert why_it_is_not_read(sheet) is None
    assert seconds_to_cut(sheet) < MAX_SECONDS


@pytest.mark.parametrize("row_count", [300, 400, 500, 600])
def test_an_ordinary_sheet_of_short_rows_is_read(row_count: int):
    sheet = ordinary_sheet(row_count)

    assert why_it_is_not_read(sheet) is None
    assert seconds_to_cut(sheet) < MAX_SECONDS_FOR_AN_ORDINARY_SHEET


def test_real_sheets_up_to_the_longest_length_are_cut_and_checked_in_seconds():
    sheet = "\n".join(text.read_text(encoding="utf-8") for text in SHEETS)[:MAX_SHEET_LENGTH]

    assert why_it_is_not_read(sheet) is None
    assert seconds_to_cut(sheet) < MAX_SECONDS_FOR_AN_ORDINARY_SHEET
    assert seconds_to_check(next(sorted_guides(sheet))) < MAX_SECONDS_FOR_AN_ORDINARY_SHEET


@pytest.mark.parametrize("between_rows", [". ", "."], ids=["with spaces", "without spaces"])
@pytest.mark.parametrize("sheet", SHEETS, ids=lambda sheet: sheet.stem)
def test_a_sheet_that_lost_its_line_breaks_is_read(sheet: Path, between_rows: str):
    text = between_rows.join(row.rstrip(".") for row in _rows_of(sheet))

    assert why_it_is_not_read(text) is None


@pytest.mark.parametrize("sheet", SHEETS, ids=lambda sheet: sheet.stem)
def test_a_real_sheet_is_read(sheet: Path):
    assert why_it_is_not_read(sheet.read_text(encoding="utf-8")) is None


@pytest.mark.parametrize("row_end", ROW_ENDS)
def test_every_kind_of_row_end_starts_a_new_row(row_end: str):
    bullets = sheet_of(["- walk a little every day"], row_count=400)
    assert why_it_is_not_read(bullets.replace("\n", row_end)) is None


@pytest.mark.parametrize("row_end", ROW_ENDS)
def test_empty_rows_of_any_kind_are_no_break(row_end: str):
    empty_rows = row_end * (MAX_WORDS_AND_SIGNS_WITHOUT_A_BREAK + 1)
    assert "goes on too long" in why_it_is_not_read(f"a{empty_rows}a")


def test_a_long_word_is_read():
    assert why_it_is_not_read("a" * MAX_SHEET_LENGTH) is None


def test_empty_rows_do_not_count():
    assert why_it_is_not_read(sheet_of(["Rest.", "", ""], 3 * MAX_ROWS)) is None


@pytest.mark.parametrize("unit", SLOW_WITHOUT_A_BREAK.values(), ids=SLOW_WITHOUT_A_BREAK)
def test_a_text_without_any_break_is_refused(unit: str):
    text = f"a{unit * MAX_SHEET_LENGTH}"[: MAX_SHEET_LENGTH - 1] + "a"
    assert "goes on too long without a period" in why_it_is_not_read(text)


def test_a_sheet_with_too_many_rows_never_reaches_the_model(
    client: TestClient, fake_model: FakeModel
):
    pasted = {"surgery": "Knee replacement", "sheet": sheet_of(["drive"], MAX_ROWS + 1)}
    answer = client.post("/api/guides", json=pasted)

    assert answer.status_code == 422
    assert answer.json()["detail"] == "This text has 801 rows, and a sheet can have up to 800."
    assert fake_model.requests == []
