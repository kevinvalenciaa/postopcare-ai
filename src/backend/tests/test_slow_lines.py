"""No line that somebody types may keep the server busy. The limits are those of a pasted sheet."""

from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter
from typing import Any, Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from api.typed_text import MAX_TEXT_LENGTH
from core.sheets.limits import (
    MAX_ROWS,
    MAX_WORDS_AND_SIGNS_WITHOUT_A_BREAK,
    why_it_is_not_read,
)
from core.sheets.pieces import split_into_pieces
from tests.test_reviews_api import ReviewScreen, sample  # noqa: F401  fixture
from tests.test_slow_sheets import SHEETS, SLOW_ROWS, sheet_of

BACKEND = Path(__file__).parent.parent
GUIDES = sorted(
    path
    for folder in ("demo", "ingestion/source_packets", "tests/evals/sets", "tests/fixtures")
    for path in (BACKEND / folder).rglob("*.json")
)
# A CI machine takes about three times as long as a laptop, which needs up to 3, 1 and 0.1.
MAX_SECONDS = 12
MAX_SECONDS_FOR_BLANKS = 4
MAX_SECONDS_FOR_A_NAME = 2

TOO_LONG = f"for do{' \t' * 4_000}x"
TOO_MANY_ROWS = "\n".join(["Rest."] * (MAX_ROWS + 1))
WALK = "Walk a little every day."
NO_LIFTING = "No heavy lifting."

TYPED_IN: dict[str, Callable[[ReviewScreen, str], Response]] = {
    "a new line": lambda screen, text: screen.write(text),
    "a changed line": lambda screen, text: screen.reword(NO_LIFTING, text),
    "a line written out as several": lambda screen, text: screen.write_out(NO_LIFTING, text),
    "a line that is being typed": lambda screen, text: group_of(screen, text, before=WALK),
    "the line before the change": lambda screen, text: group_of(screen, WALK, before=text),
}
in_every_place = pytest.mark.parametrize("type_in", TYPED_IN.values(), ids=TYPED_IN)

LONG_BLANKS = {
    "spaces and tabs": ("for do", " \t"),
    "spaces": ("encouraged for these", " "),
    "empty rows": ("Call us if", "\n"),
}
SLOW_UNITS = ["week 1 ", "after 2 ", "1/2/"]


def group_of(screen: ReviewScreen, text: str, before: str) -> Response:
    line_before = {"text": before, "actionLevel": "none"}
    typed = {"text": text, "before": line_before}
    return screen.client.post("/api/guides/line-group", json=typed)


def longest_line(unit: str, opening: str = "") -> str:
    """Many stretches, each just short enough to be read."""
    stretch = f"{opening}{unit * MAX_WORDS_AND_SIGNS_WITHOUT_A_BREAK}"
    while why_it_is_not_read(f"{stretch}x. "):
        stretch = stretch[: -len(unit)]
    return (f"{stretch}x. " * MAX_TEXT_LENGTH)[:MAX_TEXT_LENGTH]


def texts_in(content: Any) -> Iterator[str]:
    """What each line, passage and answer of a stored guide says."""
    if isinstance(content, dict):
        yield from (each for each in [content.get("text")] if isinstance(each, str))
        yield from texts_in(list(content.values()))
    elif isinstance(content, list):
        for each in content:
            yield from texts_in(each)


@in_every_place
def test_a_text_without_a_break_is_refused(sample: ReviewScreen, type_in: Callable):  # noqa: F811
    answer = type_in(sample, TOO_LONG)

    assert answer.status_code == 422
    assert answer.json()["detail"] == (
        "This text goes on too long without a period or a new row. "
        "Start each instruction on a new row."
    )


@in_every_place
def test_the_page_learns_that_the_text_was_refused(
    sample: ReviewScreen, type_in: Callable  # noqa: F811
):
    assert type_in(sample, TOO_LONG).json()["isTextNotRead"]


@in_every_place
def test_a_text_with_too_many_rows_is_refused(
    sample: ReviewScreen, type_in: Callable  # noqa: F811
):
    answer = type_in(sample, TOO_MANY_ROWS)

    assert answer.status_code == 422
    assert answer.json()["detail"] == "This text has 801 rows, and a sheet can have up to 800."


@in_every_place
def test_a_refused_text_changes_nothing(sample: ReviewScreen, type_in: Callable):  # noqa: F811
    before = sample.shown
    type_in(sample, TOO_LONG)
    sample.reload()

    assert sample.shown == before


def test_blanks_around_a_line_do_not_count(sample: ReviewScreen):  # noqa: F811
    blank = " " * (MAX_WORDS_AND_SIGNS_WITHOUT_A_BREAK + 1)
    assert sample.write(f"{blank}{WALK}{blank}").status_code == 200


@pytest.mark.parametrize("opening, unit", LONG_BLANKS.values(), ids=LONG_BLANKS)
def test_lines_with_the_longest_blanks_are_saved_in_seconds(
    sample: ReviewScreen, opening: str, unit: str  # noqa: F811
):
    assert seconds_to_save(sample, longest_line(unit, opening)) < MAX_SECONDS_FOR_BLANKS


@pytest.mark.parametrize("unit", SLOW_UNITS)
def test_the_longest_lines_are_saved_in_seconds(sample: ReviewScreen, unit: str):  # noqa: F811
    assert seconds_to_save(sample, longest_line(unit)) < MAX_SECONDS


@pytest.mark.parametrize("rows", SLOW_ROWS.values(), ids=SLOW_ROWS)
def test_lines_with_the_most_rows_are_saved_in_seconds(
    sample: ReviewScreen, rows: list[str]  # noqa: F811
):
    assert seconds_to_save(sample, sheet_of(rows)) < MAX_SECONDS


def seconds_to_save(screen: ReviewScreen, text: str) -> float:
    start = perf_counter()
    assert screen.write(text).status_code == 200
    return perf_counter() - start


@pytest.mark.parametrize("unit", [" ", "week 2 - ", "knee ", "'", "(", "left/"])
def test_the_longest_names_are_looked_up_at_once(client: TestClient, unit: str):
    """A name has up to 200 characters and a phone number up to 40, so neither needs the limits."""
    name = f"a{unit * 200}"[:199] + "x"
    start = perf_counter()

    assert client.post("/api/surgeries/search", json={"name": name}).status_code == 200
    assert perf_counter() - start < MAX_SECONDS_FOR_A_NAME


@pytest.mark.parametrize("guide", GUIDES, ids=lambda path: path.stem)
def test_every_line_of_a_good_guide_is_read(guide: Path):
    content = json.loads(guide.read_text(encoding="utf-8"))
    assert [text for text in texts_in(content) if why_it_is_not_read(text)] == []


@pytest.mark.parametrize("sheet", SHEETS, ids=lambda sheet: sheet.stem)
def test_every_line_of_a_good_sheet_can_be_changed(sheet: Path):
    pieces = split_into_pieces(sheet.read_text(encoding="utf-8"))
    assert [piece.text for piece in pieces if why_it_is_not_read(piece.text)] == []
