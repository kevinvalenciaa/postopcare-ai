"""No text may keep the server busy, since everyone else waits meanwhile."""

from __future__ import annotations

from itertools import count, cycle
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
from tests.fake_openai import FakeModel

MAX_SHEET_LENGTH = 12_000
LONG_SHEET = Path(__file__).parent / "evals/sheets/texts/long.txt"

# The slowest ones found by trying thousands. "#" stands for a word that no other row has.
SLOW_ROWS = {
    "short rows": ["drive"],
    "different short rows": ["drive #"],
    "the same heading": ["Goals:"],
    "different headings": ["Mistakes #:"],
    "alternating headings": ["Do:", "Do not:"],
    "headings of two kinds": ["swim #:", "Wound care #:", "Wound care #:"],
    "questions": ["  Try #?"],
    "one long paragraph": ["drive and do not #,"],
    "one long heading": ["  For your family #,"],
    "lists in lists": ["1. drive # ✗", "• drink or.", "\tdrive and Diet #.", "Ø Wound care:"],
    "ticks below bans": ["✓ OK to!", "Do not take Tylenol with #,", "✓ Never #,"],
}
SLOW_WITHOUT_A_BREAK = {"dates": "1/2/", "spaces": " ", "empty rows": "\n", "words": "call "}


def sheet_of(rows: list[str], row_count: int = MAX_ROWS) -> str:
    numbered = (row.replace("#", _word(number)) for row, number in zip(cycle(rows), count()))
    text = "\n".join(next(numbered) for _ in range(row_count))
    return text[:MAX_SHEET_LENGTH]


def _word(number: int) -> str:
    return "".join(chr(ord("a") + digit) for digit in divmod(number, 26))


@pytest.mark.parametrize("rows", SLOW_ROWS.values(), ids=SLOW_ROWS)
def test_slowest_sheets_are_cut_in_under_a_second(rows: list[str]):
    sheet = sheet_of(rows)
    assert why_it_is_not_read(sheet) is None

    start = perf_counter()
    split_into_pieces(sheet)

    assert perf_counter() - start < 1


@pytest.mark.parametrize("unit", SLOW_WITHOUT_A_BREAK.values(), ids=SLOW_WITHOUT_A_BREAK)
def test_long_rows_are_cut_in_under_a_second(unit: str):
    longest = MAX_WORDS_AND_SIGNS_WITHOUT_A_BREAK
    stretch = f"a{unit * longest}"[: longest - 3] + "a.\n"
    sheet = (stretch * MAX_SHEET_LENGTH)[:MAX_SHEET_LENGTH]
    assert why_it_is_not_read(sheet) is None

    start = perf_counter()
    split_into_pieces(sheet)

    assert perf_counter() - start < 1


def test_a_sheet_of_four_full_pages_is_read():
    assert why_it_is_not_read(LONG_SHEET.read_text(encoding="utf-8")) is None


def test_a_long_word_is_read():
    assert why_it_is_not_read("a" * MAX_SHEET_LENGTH) is None


def test_empty_rows_do_not_count():
    assert why_it_is_not_read(sheet_of(["Rest.", "", ""], 3 * MAX_ROWS)) is None


@pytest.mark.parametrize("unit", SLOW_WITHOUT_A_BREAK.values(), ids=SLOW_WITHOUT_A_BREAK)
def test_a_text_without_any_break_is_refused(unit: str):
    text = f"a{unit * MAX_SHEET_LENGTH}"[: MAX_SHEET_LENGTH - 1] + "a"
    assert "goes on too long without a full stop" in why_it_is_not_read(text)


def test_a_sheet_with_too_many_rows_never_reaches_the_model(
    client: TestClient, fake_model: FakeModel
):
    pasted = {"surgery": "Knee replacement", "sheet": sheet_of(["drive"], MAX_ROWS + 1)}
    answer = client.post("/api/guides", json=pasted)

    assert answer.status_code == 422
    assert answer.json()["detail"] == "This text has 401 rows, and a sheet can have up to 400."
    assert fake_model.requests == []
