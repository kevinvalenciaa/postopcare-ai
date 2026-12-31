"""The way in: a sheet is sorted, stored as a draft and shown with its problems."""

from __future__ import annotations

import json
import logging
from collections import Counter
from typing import Any, Iterator

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import func, select

from core.checks import Kind
from core.sheets import recognizer, sorter
from db.models import Guide, GuideVersion, Origin, Source, get_session
from tests.fake_openai import (
    CUT_OFF_REPLY,
    EMPTY_REPLY,
    REFUSAL,
    SOUP_RECIPE,
    FakeModel,
    Reply,
)
from tests.sheets import SHEETS, SampleSheet, careful_reply

SHEET = "Do not:\n• lift more than 10 lb\nCall 911 for chest pain."
# A word that appears nowhere else, to look for in logs.
MARKED_SHEET = f"{SHEET}\nEat xylophone soup."


def paste(client: TestClient, sheet: str = SHEET, **fields: Any) -> Response:
    return client.post("/api/guides", json={"surgery": "Tonsil removal", "sheet": sheet, **fields})


def review(client: TestClient, created: Response) -> dict[str, Any]:
    assert created.status_code == 201, created.text
    return client.get(f"/api/guides/{created.json()['id']}/review").json()


def stored_draft(created: Response) -> GuideVersion:
    session = get_session()
    guide = session.scalar(select(Guide).where(Guide.public_id == created.json()["id"]))
    return guide.versions[0]


def guides_stored() -> int:
    with get_session() as session:
        return session.scalar(select(func.count()).select_from(Guide))


@pytest.fixture
def nothing_is_stored(client: TestClient) -> Iterator[None]:
    before = guides_stored()
    yield
    assert guides_stored() == before


@pytest.fixture
def no_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "")


# The sample sheet


def test_sample_shows_exactly_its_four_planted_problems(client: TestClient, no_key: None):
    guide = review(client, client.post("/api/guides/sample"))
    lines = {line["id"]: line["text"] for line in guide["lines"]}
    found = [
        (problem["kind"], problem["missing"], [lines[id] for id in problem["lineIds"]])
        for problem in guide["problems"]
    ]
    assert sorted(found, key=str) == [
        (
            "contradiction",
            None,
            ["You may shower after 24 hours.", "Keep the cuts dry for 2 days."],
        ),
        ("missing", "bleeding", []),
        ("no_source", None, ["Avoid stairs for 2 days."]),
        ("vague", None, ["No heavy lifting."]),
    ]


def test_sample_calls_no_model(client: TestClient, fake_model: FakeModel, no_key: None):
    review(client, client.post("/api/guides/sample"))
    assert fake_model.requests == []


def test_sample_records_that_no_model_sorted_it(client: TestClient):
    draft = stored_draft(client.post("/api/guides/sample"))
    assert (draft.model_version, draft.prompt_version) == (None, None)


def test_each_sample_has_its_own_address(client: TestClient):
    first, second = (client.post("/api/guides/sample").json()["id"] for _ in range(2))
    assert first != second


# A pasted sheet


@pytest.mark.parametrize("sheet", SHEETS, ids=str)
def test_pasted_sheet_is_shown_line_by_line(
    client: TestClient, fake_model: FakeModel, sheet: SampleSheet
):
    fake_model.queue(Reply(content=careful_reply(sheet).model_dump_json()))
    guide = review(client, paste(client, sheet.text, surgery=sheet.surgery))
    assert [line["text"] for line in guide["lines"]] == [line.text for line in sheet.lines]
    assert guide["leftOut"] == list(sheet.left_out)


def test_sheet_is_recognized_and_sorted_once_and_checked_twice(
    client: TestClient, fake_model: FakeModel
):
    paste(client)
    assert fake_model.tasks == [
        "recognized_text",
        "sorted_sheet",
        "checked_guide",
        "checked_guide",
    ]


def test_new_guide_comes_with_its_name(client: TestClient, fake_model: FakeModel):
    assert paste(client, surgery=" tonsil removal ").json()["operationName"] == "Tonsil removal"
    sample = client.post("/api/guides/sample").json()
    assert sample["operationName"] == "Laparoscopic gallbladder removal"


def test_api_never_lists_the_guides(client: TestClient):
    assert client.get("/api/guides").status_code == 405


def test_line_says_what_the_patient_has_to_do(client: TestClient, fake_model: FakeModel):
    guide = review(client, paste(client))
    assert [(line["text"], line["actionLevel"]) for line in guide["lines"]] == [
        ("Do not: lift more than 10 lb", "none"),
        ("Call 911 for chest pain.", "call_911"),
    ]


def test_line_shows_on_the_days_its_words_give(client: TestClient, fake_model: FakeModel):
    guide = review(client, paste(client, "Do not:\n• drive for 2 weeks"))
    assert [(line["firstDay"], line["lastDay"]) for line in guide["lines"]] == [(0, 13)]


def test_line_says_whether_its_time_is_in_hours(client: TestClient, fake_model: FakeModel):
    guide = review(client, paste(client, "• Rest for 24 hours\n• Do not drive for 2 weeks"))
    assert [line["isTimedInHours"] for line in guide["lines"]] == [True, False]


def test_sentence_that_sends_for_help_is_filed_under_call_us(
    client: TestClient, fake_model: FakeModel
):
    guide = review(client, paste(client, "Get help if you feel faint.\nCome back in 2 weeks."))
    assert [(line["text"], line["actionLevel"]) for line in guide["lines"]] == [
        ("Get help if you feel faint.", "call_clinic"),
        ("Come back in 2 weeks.", "none"),
    ]


def test_reason_to_call_that_the_model_takes_for_advice_is_filed_under_call_us(
    client: TestClient, fake_model: FakeModel
):
    sheet = "Call us if you have an allergic reaction.\nCall us if you need a refill."
    guide = review(client, paste(client, sheet))
    assert [(line["text"], line["actionLevel"]) for line in guide["lines"]] == [
        ("Call us if you have an allergic reaction.", "call_clinic"),
        ("Call us if you need a refill.", "none"),
    ]


def test_line_that_names_emergency_care_is_filed_under_911(
    client: TestClient, fake_model: FakeModel
):
    sheet = "Have someone drive you to the ER if you faint.\nDo not call 911 for refills."
    guide = review(client, paste(client, sheet))
    assert [(line["text"], line["actionLevel"]) for line in guide["lines"]] == [
        ("Have someone drive you to the ER if you faint.", "call_911"),
        ("Do not call 911 for refills.", "none"),
    ]


def test_warning_signs_are_filed_under_call_us(client: TestClient, fake_model: FakeModel):
    guide = review(client, paste(client, "Warning signs:\n• Yellow skin or eyes"))
    assert [(line["text"], line["actionLevel"]) for line in guide["lines"]] == [
        ("Warning signs: Yellow skin or eyes", "call_clinic")
    ]


def test_blank_on_the_sheet_is_a_problem(client: TestClient, fake_model: FakeModel):
    guide = review(client, paste(client, "Follow-up: See Dr. ____ on ____."))
    [blank] = [problem for problem in guide["problems"] if problem["kind"] == Kind.blank]
    assert blank["needs"] == [{"id": "blank", "text": "what goes in the blank"}]


def test_draft_keeps_the_pasted_sheet_as_its_source(client: TestClient, fake_model: FakeModel):
    draft = stored_draft(paste(client))
    [pasted] = draft.sources
    assert (pasted.licence, pasted.text) == ("clinic", SHEET)
    assert {(line.origin, line.source, line.option) for line in draft.statements} == {
        (Origin.clinic, pasted, None)
    }


def test_draft_records_the_model_and_the_prompt(client: TestClient, fake_model: FakeModel):
    fake_model.queue(
        Reply(
            content='{"lines":[{"pieces":[1],"topic":"other","action_level":"none"}],"left_out":[]}',
            model="dated-model",
        )
    )
    draft = stored_draft(paste(client))
    assert (draft.model_version, draft.prompt_version) == ("dated-model", sorter.PROMPT_VERSION)


@pytest.mark.parametrize("surgery", ["Knee replacement", " knee  REPLACEMENT "])
def test_surgery_with_published_sources_gets_them(
    client: TestClient, fake_model: FakeModel, surgery: str
):
    draft = stored_draft(paste(client, surgery=surgery))
    assert draft.guide.operation_name == "Knee replacement"
    assert len(draft.sources) > 1


def test_surgery_keeps_the_name_the_clinic_gives_it(client: TestClient, fake_model: FakeModel):
    guide = review(client, paste(client, surgery="Total knee replacement"))
    assert guide["operationName"] == "Total knee replacement"


@pytest.mark.parametrize(
    ("surgery", "surgery_id"),
    [
        ("Total knee replacement", "knee-replacement"),
        ("Tonsil removal", "tonsil-removal"),
        ("Hernia repair", None),
        ("Hip resurfacing", None),
        ("Concussion", None),
    ],
)
def test_guide_is_linked_to_the_list_if_its_surgery_is_on_it(
    client: TestClient, fake_model: FakeModel, surgery: str, surgery_id: str | None
):
    guide = stored_draft(paste(client, surgery=surgery)).guide
    assert (guide.operation_name, guide.surgery_id) == (surgery, surgery_id)


def test_sample_is_linked_to_its_surgery(client: TestClient):
    guide = stored_draft(client.post("/api/guides/sample")).guide
    assert guide.surgery_id == "keyhole-gallbladder-removal"


def test_person_is_told_which_sources_the_sheet_is_compared_with(
    client: TestClient, fake_model: FakeModel
):
    guide = review(client, paste(client, surgery="Total knee replacement"))
    [note] = [note for note in guide["notes"] if note["kind"] == "compared_with"]
    assert note["message"].startswith("We compared your sheet with sources on knee replacement")
    assert "Agency for Healthcare Research and Quality (AHRQ)" in note["message"]


def test_other_surgery_is_checked_without_sources(client: TestClient, fake_model: FakeModel):
    guide = review(client, paste(client, "No heavy lifting.", surgery="Tonsil removal"))
    assert "no_published_source" in [note["kind"] for note in guide["notes"]]
    assert {"missing", "vague"} <= {problem["kind"] for problem in guide["problems"]}


def test_phone_numbers_can_be_left_empty(client: TestClient, fake_model: FakeModel):
    guide = review(client, paste(client))
    assert "phone_numbers" in [problem["missing"] for problem in guide["problems"]]


def test_phone_numbers_are_kept(client: TestClient, fake_model: FakeModel):
    phones = {"daytimePhone": "(402) 555-0136 ext. 12", "afterHoursPhone": "402.555.0137"}
    guide = review(client, paste(client, **phones))
    assert {name: guide[name] for name in phones} == phones


@pytest.mark.parametrize("phone", ["555-0100", "+1 402 555 0136", "(402) 555-0136 x12", " "])
def test_phone_number_with_enough_digits_is_taken(
    client: TestClient, fake_model: FakeModel, phone: str
):
    assert paste(client, daytimePhone=phone).status_code == 201


@pytest.mark.parametrize(
    "phone", ["-", "0", "()", "+", "ext 5", "x 12345678", "555-010", "555-010 ext. 1234"]
)
@pytest.mark.parametrize("field", ["daytimePhone", "afterHoursPhone"])
def test_phone_number_without_7_digits_is_refused_in_plain_words(
    client: TestClient, nothing_is_stored: None, field: str, phone: str
):
    refused = paste(client, **{field: phone})
    assert refused.status_code == 422
    [error] = refused.json()["detail"]
    assert error["msg"] == ("A phone number needs at least 7 digits, not counting an extension.")


def test_passage_comes_with_its_credit(client: TestClient):
    guide = review(client, client.post("/api/guides/sample"))
    passages = [passage for problem in guide["problems"] for passage in problem["passages"]]
    assert passages
    assert all(passage["text"] and passage["credit"] for passage in passages)


def test_unknown_address_is_not_found(client: TestClient):
    assert client.get("/api/guides/nothing-here/review").status_code == 404


# Limits


@pytest.mark.parametrize(
    "fields",
    [
        {"sheet": ""},
        {"sheet": " \n--- 123"},
        {"sheet": "a" * 12_001},
        {"surgery": "  "},
        {"surgery": "a" * 201},
        {"daytimePhone": "Jane Roe"},
        {"afterHoursPhone": "5" * 41},
        {"unknown": "field"},
    ],
    ids=lambda fields: next(iter(fields)),
)
def test_unusable_form_is_refused(
    client: TestClient, fake_model: FakeModel, nothing_is_stored: None, fields: dict[str, str]
):
    assert paste(client, **{"sheet": SHEET, **fields}).status_code == 422
    assert fake_model.requests == []


def test_form_can_show_the_limit_the_api_enforces(client: TestClient, fake_model: FakeModel):
    limit = client.get("/api/guides/options").json()["maxSheetLength"]
    longest = "Rest. ".ljust(limit, "a")
    assert paste(client, longest).status_code == 201
    assert paste(client, f"{longest}a").status_code == 422


# Details that could identify a patient


@pytest.mark.parametrize(
    "fields",
    [
        {"sheet": f"{SHEET}\nWrite to jane@example.com"},
        {"sheet": f"{SHEET}\nYour visit is on 3/14/2026"},
        {"sheet": f"{SHEET}\nMRN: 12345678"},
        {"sheet": f"Patient name: Jane Roe\n{SHEET}"},
        {"surgery": "Hernia repair, DOB 4/12/1960"},
        {"daytimePhone": "04-12-1960"},
    ],
    ids=["email", "date", "record-number", "label", "surgery", "phone"],
)
def test_details_stop_the_request_before_anything_is_sent_or_stored(
    client: TestClient, fake_model: FakeModel, nothing_is_stored: None, fields: dict[str, str]
):
    refused = paste(client, **{"sheet": SHEET, **fields})
    assert refused.status_code == 409
    assert refused.json()["patientDetails"]
    assert fake_model.requests == []


def test_confirmed_details_let_the_sheet_through(client: TestClient, fake_model: FakeModel):
    sheet = f"{SHEET}\nRevised March 2026"
    shown = paste(client, sheet).json()["patientDetails"]
    assert paste(client, sheet, confirmedDetails=shown).status_code == 201


def test_confirmation_does_not_cover_a_detail_added_later(
    client: TestClient, fake_model: FakeModel, nothing_is_stored: None
):
    sheet = f"{SHEET}\nRevised March 2026"
    shown = paste(client, sheet).json()["patientDetails"]
    refused = paste(client, f"{sheet}\nMRN: 12345678", confirmedDetails=shown)
    assert refused.status_code == 409
    assert [detail["text"] for detail in refused.json()["patientDetails"]] == ["MRN: 12345678"]


# A text that is no recovery sheet


def test_text_that_is_something_else_is_said_so_before_it_is_sorted(
    client: TestClient, fake_model: FakeModel, nothing_is_stored: None
):
    refused = paste(client, SOUP_RECIPE)
    assert refused.status_code == 409
    assert refused.json()["isNoRecoverySheet"] is True
    assert fake_model.tasks == ["recognized_text"]


def test_person_can_use_it_anyway(client: TestClient, fake_model: FakeModel):
    assert paste(client, SOUP_RECIPE, isConfirmedSheet=True).status_code == 201
    assert "recognized_text" not in fake_model.tasks


def test_text_that_the_model_is_unsure_about_is_sorted(client: TestClient, fake_model: FakeModel):
    fake_model.queue_text_kind(Reply(content='{"kind": "unclear"}'))
    assert paste(client).status_code == 201


@pytest.mark.parametrize(
    "reply",
    [
        REFUSAL,
        EMPTY_REPLY,
        CUT_OFF_REPLY,
        Reply(content='{"kind": "xylophone"}'),
        Reply(status_code=429),
        Reply(seconds=0.5),
    ],
    ids=["refused", "empty", "cut-off", "unknown-kind", "busy", "slow"],
)
def test_sheet_is_sorted_if_nobody_can_tell_what_it_is(
    client: TestClient,
    fake_model: FakeModel,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    reply: Reply,
):
    monkeypatch.setattr(recognizer, "TIMEOUT_SECONDS", 0.1)
    fake_model.queue_text_kind(reply)
    assert paste(client, MARKED_SHEET).status_code == 201
    assert "xylophone" not in caplog.text


# Failures


@pytest.mark.parametrize(
    ("reply", "status_code", "reason"),
    [
        (REFUSAL, 502, "refused"),
        (EMPTY_REPLY, 502, "not usable"),
        (CUT_OFF_REPLY, 502, "not usable"),
        (Reply(content="Here are your lines!"), 502, "not usable"),
        (Reply(content='{"lines": [], "left_out": [1, 2, 3]}'), 502, "not usable"),
        (Reply(status_code=401), 503, "key"),
        (Reply(status_code=429), 503, "busy"),
        (Reply(status_code=500), 502, "problem"),
    ],
    ids=["refused", "empty", "cut-off", "not-json", "no-lines", "bad-key", "busy", "server-error"],
)
def test_failure_is_explained_and_stores_nothing(
    client: TestClient,
    fake_model: FakeModel,
    nothing_is_stored: None,
    reply: Reply,
    status_code: int,
    reason: str,
):
    fake_model.queue(reply)
    failed = paste(client)
    assert failed.status_code == status_code
    assert reason in failed.json()["detail"]


def test_slow_model_is_given_up(
    client: TestClient,
    fake_model: FakeModel,
    nothing_is_stored: None,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(sorter, "TIMEOUT_SECONDS", 0.1)
    fake_model.queue(Reply(seconds=0.5))
    failed = paste(client)
    assert failed.status_code == 504
    assert "took too long" in failed.json()["detail"]


def test_next_try_can_work(client: TestClient, fake_model: FakeModel):
    fake_model.queue(REFUSAL)
    assert [paste(client).status_code for _ in range(2)] == [502, 201]


def test_pasting_is_off_without_a_key(client: TestClient, nothing_is_stored: None, no_key: None):
    assert client.get("/api/guides/options").json()["canAskModel"] is False
    assert paste(client).status_code == 503


def test_pasted_text_is_never_logged(
    client: TestClient, fake_model: FakeModel, caplog: pytest.LogCaptureFixture
):
    caplog.set_level(logging.INFO)
    fake_model.queue(Reply(), REFUSAL, Reply(content=json.dumps({"lines": MARKED_SHEET})))
    outcomes = Counter(paste(client, MARKED_SHEET).status_code for _ in range(4))
    paste(client, f"{MARKED_SHEET}\nMRN: 12345678")
    assert outcomes == {502: 3, 201: 1}
    assert "xylophone" not in caplog.text


def test_database_error_does_not_quote_the_sheet(client: TestClient):
    with get_session() as session, pytest.raises(Exception) as error:
        session.add(Source(text=MARKED_SHEET))
        session.flush()
    assert "xylophone" not in str(error.value)
