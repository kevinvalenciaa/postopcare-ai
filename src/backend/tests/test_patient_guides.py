from datetime import date
from typing import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from api.patient_guides import CONDITION_OF_OPTION, SECTION_OF_TOPIC
from core.licences import OPEN_GOVERNMENT_LICENCE, Licence
from db.models import GuideVersion, Option, Topic, get_session
from tests.patient_links import (
    GALLBLADDER_GUIDE,
    GALLBLADDER_SHEET,
    approved_guide,
    demo_guide,
    draft_guide,
    offered_lines,
    withdraw,
)


@pytest.fixture
def session(client: TestClient) -> Iterator[Session]:
    """The app's own database, which `client` has set up."""
    with get_session() as session:
        yield session


def open_link(client: TestClient, session: Session, version: GuideVersion) -> dict:
    session.commit()
    response = client.get(f"/api/patient-guides/{version.patient_slug}")
    assert response.status_code == 200, response.text
    return response.json()


def only_line(client: TestClient, session: Session, **line: object) -> dict:
    """The one line of a guide, as the patient page gets it."""
    content = GALLBLADDER_SHEET | {"lines": [{"topic": "other", "text": "Rest today."} | line]}
    return open_link(client, session, demo_guide(session, content))["lines"][0]


# Which links open


def test_demo_link_opens_and_says_it_is_a_demo(client: TestClient, session: Session):
    guide = open_link(client, session, demo_guide(session, GALLBLADDER_GUIDE))
    assert (guide["status"], guide["isDemo"]) == ("open", True)


def test_approved_link_opens_and_is_not_a_demo(client: TestClient, session: Session):
    guide = open_link(client, session, approved_guide(session, GALLBLADDER_GUIDE))
    assert (guide["status"], guide["isDemo"]) == ("open", False)


@pytest.mark.parametrize("publish, was_demo", [(demo_guide, True), (approved_guide, False)])
def test_withdrawn_link_returns_only_the_phone_numbers(
    client: TestClient, session: Session, publish, was_demo: bool
):
    version = publish(session, GALLBLADDER_GUIDE)
    withdraw(session, version)

    assert open_link(client, session, version) == {
        "status": "withdrawn",
        "isDemo": was_demo,
        "daytimePhone": "555-0100",
        "afterHoursPhone": "555-0199",
    }


@pytest.mark.parametrize("guessed_link", ["None", "null", "no-such-link"])
def test_draft_does_not_open(client: TestClient, session: Session, guessed_link: str):
    draft_guide(session, GALLBLADDER_GUIDE)
    session.commit()
    assert client.get(f"/api/patient-guides/{guessed_link}").status_code == 404


# Lines


def test_lines_keep_their_stored_text_and_order(client: TestClient, session: Session):
    guide = open_link(client, session, demo_guide(session, GALLBLADDER_GUIDE))
    assert [line["text"] for line in guide["lines"]] == [
        *(line["text"] for line in GALLBLADDER_GUIDE["lines"]),
        *(line.text for line in offered_lines(GALLBLADDER_GUIDE)),
    ]


@pytest.mark.parametrize(
    "text, is_timed_in_hours",
    [("You may shower after 24 hours.", True), ("Keep the cuts dry for 2 days.", False)],
)
def test_line_says_whether_its_time_is_in_hours(
    client: TestClient, session: Session, text: str, is_timed_in_hours: bool
):
    assert only_line(client, session, text=text)["isTimedInHours"] is is_timed_in_hours


@pytest.mark.parametrize("level", ["call_911", "call_clinic", "normal"])
def test_line_with_an_action_level_is_grouped_by_it(
    client: TestClient, session: Session, level: str
):
    line = only_line(client, session, action_level=level, text="Don't wait.")
    assert line["group"] == level


@pytest.mark.parametrize(
    "text, group",
    [
        ("Eat small meals.", "do"),
        ("Don't lift more than 10 lb.", "avoid"),
        ("LIFTING: Nothing over 10 lb", "avoid"),
    ],
)
def test_line_without_an_action_level_is_grouped_by_its_wording(
    client: TestClient, session: Session, text: str, group: str
):
    assert only_line(client, session, text=text)["group"] == group


@pytest.mark.parametrize("text", ["May cause stomach bleeding.", "Don't take more than 6 a day."])
def test_medicines_line_has_its_own_group_whatever_its_wording(
    client: TestClient, session: Session, text: str
):
    assert only_line(client, session, topic="medicines", text=text)["group"] == "medicines"


@pytest.mark.parametrize("level", ["call_911", "call_clinic", "normal"])
def test_medicines_line_with_an_action_level_is_grouped_by_the_level(
    client: TestClient, session: Session, level: str
):
    assert only_line(client, session, topic="medicines", action_level=level)["group"] == level


@pytest.mark.parametrize("level", ["call_911", "call_clinic"])
def test_warning_goes_in_the_warning_section_whatever_its_topic(
    client: TestClient, session: Session, level: str
):
    line = only_line(client, session, topic="food", action_level=level)
    assert line["section"] == "warning_signs"


@pytest.mark.parametrize("level", ["normal", "none"])
def test_other_line_goes_in_the_section_of_its_topic(
    client: TestClient, session: Session, level: str
):
    assert only_line(client, session, topic="food", action_level=level)["section"] == "food"


@pytest.mark.parametrize("topic", Topic)
def test_every_topic_has_a_section(topic: Topic):
    assert topic in SECTION_OF_TOPIC


@pytest.mark.parametrize("option", Option)
def test_every_option_has_a_condition_to_show(option: Option):
    assert CONDITION_OF_OPTION[option].endswith(":")


def test_line_for_some_patients_carries_its_condition(client: TestClient, session: Session):
    line = only_line(client, session, option="stitches")
    assert line["condition"] == "If you have stitches to remove:"


def test_line_for_every_patient_has_no_condition(client: TestClient, session: Session):
    assert only_line(client, session)["condition"] is None


@pytest.mark.parametrize(
    "text, introduction", [("Do not: drive", "Do not:"), ("Walk every day.", None)]
)
def test_line_says_what_introduces_it(
    client: TestClient, session: Session, text: str, introduction: str | None
):
    assert only_line(client, session, text=text)["introduction"] == introduction


# Whose words a line is


NHS_WORDS = "You should only do as much as you feel able to in the days after your operation."
NHS_PAGE = "https://www.nhs.uk/tests-and-treatments/having-surgery/recovery/"


def line_from_the_nhs(client: TestClient, session: Session, text: str) -> dict:
    page = {"publisher": "NHS website", "licence": Licence.nhs, "url": NHS_PAGE, "text": NHS_WORDS}
    content = guide_quoting(page, topic="activity", text=text, quote=NHS_WORDS)
    return open_link(client, session, demo_guide(session, content))["lines"][0]


def test_line_in_the_words_of_the_nhs_says_so(client: TestClient, session: Session):
    line = line_from_the_nhs(client, session, NHS_WORDS)
    assert line["quotedFrom"] == {
        "text": "Information from the NHS website",
        "link": NHS_PAGE,
        "hint": "(a UK page)",
    }


def test_reworded_line_does_not_say_where_it_is_from(client: TestClient, session: Session):
    line = line_from_the_nhs(client, session, "Do only as much as you feel able to.")
    assert line["quotedFrom"] is None


# Who made it


REWORDED_NHS_CREDIT = (
    "Contains public sector information licensed under the Open Government Licence v3.0. "
    + OPEN_GOVERNMENT_LICENCE
)


def test_each_credit_shows_once_in_the_order_of_the_lines(client: TestClient, session: Session):
    nhs = {"publisher": "NHS website", "title": "Page", "licence": Licence.nhs, "credit": "Stored"}
    content = GALLBLADDER_SHEET | {
        "sources": GALLBLADDER_SHEET["sources"] | {"nhs": nhs},
        "lines": [
            {"topic": "other", "text": "Rest today.", "source": source}
            for source in ["sheet", "nhs", "nhs", "sheet"]
        ],
    }
    guide = open_link(client, session, demo_guide(session, content))
    assert guide["credits"] == ["Your clinic", REWORDED_NHS_CREDIT]


def test_source_that_no_line_quotes_is_not_credited(client: TestClient, session: Session):
    content = GALLBLADDER_SHEET | {"lines": [{"topic": "other", "text": "Rest today."}]}
    assert open_link(client, session, demo_guide(session, content))["credits"] == []


def guide_quoting(source: dict, **line: object) -> dict:
    """A guide with one line, which quotes one source."""
    page = {"publisher": "Publisher", "title": "Page", "credit": "Stored credit"} | source
    quoting = {"topic": "medicines", "text": "Take one.", "source": "page"} | line
    return GALLBLADDER_SHEET | {"sources": {"page": page}, "lines": [quoting]}


UNDATED_LABEL = {
    "licence": Licence.openfda,
    "text": "Active ingredient (in each caplet) Ibuprofen 200 mg\nStomach bleeding warning",
}
GUIDES_THAT_CANNOT_BE_CREDITED = {
    "reworded drug label": guide_quoting({"licence": Licence.openfda}),
    "unknown licence": guide_quoting({"licence": "All rights reserved"}),
    "drug label with no date": guide_quoting(
        UNDATED_LABEL,
        text="Ibuprofen 200 mg caplets: “Stomach bleeding warning”",
        quote="Stomach bleeding warning",
    ),
}


@pytest.fixture
def published_before_wording_was_checked(monkeypatch: pytest.MonkeyPatch) -> None:
    """Publishing refuses these guides now, but an older database may hold one."""
    monkeypatch.setattr("db.guides.require_allowed_wording", lambda statement: None)


@pytest.mark.parametrize(
    "content", GUIDES_THAT_CANNOT_BE_CREDITED.values(), ids=GUIDES_THAT_CANNOT_BE_CREDITED
)
def test_guide_opens_with_the_stored_credit_when_a_line_cannot_be_credited(
    client: TestClient,
    session: Session,
    published_before_wording_was_checked: None,
    content: dict,
):
    guide = open_link(client, session, demo_guide(session, content))
    assert guide["credits"] == ["Stored credit"]


def test_line_that_cannot_be_credited_is_logged(
    client: TestClient,
    session: Session,
    published_before_wording_was_checked: None,
    caplog: pytest.LogCaptureFixture,
):
    version = demo_guide(session, GUIDES_THAT_CANNOT_BE_CREDITED["unknown licence"])
    open_link(client, session, version)
    [record] = [record for record in caplog.records if record.name == "api.patient_guides"]
    assert (record.levelname, record.args) == ("ERROR", (version.statements[0].id,))


def test_approved_guide_names_who_signed_it(client: TestClient, session: Session):
    version = approved_guide(session, GALLBLADDER_GUIDE)
    guide = open_link(client, session, version)
    assert (guide["signedByName"], guide["signedByRole"]) == ("Dr. Ada Okafor", "Surgeon")
    assert date.fromisoformat(guide["signedOn"]) == version.signed_at.date()


def test_qr_code_is_an_image_of_the_patient_page_address(client: TestClient, session: Session):
    version = demo_guide(session, GALLBLADDER_GUIDE)
    guide = open_link(client, session, version)
    assert guide["patientUrl"] == f"http://localhost:3000/h/{version.patient_slug}"
    assert guide["qrCode"].startswith("data:image/png;base64,")
