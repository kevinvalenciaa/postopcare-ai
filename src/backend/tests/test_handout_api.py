from typing import Iterator
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from tests.fake_openai import (
    ANSWERING_MODEL,
    CUT_OFF_REPLY,
    EMPTY_REPLY,
    FAKE_REPLY,
    FakeModel,
    Reply,
)


def request_handout(client: TestClient) -> Response:
    return client.post(
        "/api/generate-handout",
        json={"procedure_id": "total-hip-replacement", "section": "overview"},
    )


@pytest.fixture
def handout(client: TestClient) -> dict:
    response = request_handout(client)
    assert response.status_code == 200, response.text
    return response.json()


def saved_model_versions() -> list[str]:
    """The model recorded on each saved handout, oldest first."""
    # Imported here because db.models reads DATABASE_URL on import.
    from db.models import Handout, get_session

    with get_session() as session:
        return [handout.model_version for handout in session.query(Handout).order_by(Handout.id)]


def section_texts(handout: dict) -> list[str]:
    return [section["content"] for section in handout["sections"]]


def test_generated_handout_is_for_the_chosen_procedure(handout: dict):
    assert "Total Hip Replacement" in handout["title"]


def test_generated_handout_contains_the_model_reply(handout: dict):
    assert set(section_texts(handout)) == {FAKE_REPLY}


def test_saved_handout_can_be_fetched_by_its_link(client: TestClient, handout: dict):
    slug = urlparse(handout["publicUrl"]).path.removeprefix("/h/")

    saved = client.get(f"/api/handouts/{slug}").json()

    assert saved["title"] == handout["title"]
    assert section_texts(saved) == section_texts(handout)


def test_saved_handout_records_the_model_that_answered(handout: dict):
    assert saved_model_versions()[-1] == ANSWERING_MODEL


def test_saved_handout_records_every_model_that_answered(
    client: TestClient, fake_model: FakeModel
):
    fake_model.queue(Reply(model="older-version"))

    request_handout(client)

    assert saved_model_versions()[-1] == f"older-version, {ANSWERING_MODEL}"


@pytest.mark.parametrize(
    ("bad_reply", "problem"),
    [(EMPTY_REPLY, "returned an empty reply"), (CUT_OFF_REPLY, "did not finish its reply")],
    ids=["empty", "cut-off"],
)
def test_unusable_reply_is_reported(
    client: TestClient, fake_model: FakeModel, bad_reply: Reply, problem: str
):
    fake_model.queue(bad_reply)

    response = request_handout(client)

    assert response.status_code == 502
    assert problem in response.json()["detail"]


@pytest.mark.parametrize("bad_reply", [EMPTY_REPLY, CUT_OFF_REPLY], ids=["empty", "cut-off"])
def test_nothing_is_saved_when_one_section_is_unusable(
    client: TestClient, fake_model: FakeModel, bad_reply: Reply
):
    saved_before = saved_model_versions()
    fake_model.queue(Reply(), bad_reply)

    request_handout(client)

    assert saved_model_versions() == saved_before


def test_unknown_link_is_not_found(client: TestClient):
    assert client.get("/api/handouts/no-such-link").status_code == 404


def test_unknown_procedure_is_not_found(client: TestClient):
    response = client.post(
        "/api/generate-handout",
        json={"procedure_id": "no-such-procedure", "section": "overview"},
    )
    assert response.status_code == 404


@pytest.fixture(
    params=[("OPENAI_API_KEY", ""), ("OPENAI_BASE_URL", "http://127.0.0.1:9/v1")],
    ids=["no key", "no connection"],
)
def broken_model(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> Iterator[None]:
    # Imported here because the app must load its test settings first.
    from core.llm_client import _client

    setting, value = request.param
    monkeypatch.setenv(setting, value)
    _client.cache_clear()
    yield
    _client.cache_clear()


@pytest.mark.usefixtures("broken_model")
def test_failed_model_request_names_the_section(client: TestClient):
    response = client.post(
        "/api/generate-handout",
        json={"procedure_id": "total-hip-replacement", "section": "overview"},
    )

    assert response.status_code == 502
    assert "could not write the Overview section" in response.json()["detail"]
