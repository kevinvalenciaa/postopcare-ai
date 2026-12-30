"""What OpenAI's model answered about sheets in fixtures/model_answers, three times each."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pytest

from core.avoid_rule import is_avoid_line
from core.llm_client import ModelReply
from core.sheets import sorter
from core.sheets.assembly import SortedSheet

_FOLDER = Path(__file__).parent / "fixtures" / "model_answers"
CUT_BY_A_PAGE = [
    "page_number_in_a_sentence",
    "page_footer_in_a_sentence",
    "page_header_in_a_sentence",
]
SHEETS = [*CUT_BY_A_PAGE, "headings_without_advice"]
ANSWERS = range(3)


@dataclass(frozen=True)
class Request:
    """A request that is answered with what the model said once before."""

    sheet: str
    seen_by_the_model: str
    answer: str
    model: str

    def sort(self, monkeypatch: pytest.MonkeyPatch) -> tuple[SortedSheet, str]:
        """The sorted sheet, and what the model would be sent today."""
        prompts: list[str] = []

        def generate_json(prompt: str, **_: object) -> ModelReply:
            prompts.append(prompt)
            return ModelReply(text=self.answer, model=self.model)

        monkeypatch.setattr(sorter, "generate_json", generate_json)
        return sorter.sort_sheet(self.sheet).sheet, prompts[0]


def request_for(name: str, answer: int) -> Request:
    kept = json.loads((_FOLDER / f"{name}.json").read_text("utf-8"))
    return Request(
        sheet=(_FOLDER / f"{name}.txt").read_text("utf-8"),
        seen_by_the_model="\n".join(kept["sheet_as_the_model_saw_it"]),
        answer=json.dumps(kept["answers"][answer]),
        model=kept["model"],
    )


@pytest.mark.parametrize("name", SHEETS)
def test_the_answers_are_about_what_the_model_is_sent_today(
    name: str, monkeypatch: pytest.MonkeyPatch
):
    request = request_for(name, answer=0)
    _, prompt = request.sort(monkeypatch)
    assert prompt == request.seen_by_the_model


@pytest.mark.parametrize("answer", ANSWERS)
@pytest.mark.parametrize("name", CUT_BY_A_PAGE)
def test_the_dont_that_a_page_cuts_in_two_is_shown_under_avoid(
    name: str, answer: int, monkeypatch: pytest.MonkeyPatch
):
    sheet, _ = request_for(name, answer).sort(monkeypatch)
    [cream] = [line.text for line in sheet.lines if "cream" in line.text]
    assert cream.endswith("Do not put cream, oil or powder near the wound.")
    assert is_avoid_line(cream)


@pytest.mark.parametrize("answer", ANSWERS)
@pytest.mark.parametrize("name", CUT_BY_A_PAGE)
def test_page_numbers_and_headings_are_left_out(
    name: str, answer: int, monkeypatch: pytest.MonkeyPatch
):
    sheet, _ = request_for(name, answer).sort(monkeypatch)
    assert {"Driving.", "Medicines.", "Page 3 of 3"} <= set(sheet.left_out)


@pytest.mark.parametrize("answer", ANSWERS)
def test_no_line_is_only_a_heading(answer: int, monkeypatch: pytest.MonkeyPatch):
    sheet, _ = request_for("headings_without_advice", answer).sort(monkeypatch)
    headings = {"Eating and Drinking", "Pain", "Activity", "Bleeding"}
    assert not headings & {line.text for line in sheet.lines}
