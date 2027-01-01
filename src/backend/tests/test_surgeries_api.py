"""What the app has for a surgery that someone types."""

import logging
from typing import Any, Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from db import finished_guides
from db.guides import copy_to_draft, publish_demo
from db.models import GuideVersion, get_session
from ingestion.example_guides import shipped_examples
from ingestion.example_updater import update_examples
from tests.patient_links import GALLBLADDER_GUIDE, approved_guide, demo_guide, withdraw

# No other test makes a guide for these, and the whole run shares one database.
APPROVED = {"operation_name": "Carpal tunnel surgery, left", "surgery_id": "carpal-tunnel-release"}
DEMO = {"operation_name": "Bunion surgery", "surgery_id": "bunion-removal"}


def search(client: TestClient, name: str) -> dict[str, Any]:
    response = client.post("/api/surgeries/search", json={"name": name})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def app_session(client: TestClient):
    with get_session() as session:
        yield session


def publish(session: Session, make: Callable, surgery: dict[str, str | None]) -> GuideVersion:
    version = make(session, GALLBLADDER_GUIDE | surgery)
    session.commit()
    return version


@pytest.fixture
def without_examples(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every surgery with sources has an example so far, which would answer for it."""
    monkeypatch.setattr(finished_guides, "EXAMPLE_ADDRESSES", {})


# The answers


@pytest.mark.parametrize("name", ["lap chole", "TKR"])
@pytest.mark.usefixtures("without_examples")
def test_surgery_with_sources_can_be_drafted(client: TestClient, name: str):
    answer = search(client, name)
    assert (answer["result"], answer["guide"]) == ("can_be_drafted", None)
    assert "NHS website" in answer["publishers"]


def test_surgery_without_sources_needs_the_clinics_sheet(client: TestClient):
    answer = search(client, "trigger finger release")
    assert (answer["result"], answer["publishers"]) == ("needs_your_sheet", [])
    assert answer["surgery"]["name"] == "Trigger finger release"


def test_concussion_is_not_an_operation(client: TestClient):
    assert search(client, "concussion") == {"result": "not_an_operation", "name": "Concussion"}


def test_unclear_name_offers_each_surgery_with_its_own_answer(client: TestClient):
    answer = search(client, "hernia repair")
    assert answer["result"] == "ask_which"
    assert [(each["surgery"]["name"], each["result"]) for each in answer["choices"]] == [
        ("Inguinal hernia repair", "ready"),
        ("Umbilical hernia repair", "needs_your_sheet"),
        ("Incisional hernia repair", "needs_your_sheet"),
        ("Hiatal hernia repair", "needs_your_sheet"),
    ]


def test_body_part_offers_each_surgery_on_it(client: TestClient):
    answer = search(client, "hip")
    assert answer["result"] == "ask_which"
    assert [each["surgery"]["name"] for each in answer["choices"]] == [
        "Hip replacement",
        "Hip fracture repair",
    ]


def test_name_that_is_not_listed_is_unknown(client: TestClient):
    assert search(client, "hip resurfacing") == {"result": "unknown"}


@pytest.mark.parametrize("name", ["", "  ", "a" * 201])
def test_unusable_name_is_refused(client: TestClient, name: str):
    assert client.post("/api/surgeries/search", json={"name": name}).status_code == 422


def test_typed_name_is_never_logged(client: TestClient, caplog: pytest.LogCaptureFixture):
    caplog.set_level(logging.INFO)
    search(client, "xylophone repair")
    assert "xylophone" not in caplog.text


def test_list_has_every_name_of_a_surgery(client: TestClient):
    surgeries = client.get("/api/surgeries").json()
    [hip] = [each for each in surgeries if each["id"] == "hip-replacement"]
    assert (hip["name"], hip["specialty"]) == ("Hip replacement", "Orthopedics")
    assert "THA" in hip["shortForms"]
    assert "total hip arthroplasty" in hip["medicalNames"]


# One surgery, with the pages on it


def pages(client: TestClient, surgery_id: str) -> list[dict[str, Any]]:
    response = client.get(f"/api/surgeries/{surgery_id}")
    assert response.status_code == 200, response.text
    return response.json()["pages"]


def test_every_page_is_shown_before_anything_is_made_from_it(client: TestClient):
    recovery, *_ = pages(client, "keyhole-gallbladder-removal")
    del recovery["isOverdue"]  # will change one day
    assert recovery == {
        "title": "Recovering from gallbladder removal",
        "publisher": "NHS website",
        "link": "https://www.nhs.uk/tests-and-treatments/gallbladder-removal/recovery/",
        "licence": "Open Government Licence v3.0, NHS website terms",
        "lastReviewedOn": "2025-07-03",
        "fetchedOn": "2026-12-25",
        "isDraftedFrom": True,
    }


def test_page_past_its_review_date_is_marked(client: TestClient):
    [laparoscopy] = [
        page
        for page in pages(client, "keyhole-gallbladder-removal")
        if page["title"] == "Laparoscopy (keyhole surgery)"
    ]
    assert laparoscopy["isOverdue"] is True


def test_drug_label_is_only_compared_with_and_has_no_page_to_open(client: TestClient):
    not_drafted_from = [
        page for page in pages(client, "knee-replacement") if not page["isDraftedFrom"]
    ]
    assert [page["licence"] for page in not_drafted_from] == ["CC0 1.0, openFDA"] * 2
    assert [page["link"] for page in not_drafted_from] == [None, None]


def test_publishers_are_those_that_a_guide_is_drafted_from(client: TestClient):
    drafted_from = {
        page["publisher"] for page in pages(client, "knee-replacement") if page["isDraftedFrom"]
    }
    assert set(search(client, "TKR")["publishers"]) == drafted_from


def test_surgery_without_sources_has_no_pages(client: TestClient):
    assert pages(client, "carpal-tunnel-release") == []


@pytest.mark.parametrize("surgery_id", ["whipple", "knee_replacement", "search"])
def test_surgery_that_is_not_listed_is_not_found(client: TestClient, surgery_id: str):
    assert client.get(f"/api/surgeries/{surgery_id}").status_code == 404


# Ready


def test_approved_guide_makes_a_surgery_ready(client: TestClient, app_session: Session):
    version = publish(app_session, approved_guide, APPROVED)
    answer = search(client, "CTR")
    assert answer["result"] == "ready"
    assert answer["guide"] == {
        "operationName": APPROVED["operation_name"],
        "patientSlug": version.patient_slug,
        "isExample": False,
        "reviewId": None,
    }


def test_answer_never_gives_the_review_address_of_a_clinics_guide(
    client: TestClient, app_session: Session
):
    version = publish(app_session, approved_guide, APPROVED)
    response = client.post("/api/surgeries/search", json={"name": "CTR"})
    assert version.guide.public_id not in response.text


def test_guide_that_a_demo_visitor_made_is_never_ready(client: TestClient, app_session: Session):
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


def test_example_guide_that_ships_with_the_app_is_ready(client: TestClient):
    answer = search(client, "TKR")
    assert (answer["result"], answer["guide"]) == (
        "ready",
        {
            "operationName": "Knee replacement",
            "patientSlug": "knee-demo",
            "isExample": True,
            "reviewId": "knee-demo",
        },
    )


def test_approved_guide_comes_before_an_example(session: Session):
    knee = {"surgery_id": "knee-replacement"}
    update_examples(session, shipped_examples())
    approved = publish(session, approved_guide, knee)
    finished = finished_guides.finished_guide_for(session, knee["surgery_id"])
    assert (finished.patient_slug, finished.is_example) == (approved.patient_slug, False)
