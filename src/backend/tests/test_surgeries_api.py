"""What the app has for a surgery that someone types."""

import logging
from typing import Any, Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from db import finished_guides
from db.guides import copy_to_draft, publish_demo
from db.models import GuideVersion, get_session
from tests.patient_links import GALLBLADDER_GUIDE, approved_guide, demo_guide, withdraw

# No other test makes a guide for these, and the whole run shares one database.
APPROVED = {
    "operation_name": "Carpal tunnel surgery, left",
    "surgery_id": "carpal-tunnel-release",
}
DEMO = {"operation_name": "Bunion surgery", "surgery_id": "bunion-removal"}


def search(client: TestClient, name: str) -> dict[str, Any]:
    response = client.post("/api/surgeries/search", json={"name": name})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def app_session(client: TestClient):
    with get_session() as session:
        yield session


def publish(
    session: Session, make: Callable, surgery: dict[str, str | None]
) -> GuideVersion:
    version = make(session, GALLBLADDER_GUIDE | surgery)
    session.commit()
    return version


# The answers


@pytest.mark.parametrize("name", ["lap chole", "TKR"])
def test_surgery_with_sources_can_be_drafted(client: TestClient, name: str):
    answer = search(client, name)
    assert (answer["result"], answer["guide"]) == ("can_be_drafted", None)
    assert "NHS website" in answer["publishers"]


def test_surgery_without_sources_needs_the_clinics_sheet(client: TestClient):
    answer = search(client, "trigger finger release")
    assert (answer["result"], answer["publishers"]) == ("needs_your_sheet", [])
    assert answer["surgery"]["name"] == "Trigger finger release"


def test_concussion_is_not_an_operation(client: TestClient):
    assert search(client, "concussion") == {
        "result": "not_an_operation",
        "name": "Concussion",
    }


def test_unclear_name_offers_each_surgery_with_its_own_answer(client: TestClient):
    answer = search(client, "hernia repair")
    assert answer["result"] == "ask_which"
    assert [
        (each["surgery"]["name"], each["result"]) for each in answer["choices"]
    ] == [
        ("Inguinal hernia repair", "can_be_drafted"),
        ("Umbilical hernia repair", "needs_your_sheet"),
        ("Incisional hernia repair", "needs_your_sheet"),
        ("Hiatal hernia repair", "needs_your_sheet"),
    ]


def test_name_that_is_not_listed_is_unknown(client: TestClient):
    assert search(client, "hip resurfacing") == {"result": "unknown"}


@pytest.mark.parametrize("name", ["", "  ", "a" * 201])
def test_unusable_name_is_refused(client: TestClient, name: str):
    assert client.post("/api/surgeries/search", json={"name": name}).status_code == 422


def test_typed_name_is_never_logged(
    client: TestClient, caplog: pytest.LogCaptureFixture
):
    caplog.set_level(logging.INFO)
    search(client, "xylophone repair")
    assert "xylophone" not in caplog.text


def test_list_has_every_name_of_a_surgery(client: TestClient):
    surgeries = client.get("/api/surgeries").json()
    [hip] = [each for each in surgeries if each["id"] == "hip-replacement"]
    assert (hip["name"], hip["specialty"]) == ("Hip replacement", "Orthopedics")
    assert "THA" in hip["shortForms"]
    assert "total hip arthroplasty" in hip["medicalNames"]


# Ready


def test_approved_guide_makes_a_surgery_ready(client: TestClient, app_session: Session):
    version = publish(app_session, approved_guide, APPROVED)
    answer = search(client, "CTR")
    assert answer["result"] == "ready"
    assert answer["guide"] == {
        "operationName": APPROVED["operation_name"],
        "patientSlug": version.patient_slug,
        "isExample": False,
    }


def test_answer_never_gives_the_address_of_the_review_page(
    client: TestClient, app_session: Session
):
    version = publish(app_session, approved_guide, APPROVED)
    response = client.post("/api/surgeries/search", json={"name": "CTR"})
    assert version.guide.public_id not in response.text


def test_guide_that_a_demo_visitor_made_is_never_ready(
    client: TestClient, app_session: Session
):
    publish(app_session, demo_guide, DEMO)
    assert search(client, "bunionectomy")["result"] == "needs_your_sheet"


def test_demo_edition_of_an_approved_guide_is_not_shown(session: Session):
    approved = publish(session, approved_guide, APPROVED)
    changed = copy_to_draft(session, approved)
    publish_demo(session, changed)
    finished = finished_guides.finished_guide_for(session, APPROVED["surgery_id"])
    assert finished.patient_slug == approved.patient_slug


def test_newest_approved_guide_is_shown(session: Session):
    publish(session, approved_guide, APPROVED)
    newest = publish(session, approved_guide, APPROVED)
    finished = finished_guides.finished_guide_for(session, APPROVED["surgery_id"])
    assert finished.patient_slug == newest.patient_slug


def test_withdrawn_guide_is_not_ready(session: Session):
    withdraw(session, publish(session, approved_guide, APPROVED))
    assert finished_guides.finished_guide_for(session, APPROVED["surgery_id"]) is None


def test_guide_without_a_link_makes_nothing_ready(session: Session):
    publish(session, approved_guide, APPROVED | {"surgery_id": None})
    assert finished_guides.finished_guide_for(session, APPROVED["surgery_id"]) is None


def test_example_guide_that_ships_with_the_app_is_ready(
    session: Session, monkeypatch: pytest.MonkeyPatch
):
    example = publish(session, demo_guide, DEMO)
    examples = {DEMO["surgery_id"]: example.patient_slug}
    monkeypatch.setattr(finished_guides, "EXAMPLE_GUIDES", examples)
    finished = finished_guides.finished_guide_for(session, DEMO["surgery_id"])
    assert (finished.patient_slug, finished.is_example) == (example.patient_slug, True)
