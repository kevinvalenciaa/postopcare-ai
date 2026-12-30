"""From a clinic's own sheet to one patient's copy: which lines are only for some patients."""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.patient_copies import code_for, every_choice
from core.sheets.assembly import assemble
from core.sheets.pieces import split_into_pieces
from core.sheets.reply import SortedLine, SortReply
from db.guides import publish_demo
from db.models import ActionLevel, Guide, GuideVersion, Option, Topic, get_session
from tests.fake_openai import FakeModel

# e2e/lines-for-some-patients.spec.ts pastes it too.
SHEET = (Path(__file__).parent / "fixtures" / "sheet_for_some_patients.txt").read_text("utf-8")
MARKED = {
    "If you have a drain: Empty it twice a day": Option.drain,
    "If you have a drain: Write down how much comes out": Option.drain,
    "If you have a drain: Call us if the fluid smells bad": Option.drain,
    "If you take a blood thinner, ask us when to start it again.": Option.blood_thinner,
    "If you take opioids, do not drive.": Option.opioid,
    "If you take acetaminophen, do not take more than 3,000 mg in 24 hours.": Option.acetaminophen,
    "If you have stitches to take out, see us 10 days after surgery.": Option.stitches,
}
FOR_EVERYONE = [
    "Eat small meals.",
    "If you have a drain or a catheter, keep it dry.",
    "If your drain was removed, cover the spot for 2 days.",
    "You may shower 2 days after surgery.",
    "If you have stitches, keep them dry for 2 days.",
    "If you take a blood thinner or aspirin, call us before you take ibuprofen.",
]
WITHOUT_CONDITION = {"Eat small meals.", "You may shower 2 days after surgery."}


@pytest.fixture
def session(client: TestClient) -> Iterator[Session]:
    """The app's own database, which `client` has set up."""
    with get_session() as session:
        yield session


@pytest.fixture
def draft(client: TestClient, fake_model: FakeModel, session: Session) -> GuideVersion:
    phones = {"daytimePhone": "402-555-0136", "afterHoursPhone": "402-555-0137"}
    pasted = {"surgery": "Tonsil removal", "sheet": SHEET, **phones}
    id = client.post("/api/guides", json=pasted).json()["id"]
    return session.scalar(select(Guide).where(Guide.public_id == id)).versions[0]


def marks_in(sheet: str, *lines: list[int]) -> dict[str, Option | None]:
    """The marks if the model answers with these lines, by the numbers of their pieces."""
    answer = [
        SortedLine(pieces=pieces, topic=Topic.other, action_level=ActionLevel.none)
        for pieces in lines
    ]
    sorted_sheet = assemble(split_into_pieces(sheet), SortReply(lines=answer, left_out=[]))
    return {line.text: line.option for line in sorted_sheet.lines}


def test_only_the_clear_lines_of_a_pasted_sheet_are_marked(draft: GuideVersion):
    marks = {line.text: line.option for line in draft.statements}
    assert marks == MARKED | dict.fromkeys(FOR_EVERYONE)


def test_every_choice_leaves_out_only_the_lines_it_rules_out(
    client: TestClient, session: Session, draft: GuideVersion
):
    publish_demo(session, draft)
    session.commit()
    address = f"/api/patient-guides/{draft.patient_slug}"
    in_order = [line.text for line in draft.statements]
    for choices in every_choice():
        code = code_for(draft.patient_slug, choices) or ""
        lines = client.get(address, params={"code": code}).json()["lines"]
        left_out = {text for text, option in MARKED.items() if option in choices.not_applying}
        assert [line["text"] for line in lines] == [t for t in in_order if t not in left_out]


def test_no_line_of_a_pasted_sheet_gets_a_second_condition(
    client: TestClient, session: Session, draft: GuideVersion
):
    publish_demo(session, draft)
    session.commit()
    lines = client.get(f"/api/patient-guides/{draft.patient_slug}").json()["lines"]
    for line in lines:
        shown = f"{line['condition'] or ''} {line['text']}"
        assert shown.count("If you") == (0 if line["text"] in WITHOUT_CONDITION else 1), shown


def test_the_model_cannot_put_a_line_below_a_condition():
    """Without bullets, only the first row is surely about the drain."""
    sheet = "If you have a drain:\nEmpty it twice a day.\nWalk every day."
    assert marks_in(sheet, [1, 2], [1, 3]) == {
        "If you have a drain: Empty it twice a day.": Option.drain,
        "If you have a drain: Walk every day.": None,
    }


def test_sentences_that_the_model_puts_together_stay_for_everyone():
    sheet = "If you have a drain, empty it twice a day. Walk every day."
    assert marks_in(sheet, [1, 2]) == {sheet: None}
