"""In the public demo, visitors' guides end after a day, and nobody reaches someone else's."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Iterator

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select

from core.public_demo import PUBLIC_DEMO
from db import ended_guides
from db.example_addresses import EXAMPLE_ADDRESSES
from db.finished_guides import finished_guide_for
from db.models import Guide, GuideVersion, Statement, get_session, utc_now
from db.random_ids import random_id
from tests.patient_links import GALLBLADDER_GUIDE, approved_guide
from tests.test_reviews_api import (  # noqa: F401  fixtures
    ReviewScreen,
    approved,
    as_shown,
    named,
    patient_guide,
    sample,
    settled,
    undoing,
)

GUIDE_PATH = "/api/guides/{public_id}"
SAVES_NOTHING = "/copy/code"
JUST_BEFORE_THE_END = PUBLIC_DEMO.guides_last - timedelta(minutes=1)


@pytest.fixture
def demo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PUBLIC_DEMO", "1")


@pytest.fixture
def a_day_later(monkeypatch: pytest.MonkeyPatch) -> None:
    pass_time(monkeypatch, PUBLIC_DEMO.guides_last)


def pass_time(monkeypatch: pytest.MonkeyPatch, time: timedelta) -> None:
    monkeypatch.setattr(ended_guides, "utc_now", lambda: utc_now() + time)


def every_request_about(client: TestClient, public_id: str) -> Iterator[tuple[str, Response]]:
    """To each endpoint that takes a guide's address, so a new one can't be forgotten here."""
    for path, methods in client.app.openapi()["paths"].items():
        if path.startswith(GUIDE_PATH):
            address = path.replace("{public_id}", public_id)
            for name in ("line_id", "edit_id", "decision_id"):
                address = address.replace(f"{{{name}}}", "1")
            for method in methods:
                headers = {"If-Match": "any"}
                request = client.build_request(method.upper(), address, json={}, headers=headers)
                yield f"{method} {path}", client.send(request)


def review(client: TestClient, public_id: str) -> dict[str, Any]:
    return client.get(f"/api/guides/{public_id}/review").json()


# The end


def test_nothing_opens_or_changes_a_guide_that_has_ended(
    client: TestClient,
    approved: ReviewScreen,  # noqa: F811
    demo: None,
    a_day_later: None,
):
    public_id = approved.address.rsplit("/", 1)[1]
    answers = {name: answer.status_code for name, answer in every_request_about(client, public_id)}
    assert len(answers) > 15
    assert set(answers.values()) == {410}


def test_patient_link_of_an_ended_guide_says_so(
    client: TestClient,
    approved: ReviewScreen,  # noqa: F811
    demo: None,
    a_day_later: None,
):
    answer = client.get(approved.shown["patientPath"].replace("/h/", "/api/patient-guides/"))
    assert answer.status_code == 410
    assert answer.json() == {
        "detail": "In this public demo, a guide is only shown for a day, and this one has ended.",
        "hasEnded": True,
    }


def test_a_guide_is_open_until_its_day_is_over(
    client: TestClient,
    approved: ReviewScreen,  # noqa: F811
    demo: None,
    monkeypatch: pytest.MonkeyPatch,
):
    pass_time(monkeypatch, JUST_BEFORE_THE_END)
    assert patient_guide(client, approved)["status"] == "open"


def test_a_new_version_does_not_start_the_day_again(
    client: TestClient,
    approved: ReviewScreen,  # noqa: F811
    demo: None,
    monkeypatch: pytest.MonkeyPatch,
):
    pass_time(monkeypatch, JUST_BEFORE_THE_END)
    approved.settle("POST", "/draft")
    pass_time(monkeypatch, PUBLIC_DEMO.guides_last)
    assert client.get(f"{approved.address}/review").status_code == 410


def test_guides_never_end_without_the_demo(
    client: TestClient,
    approved: ReviewScreen,  # noqa: F811
    a_day_later: None,
):
    assert patient_guide(client, approved)["status"] == "open"


def test_an_ended_guide_stays_stored_as_it_is(
    client: TestClient,
    approved: ReviewScreen,  # noqa: F811
    demo: None,
    monkeypatch: pytest.MonkeyPatch,
):
    before = approved.shown
    with monkeypatch.context() as later:
        pass_time(later, PUBLIC_DEMO.guides_last)
        assert client.get(f"{approved.address}/review").status_code == 410
    approved.reload()
    assert approved.shown == before


def test_the_search_does_not_find_an_ended_guide(
    session: Any, demo: None, monkeypatch: pytest.MonkeyPatch
):
    content = {**GALLBLADDER_GUIDE, "surgery_id": "ear-tubes"}
    approved_guide(session, content)
    assert finished_guide_for(session, "ear-tubes")
    pass_time(monkeypatch, PUBLIC_DEMO.guides_last)
    assert finished_guide_for(session, "ear-tubes") is None


# Saying so in advance


def copy_of(client: TestClient, public_id: str) -> dict[str, Any]:
    return client.get(f"/api/guides/{public_id}/copy").json()


def test_who_makes_a_guide_learns_how_long_it_lasts(client: TestClient, demo: None):
    assert client.get("/api/guides/options").json()["guidesLastHours"] == 24


def test_who_hands_a_guide_over_learns_when_it_ends(
    client: TestClient,
    approved: ReviewScreen,  # noqa: F811
    demo: None,
):
    public_id = approved.address.rsplit("/", 1)[1]
    with get_session() as session:
        guide = select(Guide.created_at).where(Guide.public_id == public_id)
        started = session.scalars(guide).one()
    end = datetime.fromisoformat(copy_of(client, public_id)["endsAt"])
    assert end == (started + PUBLIC_DEMO.guides_last).replace(tzinfo=timezone.utc)


def test_an_example_has_no_end(client: TestClient, demo: None):
    assert copy_of(client, EXAMPLE_ADDRESSES["knee-replacement"])["endsAt"] is None


def test_no_end_is_named_without_the_demo(
    client: TestClient,
    approved: ReviewScreen,  # noqa: F811
):
    assert client.get("/api/guides/options").json()["guidesLastHours"] is None
    assert copy_of(client, approved.address.rsplit("/", 1)[1])["endsAt"] is None


# The examples and the sample


@pytest.mark.parametrize("address", EXAMPLE_ADDRESSES.values())
def test_an_example_never_ends(
    client: TestClient, demo: None, monkeypatch: pytest.MonkeyPatch, address: str
):
    pass_time(monkeypatch, timedelta(days=10_000))
    assert client.get(f"/api/guides/{address}/review").status_code == 200
    assert client.get(f"/api/patient-guides/{address}").status_code == 200


@pytest.mark.parametrize("address", EXAMPLE_ADDRESSES.values())
def test_nothing_changes_an_example(client: TestClient, demo: None, address: str):
    before = review(client, address)
    link_before = client.get(f"/api/patient-guides/{address}").json()
    answers = [
        answer.status_code
        for name, answer in every_request_about(client, address)
        if not name.startswith("get ") and not name.endswith(SAVES_NOTHING)
    ]
    assert len(answers) > 12
    assert set(answers) <= {409, 422}
    assert review(client, address) == before
    assert client.get(f"/api/patient-guides/{address}").json() == link_before


def test_the_sample_can_be_started_again_after_ones_own_has_ended(
    client: TestClient,
    sample: ReviewScreen,  # noqa: F811
    demo: None,
    monkeypatch: pytest.MonkeyPatch,
):
    with monkeypatch.context() as later:
        pass_time(later, PUBLIC_DEMO.guides_last)
        assert client.get(f"{sample.address}/review").status_code == 410
    created = client.post("/api/guides/sample").json()["id"]
    assert review(client, created)["status"] == "draft"


# Someone else's guide


def test_an_address_can_not_be_guessed():
    addresses = {random_id() for _ in range(1_000)}
    assert len(addresses) == 1_000
    assert all(len(address) == 12 and address.isalnum() for address in addresses)


def test_counting_up_finds_no_guide(client: TestClient, approved: ReviewScreen):  # noqa: F811
    with get_session() as session:
        ids = [*session.scalars(select(Guide.id)), *session.scalars(select(GuideVersion.id))]
    for number in {*ids, 0, max(ids) + 1}:
        assert client.get(f"/api/guides/{number}/review").status_code == 404
        assert client.get(f"/api/patient-guides/{number}").status_code == 404


def test_a_patient_link_does_not_give_away_the_review_page(
    client: TestClient,
    approved: ReviewScreen,  # noqa: F811
):
    public_id = approved.address.rsplit("/", 1)[1]
    assert public_id not in str(patient_guide(client, approved))


@pytest.mark.parametrize("method, path", [("PUT", "/lines"), ("DELETE", "/lines/{id}")])
def test_a_line_of_another_guide_can_not_be_changed_from_ones_own(
    client: TestClient,
    sample: ReviewScreen,  # noqa: F811
    method: str,
    path: str,
):
    others = ReviewScreen(client, client.post("/api/guides/sample").json()["id"])
    line = others.shown["lines"][0]
    changed = {"lines": [named(line) | {"text": "Drive home.", "topic": "driving"}]}
    body = changed if method == "PUT" else {"was": as_shown(line)}
    assert sample.send(method, path.format(id=line["id"]), body).status_code == 412
    with get_session() as session:
        assert session.get(Statement, line["id"]).text == line["text"]


def test_an_edit_of_another_guide_can_not_be_undone_from_ones_own(
    client: TestClient,
    sample: ReviewScreen,  # noqa: F811
):
    others = ReviewScreen(client, client.post("/api/guides/sample").json()["id"])
    others.write("Rest for 2 days.")
    [edit] = others.shown["edits"]
    assert sample.send("DELETE", *undoing(edit)).status_code == 412
    others.reload()
    assert "Rest for 2 days." in others.texts
