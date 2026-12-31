import re
from typing import Iterator

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy.orm import Session

from core import patient_copies
from core.patient_copies import (
    NO_CHOICES,
    Applies,
    Choices,
    Reader,
    choices_behind,
    code_for,
    every_choice,
    lines_in_copy,
)
from db.guides import copy_to_draft, publish_demo
from db.models import GuideVersion, Option, Statement, Topic, get_session
from tests.fake_openai import FakeModel
from tests.patient_links import (
    GALLBLADDER_GUIDE,
    GALLBLADDER_SHEET,
    PACKETS,
    demo_guide,
    draft_guide,
    withdraw,
)

SLUG = "a1B2c3D4e5F6"
OTHER_SLUG = "f6E5d4C3b2A1"
STITCHES = Choices(applying=frozenset({Option.stitches}), not_applying=frozenset({Option.drain}))
NO_MEDICINES = Choices(
    not_applying=frozenset({Option.blood_thinner, Option.opioid, Option.acetaminophen})
)
FOR_A_HELPER = Choices(reader=Reader.helper)

FOR_EVERYONE = {"topic": "food", "text": "Eat small meals."}
FOR_EACH_OPTION = {
    option: {"topic": "other", "text": f"Line for {option}.", "option": option}
    for option in Option
}
GUIDE_WITH_EVERY_OPTION = GALLBLADDER_SHEET | {"lines": [FOR_EVERYONE, *FOR_EACH_OPTION.values()]}


@pytest.fixture
def session(client: TestClient) -> Iterator[Session]:
    """The app's own database, which `client` has set up."""
    with get_session() as session:
        yield session


@pytest.fixture
def version(session: Session) -> GuideVersion:
    return published(session, GUIDE_WITH_EVERY_OPTION)


def published(session: Session, content: dict) -> GuideVersion:
    version = demo_guide(session, content)
    session.commit()
    return version


def patient_page(client: TestClient, version: GuideVersion, **params: str) -> dict:
    response = client.get(f"/api/patient-guides/{version.patient_slug}", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def copy_of(client: TestClient, version: GuideVersion, **params: str) -> dict:
    response = client.get(copy_address(version), params=params)
    assert response.status_code == 200, response.text
    return response.json()


def copy_address(version: GuideVersion) -> str:
    return f"/api/guides/{version.guide.public_id}/copy"


def sent(choices: Choices) -> dict:
    return {
        "applying": [option for option in Option if option in choices.applying],
        "notApplying": [option for option in Option if option in choices.not_applying],
        "reader": choices.reader,
    }


def ask_for_code(client: TestClient, version: GuideVersion, choices: Choices) -> Response:
    chosen = sent(choices) | {"versionNumber": version.number}
    return client.post(f"{copy_address(version)}/code", json=chosen)


def texts(lines: list[dict]) -> list[str]:
    return [line["text"] for line in lines]


# The code


def test_every_choice_has_its_own_code():
    codes = {code_for(SLUG, choices) for choices in every_choice()}
    assert len(codes) == len(Applies) ** len(Option) * len(Reader)


def test_every_code_leads_back_to_its_choices():
    for choices in every_choice():
        code = code_for(SLUG, choices)
        assert code is None or choices_behind(SLUG, code) == choices


def test_nothing_chosen_needs_no_code():
    assert code_for(SLUG, NO_CHOICES) is None


def test_a_code_is_short_and_says_nothing():
    for choices in every_choice():
        assert re.fullmatch(r"[a-z2-7]{8}", code_for(SLUG, choices) or "aaaaaaaa")


def test_a_code_differs_from_guide_to_guide():
    assert code_for(SLUG, STITCHES) != code_for(OTHER_SLUG, STITCHES)


@pytest.mark.parametrize(
    "code", ["", "x", "stitches", "%00", "ÿ" * 8, code_for(OTHER_SLUG, STITCHES)]
)
def test_any_other_code_stands_for_no_choices(code: str):
    assert choices_behind(SLUG, code) is None


def test_a_code_from_before_an_option_joined_the_list_is_unknown(monkeypatch: pytest.MonkeyPatch):
    before = [option for option in Option if option is not Option.drain]
    monkeypatch.setattr(patient_copies, "Option", before)
    old_code = code_for(SLUG, NO_MEDICINES)
    monkeypatch.undo()

    assert choices_behind(SLUG, old_code) is None


# Which lines a copy has


def test_a_line_is_left_out_only_if_staff_said_that_it_does_not_apply():
    lines = [Statement(text="For everyone", option=None)]
    lines += [Statement(text=option, option=option) for option in Option]
    for choices in every_choice():
        left_out = [line.option for line in lines if line not in lines_in_copy(lines, choices)]
        assert set(left_out) == choices.not_applying, choices


def test_the_patient_link_gives_the_lines_of_its_copy(client: TestClient, version: GuideVersion):
    guide = patient_page(client, version, code=code_for(version.patient_slug, NO_MEDICINES))
    assert texts(guide["lines"]) == [
        FOR_EVERYONE["text"],
        FOR_EACH_OPTION[Option.drain]["text"],
        FOR_EACH_OPTION[Option.stitches]["text"],
    ]


def test_a_line_that_applies_loses_its_condition(client: TestClient, version: GuideVersion):
    guide = patient_page(client, version, code=code_for(version.patient_slug, STITCHES))
    [line] = [line for line in guide["lines"] if line["text"] == "Line for stitches."]
    assert line["condition"] is None


def test_a_line_that_nobody_answered_keeps_its_condition(
    client: TestClient, version: GuideVersion
):
    guide = patient_page(client, version, code=code_for(version.patient_slug, STITCHES))
    [line] = [line for line in guide["lines"] if line["text"] == "Line for opioid."]
    assert line["condition"] == "If you take opioid pain medicine:"


def test_a_line_that_says_whom_it_is_for_gets_no_second_condition(
    client: TestClient, session: Session
):
    text = "Don’t drive while taking opioids."
    line = {"topic": "driving", "text": text, "option": Option.opioid}
    version = published(session, GALLBLADDER_SHEET | {"lines": [line]})
    assert patient_page(client, version)["lines"][0]["condition"] is None


def test_a_helper_reads_the_same_lines(client: TestClient, version: GuideVersion):
    for_a_helper = patient_page(
        client, version, code=code_for(version.patient_slug, FOR_A_HELPER)
    )
    for_the_patient = patient_page(client, version)
    assert (for_a_helper["reader"], for_the_patient["reader"]) == ("helper", "patient")
    assert for_a_helper["lines"] == for_the_patient["lines"]


def test_a_wrong_code_gives_the_same_page_as_no_code(client: TestClient, version: GuideVersion):
    assert patient_page(client, version, code="damaged") == patient_page(client, version)


def test_the_link_of_a_copy_carries_its_code(client: TestClient, version: GuideVersion):
    code = code_for(version.patient_slug, STITCHES)
    guide = patient_page(client, version, code=code)
    assert guide["patientUrl"] == f"http://localhost:3000/h/{version.patient_slug}?c={code}"


def test_a_source_of_no_line_in_the_copy_is_not_credited(client: TestClient, session: Session):
    version = published(session, GALLBLADDER_GUIDE)
    guide = patient_page(client, version, code=code_for(version.patient_slug, NO_MEDICINES))
    assert "acetaminophen" in " ".join(patient_page(client, version)["credits"]).lower()
    assert "acetaminophen" not in " ".join(guide["credits"]).lower()


@pytest.mark.parametrize("surgery", PACKETS)
def test_the_ibuprofen_warning_is_in_every_copy(client: TestClient, session: Session, surgery: str):
    """Its text also warns patients aged 60 or older, and others who take no blood thinner."""
    version = published(session, GALLBLADDER_SHEET | {"packet": surgery})
    guide = patient_page(client, version, code=code_for(version.patient_slug, NO_MEDICINES))
    [warning] = [line for line in guide["lines"] if "are age 60 or older" in line["text"]]
    assert warning["condition"] is None


def test_a_closed_link_stays_closed_with_a_code(client: TestClient, session: Session):
    version = published(session, GUIDE_WITH_EVERY_OPTION)
    withdraw(session, version)
    session.commit()
    code = code_for(version.patient_slug, STITCHES)
    assert patient_page(client, version, code=code)["status"] == "withdrawn"


# What staff see


def test_staff_get_the_guide_that_the_patient_gets(client: TestClient, version: GuideVersion):
    code = code_for(version.patient_slug, STITCHES)
    copy = copy_of(client, version, code=code)
    assert copy["guide"] == patient_page(client, version, code=code)
    assert copy["patientPath"] == f"/h/{version.patient_slug}?c={code}"


def test_the_code_for_a_choice_opens_the_copy_with_that_choice(
    client: TestClient, version: GuideVersion
):
    made = ask_for_code(client, version, STITCHES).json()
    copy = copy_of(client, version, code=made["code"])
    assert (copy["code"], copy["choices"]) == (made["code"], sent(STITCHES))


def test_making_a_code_changes_nothing(client: TestClient, version: GuideVersion):
    review = f"/api/guides/{version.guide.public_id}/review"
    before = client.get(review).json()
    ask_for_code(client, version, STITCHES)
    assert client.get(review).json() == before


def test_an_option_cannot_both_apply_and_not_apply(client: TestClient, version: GuideVersion):
    both = Choices(applying=frozenset({Option.drain}), not_applying=frozenset({Option.drain}))
    assert ask_for_code(client, version, both).status_code == 422


def test_choices_made_for_another_version_get_no_code(
    client: TestClient, session: Session, version: GuideVersion
):
    publish_demo(session, copy_to_draft(session, version))
    session.commit()
    refusal = ask_for_code(client, version, STITCHES)
    assert (refusal.status_code, refusal.json()["isOtherVersion"]) == (409, True)


def test_every_line_for_some_patients_is_listed_whatever_was_chosen(
    client: TestClient, version: GuideVersion
):
    copy = copy_of(client, version, code=code_for(version.patient_slug, NO_MEDICINES))
    assert [line["option"] for line in copy["linesForSome"]] == list(Option)
    assert all(line["condition"] for line in copy["linesForSome"])


def test_staff_learn_that_a_code_is_unknown(client: TestClient, version: GuideVersion):
    copy = copy_of(client, version, code=code_for(OTHER_SLUG, STITCHES))
    assert (copy["isCodeUnknown"], copy["code"]) == (True, None)
    assert copy["guide"] == patient_page(client, version)


def test_no_code_is_not_an_unknown_one(client: TestClient, version: GuideVersion):
    assert copy_of(client, version)["isCodeUnknown"] is False


def test_a_copy_is_of_the_version_that_patients_see(
    client: TestClient, session: Session, version: GuideVersion
):
    copy_to_draft(session, version)
    session.commit()
    assert copy_of(client, version)["guide"]["versionNumber"] == 1


def test_a_code_does_not_count_for_the_next_version(
    client: TestClient, session: Session, version: GuideVersion
):
    code = code_for(version.patient_slug, STITCHES)
    publish_demo(session, copy_to_draft(session, version))
    session.commit()
    copy = copy_of(client, version, code=code)
    assert (copy["guide"]["versionNumber"], copy["isCodeUnknown"]) == (2, True)


@pytest.mark.parametrize("state", ["draft", "withdrawn", "missing"])
def test_only_an_approved_guide_can_be_fitted(client: TestClient, session: Session, state: str):
    version = draft_guide(session, GUIDE_WITH_EVERY_OPTION)
    if state == "withdrawn":
        publish_demo(session, version)
        withdraw(session, version)
    session.commit()
    address = "/api/guides/no-such-guide/copy" if state == "missing" else copy_address(version)
    assert client.get(address).status_code == 404


def test_fitting_and_handing_over_ask_no_model(
    client: TestClient, version: GuideVersion, fake_model: FakeModel
):
    copy_of(client, version)
    code = ask_for_code(client, version, STITCHES).json()["code"]
    copy_of(client, version, code=code)
    patient_page(client, version, code=code)
    assert fake_model.requests == []


# The three questions


def taught(client: TestClient, session: Session, **line: object) -> list[str]:
    """The questions that a guide's only line answers."""
    content = GALLBLADDER_SHEET | {"lines": [{"topic": "other", "text": "Rest today."} | line]}
    answers = copy_of(client, published(session, content))["teachBack"]
    return [question for question, lines in answers.items() if lines]


@pytest.mark.parametrize(
    "line, questions",
    [
        ({"action_level": "call_clinic", "text": "Call us for a fever."}, ["callUs"]),
        ({"action_level": "call_911", "text": "Call 911 for chest pain."}, ["call911"]),
        ({"action_level": "normal", "text": "You may not feel hungry."}, []),
        ({"text": "Don't lift more than 10 lb."}, ["notThisWeek"]),
        ({"text": "Don't swim in week 3.", "first_day": 14}, []),
        ({"text": "You may drive after 2 weeks.", "first_day": 14}, ["notThisWeek"]),
        ({"text": "You may shower after 24 hours.", "first_day": 2}, ["notThisWeek"]),
        ({"text": "Eat small meals."}, []),
        ({"topic": Topic.medicines, "text": "Take it. Don't drive on it."}, ["notThisWeek"]),
        ({"topic": Topic.medicines, "text": "Take it with food."}, []),
    ],
)
def test_each_question_shows_the_lines_that_answer_it(
    client: TestClient, session: Session, line: dict, questions: list[str]
):
    assert taught(client, session, **line) == questions


def test_an_answer_has_only_lines_of_this_copy(client: TestClient, session: Session):
    line = {"topic": "other", "text": "Don't pull on it.", "option": "drain"}
    version = published(session, GALLBLADDER_SHEET | {"lines": [line]})
    no_drain = Choices(not_applying=frozenset({Option.drain}))
    copy = copy_of(client, version, code=code_for(version.patient_slug, no_drain))
    assert copy["teachBack"]["notThisWeek"] == []
