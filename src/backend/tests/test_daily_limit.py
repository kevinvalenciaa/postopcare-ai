"""The public demo asks the model for a few live guides a day, whatever visitors do."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any, Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import delete, select, text

from api import live_ai
from api.allowed_pages import pages_that_may_call
from core.llm_client import (
    MAX_COMPLETION_TOKENS,
    ModelReply,
    RequestTooLongError,
    generate_json,
)
from core.public_demo import PUBLIC_DEMO, demo_rules
from db.live_guides import Limit, count_live_guide, let_visitor_go_on, limit_reached
from db.models import DemoDay, LiveGuide, get_engine, get_session
from tests.evals.prices import dollars_for
from tests.fake_openai import REFUSAL, SOUP_RECIPE, FakeModel, Reply

HEADER = "Fly-Client-IP"  # one that a host sets itself
SHEET = "Do not:\n• lift more than 10 lb\nCall 911 for chest pain."
REQUESTS_FOR_A_PASTED_GUIDE = ["recognized_text", "sorted_sheet", "checked_guide", "checked_guide"]
NOON = datetime(2026, 12, 31, 12)
NEXT_DAY = datetime(2027, 1, 1, 0, 0, 1)


def paste(client: TestClient, visitor: str, sheet: str = SHEET, **fields: Any) -> Response:
    json = {"surgery": "Tonsil removal", "sheet": sheet, **fields}
    return client.post("/api/guides", json=json, headers={HEADER: visitor})


def draft(client: TestClient, visitor: str) -> Response:
    json = {"surgeryId": "knee-replacement"}
    return client.post("/api/guides/drafts", json=json, headers={HEADER: visitor})


def check_again(client: TestClient, visitor: str) -> Response:
    guide = client.post("/api/guides/sample").json()["id"]
    revision = client.get(f"/api/guides/{guide}/review").json()["revision"]
    headers = {HEADER: visitor, "If-Match": revision}
    return client.post(f"/api/guides/{guide}/ai-check", headers=headers)


def options(client: TestClient, visitor: str) -> dict[str, Any]:
    return client.get("/api/guides/options", headers={HEADER: visitor}).json()


def address(number: int) -> str:
    return f"203.0.113.{number}"


def use_up_the_day(client: TestClient) -> None:
    for number in range(PUBLIC_DEMO.live_guides_a_day):
        assert paste(client, address(number)).status_code == 201


def forget_all_days() -> None:
    with get_session() as session:
        session.execute(delete(DemoDay))
        session.commit()


@pytest.fixture
def demo(
    client: TestClient, fake_model: FakeModel, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    monkeypatch.setenv("PUBLIC_DEMO", "1")
    monkeypatch.setenv("VISITOR_ADDRESS_HEADER", HEADER)
    monkeypatch.setattr(live_ai, "utc_now", lambda: NOON)
    forget_all_days()
    yield client
    forget_all_days()


def test_only_an_off_word_or_nothing_keeps_the_demo_off(monkeypatch: pytest.MonkeyPatch):
    for setting in ["", "0", "off", "False", " no "]:
        monkeypatch.setenv("PUBLIC_DEMO", setting)
        assert demo_rules() is None
    for setting in ["1", "true", "ture"]:
        monkeypatch.setenv("PUBLIC_DEMO", setting)
        assert demo_rules() is PUBLIC_DEMO


def test_nothing_is_counted_without_the_demo(client: TestClient, fake_model: FakeModel):
    assert [paste(client, address(1)).status_code for _ in range(4)] == [201] * 4
    assert options(client, address(1))["limit"] is None
    with get_session() as session:
        assert session.scalars(select(DemoDay)).all() == []


def test_a_day_has_three_guides_in_all(demo: TestClient, fake_model: FakeModel):
    use_up_the_day(demo)
    asked = len(fake_model.requests)
    refused = paste(demo, address(99))
    assert refused.status_code == 429
    assert "for all visitors together" in refused.json()["detail"]
    assert len(fake_model.requests) == asked


@pytest.mark.parametrize("ask_again", [paste, draft, check_again])
def test_a_visitor_has_one_guide_a_day(
    demo: TestClient, fake_model: FakeModel, ask_again: Callable[[TestClient, str], Response]
):
    assert paste(demo, address(1)).status_code == 201
    refused = ask_again(demo, address(1))
    assert refused.status_code == 429
    assert "for each visitor" in refused.json()["detail"]
    assert fake_model.tasks == REQUESTS_FOR_A_PASTED_GUIDE


@pytest.mark.parametrize("ask", [paste, draft, check_again])
def test_each_way_to_the_model_counts_once(
    demo: TestClient, ask: Callable[[TestClient, str], Response]
):
    assert ask(demo, address(1)).is_success
    with get_session() as session:
        assert len(session.scalars(select(LiveGuide)).all()) == 1


def test_ten_visitors_at_once_get_three_guides(demo: TestClient, fake_model: FakeModel):
    with ThreadPoolExecutor(10) as pool:
        answers = list(pool.map(lambda number: paste(demo, address(number)), range(10)))
    assert sorted(answer.status_code for answer in answers) == [201] * 3 + [429] * 7
    assert len(fake_model.requests) == 3 * len(REQUESTS_FOR_A_PASTED_GUIDE)


def test_one_visitor_ten_times_at_once_gets_one_guide(demo: TestClient, fake_model: FakeModel):
    with ThreadPoolExecutor(10) as pool:
        answers = list(pool.map(lambda _: paste(demo, address(1)), range(10)))
    assert sorted(answer.status_code for answer in answers) == [201] + [429] * 9
    assert len(fake_model.requests) == len(REQUESTS_FOR_A_PASTED_GUIDE)


@pytest.mark.parametrize("failure", [REFUSAL, Reply(status_code=500)], ids=["refused", "broken"])
def test_a_failed_call_stays_counted(demo: TestClient, fake_model: FakeModel, failure: Reply):
    fake_model.queue(failure)
    assert paste(demo, address(1)).status_code == 502
    assert paste(demo, address(1)).status_code == 429


def test_the_count_is_stored_before_the_model_is_asked(
    demo: TestClient, monkeypatch: pytest.MonkeyPatch
):
    counted: list[int] = []

    def look_from_outside(_sheet: str) -> bool:
        with get_session() as another_session:
            counted.append(len(another_session.scalars(select(LiveGuide)).all()))
        raise ConnectionAbortedError  # nobody expects this one

    monkeypatch.setattr("api.guides.is_surely_something_else", look_from_outside)
    with pytest.raises(ConnectionAbortedError):
        paste(demo, address(1))
    assert counted == [1]
    assert options(demo, address(1))["limit"]["reason"].startswith("You’ve had")


def test_a_restart_forgets_nothing(demo: TestClient, fake_model: FakeModel):
    use_up_the_day(demo)
    get_engine().dispose()
    get_engine.cache_clear()
    with TestClient(demo.app) as restarted:
        assert paste(restarted, address(99)).status_code == 429


def test_a_new_day_starts_at_zero(demo: TestClient, monkeypatch: pytest.MonkeyPatch):
    use_up_the_day(demo)
    monkeypatch.setattr(live_ai, "utc_now", lambda: NEXT_DAY)
    assert options(demo, address(0))["canAskModel"] is True
    assert paste(demo, address(0)).status_code == 201


def test_a_new_day_deletes_who_came_before(demo: TestClient, monkeypatch: pytest.MonkeyPatch):
    paste(demo, address(1))
    with get_session() as session:
        before = session.scalars(select(LiveGuide.visitor)).one()
    monkeypatch.setattr(live_ai, "utc_now", lambda: NEXT_DAY)
    paste(demo, address(1))
    with get_session() as session:
        assert session.scalars(select(LiveGuide.visitor)).one() != before
        assert session.scalars(select(DemoDay.day)).all() == [NEXT_DAY.date()]


def test_an_answer_after_midnight_gives_nobody_else_another_guide(demo: TestClient):
    with get_session() as session:
        before_midnight = count_live_guide(session, PUBLIC_DEMO, address(1), NOON.date())
        after_midnight = count_live_guide(session, PUBLIC_DEMO, address(2), NEXT_DAY.date())
        assert before_midnight.id == after_midnight.id

        let_visitor_go_on(session, before_midnight)

        assert limit_reached(session, PUBLIC_DEMO, address(2), NEXT_DAY.date()) is Limit.visitor


def test_the_address_is_stored_nowhere(demo: TestClient):
    paste(demo, address(77))
    with get_session() as session:
        rows = [
            str(row)
            for table in ("demo_days", "live_guides")
            for row in session.execute(text(f"SELECT * FROM {table}"))
        ]
    assert len(rows) == 2
    assert address(77) not in "".join(rows)


def test_a_sheet_taken_for_something_else_can_still_be_used(demo: TestClient):
    assert paste(demo, address(1), SOUP_RECIPE).status_code == 409
    assert options(demo, address(1))["canAskModel"] is True
    assert paste(demo, address(1), SOUP_RECIPE, isConfirmedSheet=True).status_code == 201
    assert paste(demo, address(1)).status_code == 429


def test_going_on_works_only_once(demo: TestClient, fake_model: FakeModel):
    answers = [paste(demo, address(1), SOUP_RECIPE).status_code for _ in range(4)]
    assert answers == [409, 409, 429, 429]
    assert fake_model.tasks == ["recognized_text"] * 2


def test_going_on_ten_times_at_once_works_once(demo: TestClient):
    paste(demo, address(1), SOUP_RECIPE)
    with ThreadPoolExecutor(10) as pool:
        answers = list(pool.map(lambda _: paste(demo, address(1)), range(10)))
    assert sorted(answer.status_code for answer in answers) == [201] + [429] * 9


def test_a_place_that_waits_for_an_answer_is_taken(demo: TestClient):
    for number in range(PUBLIC_DEMO.live_guides_a_day):
        paste(demo, address(number), SOUP_RECIPE)
    assert paste(demo, address(99)).status_code == 429


@pytest.mark.parametrize(
    "refused_anyway",
    [
        {"sheet": "MRN: 12345678"},
        {"sheet": "x\n" * 1000},
        {"sheet": ""},
    ],
    ids=["patient details", "too many rows", "empty"],
)
def test_what_is_refused_before_the_model_costs_nothing(
    demo: TestClient, fake_model: FakeModel, refused_anyway: dict[str, str]
):
    assert paste(demo, address(1), **refused_anyway).status_code in (409, 422)
    assert paste(demo, address(1)).status_code == 201


def test_the_start_page_learns_which_limit_is_reached(demo: TestClient):
    assert options(demo, address(0))["limit"] is None
    use_up_the_day(demo)
    assert options(demo, address(0))["canAskModel"] is False
    assert options(demo, address(0))["limit"]["reason"].startswith("You’ve had")
    assert options(demo, address(99))["limit"]["reason"].startswith("Today’s")


def test_the_start_page_gets_the_three_examples_instead(demo: TestClient):
    paste(demo, address(1))
    examples = options(demo, address(1))["limit"]["examples"]
    assert [each["patientSlug"] for each in examples] == [
        "gallbladder-demo",
        "hernia-demo",
        "knee-demo",
    ]


def test_without_a_key_the_key_is_the_reason(demo: TestClient, monkeypatch: pytest.MonkeyPatch):
    use_up_the_day(demo)
    monkeypatch.setenv("OPENAI_API_KEY", "")
    assert options(demo, address(99)) == {
        "canAskModel": False,
        "maxSheetLength": 12_000,
        "guidesLastHours": 24,
        "limit": None,
    }


def test_the_sample_and_the_examples_need_no_live_guide(demo: TestClient):
    use_up_the_day(demo)
    assert demo.post("/api/guides/sample").status_code == 201
    copied = demo.post("/api/guides/example-copies", json={"exampleId": "knee-demo"})
    assert copied.status_code == 201


def ask_with(characters: int) -> ModelReply:
    return generate_json("é" * characters, "", "answer", {}, 5, default_model="any")


def test_no_request_is_longer_than_the_demo_allows(demo: TestClient, fake_model: FakeModel):
    in_two_bytes_each = PUBLIC_DEMO.longest_request_bytes // 2
    ask_with(in_two_bytes_each)
    with pytest.raises(RequestTooLongError):
        ask_with(in_two_bytes_each + 1)
    assert len(fake_model.requests) == 1


def test_a_request_can_be_longer_without_the_demo(client: TestClient, fake_model: FakeModel):
    ask_with(PUBLIC_DEMO.longest_request_bytes)
    assert len(fake_model.requests) == 1


def test_a_day_costs_less_than_two_dollars(demo: TestClient, fake_model: FakeModel):
    """The dearest way to use up a live guide: a sheet that isn't one, and then a draft."""
    paste(demo, address(1), SOUP_RECIPE)
    draft(demo, address(1))
    longest = ModelReply("", "", PUBLIC_DEMO.longest_request_bytes, MAX_COMPLETION_TOKENS)
    models = [request["model"] for request in fake_model.requests]
    assert len(models) == 4
    live_guide = sum(dollars_for(model, [longest]) for model in models)
    assert live_guide * PUBLIC_DEMO.live_guides_a_day < 2


def test_public_pages_may_call_the_api_in_the_demo_only(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://demo.example/")
    monkeypatch.setenv("PUBLIC_DEMO", "")
    assert "https://demo.example" not in pages_that_may_call()
    monkeypatch.setenv("PUBLIC_DEMO", "1")
    assert "https://demo.example" in pages_that_may_call()
