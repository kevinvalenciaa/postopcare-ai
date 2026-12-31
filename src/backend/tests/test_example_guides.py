"""The finished guides that ship with the app."""

import json
import re
from difflib import SequenceMatcher

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core.licences import may_reword
from core.patient_groups import LineGroup, group_of
from core.review.state import review_of
from core.wording import is_word_for_word, straight_quotes
from db.example_addresses import EXAMPLE_ADDRESSES
from db.guides import (
    DEMO_REVIEWER,
    ExampleIsFixed,
    copy_to_draft,
    copy_to_new_guide,
    latest_version,
    publish_demo,
    withdraw_guide,
)
from db.models import ActionLevel, Guide, GuideVersion, Origin, VersionState
from ingestion.example_exporter import example_from
from ingestion.example_guides import EXAMPLES_DIR, add_missing_examples, file_of
from ingestion.source_importer import packet_for
from tests.test_left_out_limits import NOT_MISSED, lines_nobody_misses
from tests.test_reviews_api import ReviewScreen

SURGERY_IDS = list(EXAMPLE_ADDRESSES)
MOST_SHARED_WORDS = 6  # in a row, such as "for at least 4 weeks after surgery"
KNEE = EXAMPLE_ADDRESSES["knee-replacement"]
GALLBLADDER = EXAMPLE_ADDRESSES["keyhole-gallbladder-removal"]

SAMPLE_LIMITS = json.loads((EXAMPLES_DIR / "sample_limits.json").read_text(encoding="utf-8"))
EACH_LIMIT = [
    pytest.param(surgery_id, limit, id=limit["line"])
    for surgery_id, limits in SAMPLE_LIMITS.items()
    for limit in limits
]


@pytest.fixture
def examples(session: Session) -> dict[str, GuideVersion]:
    add_missing_examples(session)
    session.commit()
    return {
        surgery_id: latest_version(session, address)
        for surgery_id, address in EXAMPLE_ADDRESSES.items()
    }


# What they say


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_no_example_has_an_open_problem(examples: dict[str, GuideVersion], surgery_id: str):
    version = examples[surgery_id]
    review = review_of(version, version.signing_date)
    assert [problem.message for problem in review.open_problems] == []


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_deleting_any_limit_of_an_example_is_asked_about(
    examples: dict[str, GuideVersion], session: Session, surgery_id: str
):
    with session.no_autoflush:
        silent = lines_nobody_misses(examples[surgery_id], surgery_id)
    assert set(silent) <= NOT_MISSED.keys()


def test_gallbladder_example_without_its_two_driving_limits_says_so(client: TestClient):
    created = client.post("/api/guides/example-copies", json={"exampleId": GALLBLADDER})
    copy = ReviewScreen(client, created.json()["id"])
    copy.delete("Don’t drive for 48 hours after surgery.")
    copy.delete("Don’t drive until you can brake hard without any pain or discomfort.")
    assert "No line says when patients may drive." in [
        problem["message"] for problem in copy.shown["problems"]
    ]


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_every_topic_of_an_example_is_confirmed(
    examples: dict[str, GuideVersion], surgery_id: str
):
    version = examples[surgery_id]
    assert review_of(version, version.signing_date).is_settled


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_every_decision_in_an_example_still_settles_something(
    examples: dict[str, GuideVersion], surgery_id: str
):
    version = examples[surgery_id]
    assert list(review_of(version, version.signing_date).decisions) == version.decisions


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_ai_check_of_an_example_covers_every_line(client: TestClient, surgery_id: str):
    copy = start_copy(client, EXAMPLE_ADDRESSES[surgery_id])
    assert (copy["aiCheck"]["outcome"], copy["aiCheck"]["changedLines"]) == ("done", 0)


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_warning_about_a_severe_allergy_is_under_911(
    examples: dict[str, GuideVersion], surgery_id: str
):
    [allergy] = [line for line in examples[surgery_id].statements if "allergic" in line.text]
    assert allergy.action_level is ActionLevel.call_911


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_own_line_of_the_reviewer_repeats_no_page_that_may_only_be_quoted(
    examples: dict[str, GuideVersion], surgery_id: str
):
    """It has no credit, and such a page allows whole passages only."""
    rows = [
        _words(row)
        for source in packet_for(surgery_id).sources
        if not may_reword(source.licence)
        for row in source.text.splitlines()
    ]
    own = [line for line in examples[surgery_id].statements if line.origin is Origin.clinician]
    copied = [line.text for line in own if _longest_run(line.text, rows) > MOST_SHARED_WORDS]
    assert copied == []


def _longest_run(text: str, rows: list[list[str]]) -> int:
    words = _words(text)
    shared = (SequenceMatcher(None, words, row, autojunk=False) for row in rows)
    return max((each.find_longest_match().size for each in shared), default=0)


def _words(text: str) -> list[str]:
    return re.findall(r"[\w']+", straight_quotes(text).lower())


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_line_on_how_to_shower_sends_nobody_to_the_shower_too_early(
    examples: dict[str, GuideVersion], surgery_id: str
):
    """Without a first day it stands under "Do" on the day of surgery."""
    from_the_start = [line for line in examples[surgery_id].statements if line.first_day is None]
    assert not [line.text for line in from_the_start if line.text.startswith("Shower")]


@pytest.mark.parametrize("words", ["high-impact sports", "run or jog"])
def test_sport_that_harms_a_new_knee_is_under_avoid(examples: dict[str, GuideVersion], words: str):
    [line] = [line for line in examples["knee-replacement"].statements if words in line.text]
    assert group_of(line) is LineGroup.avoid


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_example_is_marked_as_not_reviewed_by_a_clinician(
    examples: dict[str, GuideVersion], surgery_id: str
):
    version = examples[surgery_id]
    assert (version.state, version.signed_by_name) == (VersionState.demo, DEMO_REVIEWER)


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_example_is_written_to_its_file_unchanged(
    examples: dict[str, GuideVersion], surgery_id: str
):
    written = example_from(examples[surgery_id]).model_dump_json(indent=2) + "\n"
    assert written == file_of(surgery_id).read_text(encoding="utf-8")


# The surgeon's limits in them


@pytest.mark.parametrize("surgery_id, limit", EACH_LIMIT)
def test_sample_limit_is_in_its_example(
    examples: dict[str, GuideVersion], surgery_id: str, limit: dict
):
    assert limit["value"] in limit["line"]
    assert limit["line"] in [line.text for line in examples[surgery_id].statements]


@pytest.mark.parametrize("surgery_id, limit", EACH_LIMIT)
def test_sample_limit_quotes_its_sources_word_for_word(surgery_id: str, limit: dict):
    pages = {source.id: source.text for source in packet_for(surgery_id).sources}
    for passage in [limit, *limit["less_strict"]]:
        assert is_word_for_word(passage["quote"], pages[passage["source"]])


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_every_number_the_reviewer_wrote_has_a_source(
    examples: dict[str, GuideVersion], surgery_id: str
):
    with_a_number = {
        line.text
        for line in examples[surgery_id].statements
        if line.origin is Origin.clinician and re.search(r"\d", line.text)
    }
    assert with_a_number == {limit["line"] for limit in SAMPLE_LIMITS[surgery_id]}


# Where they are


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_example_has_its_fixed_address_in_a_new_database(
    examples: dict[str, GuideVersion], surgery_id: str
):
    version, address = examples[surgery_id], EXAMPLE_ADDRESSES[surgery_id]
    assert (version.guide.public_id, version.patient_slug) == (address, address)


def test_second_start_adds_no_example(session: Session, examples: dict[str, GuideVersion]):
    add_missing_examples(session)
    session.commit()
    assert session.scalar(select(func.count(Guide.id))) == len(examples)


@pytest.mark.parametrize("name", ["lap chole", "inguinal hernia repair", "TKR"])
def test_searching_for_an_example_says_ready(client: TestClient, name: str):
    answer = client.post("/api/surgeries/search", json={"name": name}).json()
    assert answer["result"] == "ready"


def test_patient_can_open_an_example(client: TestClient):
    guide = client.get(f"/api/patient-guides/{KNEE}").json()
    assert (guide["operationName"], guide["isDemo"]) == ("Knee replacement", True)


# Nobody can change them


def start_copy(client: TestClient, address: str) -> dict:
    created = client.post("/api/guides/example-copies", json={"exampleId": address})
    assert created.status_code == 201, created.text
    return client.get(f"/api/guides/{created.json()['id']}/review").json()


def test_no_new_version_of_an_example_can_be_started(client: TestClient):
    before = client.get(f"/api/guides/{KNEE}/review").json()
    refused = client.post(f"/api/guides/{KNEE}/draft")
    assert refused.status_code == 409
    assert client.get(f"/api/guides/{KNEE}/review").json() == before


def test_example_cannot_be_copied_into_a_new_version(examples: dict[str, GuideVersion], session: Session):
    with pytest.raises(ExampleIsFixed):
        copy_to_draft(session, examples["knee-replacement"])


def test_link_of_an_example_cannot_be_closed(examples: dict[str, GuideVersion], session: Session):
    with pytest.raises(ExampleIsFixed):
        withdraw_guide(session, examples["knee-replacement"].guide, withdrawn_by="x")


def test_copy_of_an_example_has_nothing_left_to_settle(client: TestClient):
    copy = start_copy(client, KNEE)
    assert (copy["status"], copy["problems"]) == ("draft", [])
    assert all(step["decisionId"] for step in copy["steps"] if step["lineIds"])


def test_copy_of_an_example_has_an_address_of_its_own(
    examples: dict[str, GuideVersion], session: Session
):
    example = examples["knee-replacement"]
    copy = copy_to_new_guide(session, example)
    publish_demo(session, copy)
    assert copy.guide.public_id != example.guide.public_id
    assert copy.patient_slug != example.patient_slug


def test_only_an_example_can_be_copied(client: TestClient):
    created = client.post("/api/guides/sample").json()
    refused = client.post("/api/guides/example-copies", json={"exampleId": created["id"]})
    assert refused.status_code == 404
