"""The AI check: run once for a new guide, shown as problems, and run again on request."""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from core.ai_check import checker
from core.checks import Kind
from db.models import get_session
from tests.ai_checks import CONTRADICTING, HALF_A_DONT, VAGUE, lines_in, mistake, reply_with
from tests.fake_openai import (
    ANSWERING_MODEL,
    CUT_OFF_REPLY,
    EMPTY_REPLY,
    REFUSAL,
    FakeModel,
    Reply,
)
from tests.test_drafts_api import confirm_all, drafted, settle_all
from tests.test_guides_api import no_key, paste  # noqa: F401  fixture
from tests.test_reviews_api import ReviewScreen, stored_version

SHEET = "Drink water.\nShower on day 3 if the cut is dry.\nCall us if you feel hot or shivery."
DRINK, SHOWER, CALL = 1, 2, 3  # the numbers of its lines
PHONE_LINE = "Questions? Call the office: 402-555-0136"
TORN_DONT = f"Wound care\nDo\n\n{PHONE_LINE}\n\nnot put cream near the wound."


def found(mistakes: dict[int, list[dict[str, Any]]]) -> Reply:
    return Reply(content=reply_with(mistakes))


def opened(client: TestClient, sheet: str = SHEET) -> ReviewScreen:
    created = paste(client, sheet, daytimePhone="402-555-0136", afterHoursPhone="402-555-0137")
    assert created.status_code == 201, created.text
    return ReviewScreen(client, created.json()["id"])


def opened_with(
    client: TestClient, fake_model: FakeModel, line: int, *mistakes: dict[str, Any]
) -> ReviewScreen:
    fake_model.queue_checks(found({line: list(mistakes)}))
    return opened(client)


def found_by_ai(screen: ReviewScreen) -> list[dict[str, Any]]:
    return [problem for problem in screen.shown["problems"] if problem["aiFinding"]]


def check_again(screen: ReviewScreen) -> Response:
    return screen.send("POST", "/ai-check")


# What the model is shown


def test_every_line_is_sent_under_the_heading_patients_see(
    client: TestClient, fake_model: FakeModel
):
    opened(client)
    sent = fake_model.requests[-1]["messages"][-1]["content"]
    assert f"[{CALL}] under “Call us”: Call us if you feel hot or shivery." in sent


def test_pasted_sheet_is_sent_once(client: TestClient, fake_model: FakeModel):
    opened(client)
    sent = fake_model.requests[-1]["messages"][-1]["content"]
    assert sent.count(SHEET) == 1


def test_drafted_line_is_sent_with_its_passage(client: TestClient, fake_model: FakeModel):
    screen = drafted(client)
    sent = fake_model.requests[-1]["messages"][-1]["content"]
    line = next(line for line in stored_version(screen).statements if line.quote)
    assert f"{line.text}\nBasis: <<<\n{line.quote}\n>>>" in sent


def test_line_of_the_clinicians_own_is_sent_without_a_basis(
    client: TestClient, fake_model: FakeModel
):
    screen = opened(client)
    screen.write("Rest a lot.")
    check_again(screen)
    sent = fake_model.requests[-1]["messages"][-1]["content"]
    assert sent.count("Rest a lot.\nBasis: none") == 1


# What becomes a problem


def test_finding_shows_the_line_and_its_basis(client: TestClient, fake_model: FakeModel):
    screen = opened_with(
        client, fake_model, SHOWER, mistake("other_meaning", "on day 3", "if the cut is dry")
    )
    [problem] = found_by_ai(screen)
    assert problem["kind"] == Kind.other_meaning
    assert problem["message"] == "“on day 3” may not mean what your sheet says."
    assert problem["aiFinding"] == {
        "lines": [
            {
                "lineId": screen.line("Shower on day 3 if the cut is dry.")["id"],
                "heading": "Do",
                "words": "on day 3",
            }
        ],
        "basisWords": "if the cut is dry",
        "isFromTheSheet": True,
    }


def test_sheet_is_shown_around_the_words(client: TestClient, fake_model: FakeModel):
    [problem] = found_by_ai(opened(client, TORN_DONT))
    assert problem["passages"][0]["excerpt"] == [
        f"Wound care\nDo\n{PHONE_LINE}\nnot put cream near the wound."
    ]


def test_drafted_line_is_shown_with_its_source(client: TestClient, fake_model: FakeModel):
    lines = stored_version(drafted(client)).statements
    number, line = next((number, line) for number, line in enumerate(lines, 1) if line.quote)
    first_word, first_part = line.text.split()[0], line.quote.split("\n")[0]
    fake_model.queue_checks(found({number: [mistake("left_out", first_word, first_part)]}))
    [problem] = found_by_ai(drafted(client))
    assert problem["message"] == f"“{first_word}” may be only a part of what its source says."
    assert problem["passages"][0]["link"]
    assert problem["aiFinding"]["isFromTheSheet"] is False


def test_half_a_dont_with_a_phone_line_between_is_a_problem(
    client: TestClient, fake_model: FakeModel
):
    screen = opened(client, TORN_DONT)
    [problem] = found_by_ai(screen)
    assert (problem["kind"], problem["lineIds"]) == (
        Kind.left_out_part,
        [screen.line(HALF_A_DONT)["id"]],
    )


def test_contradiction_names_both_lines(client: TestClient, fake_model: FakeModel):
    screen = opened(client, "\n".join(CONTRADICTING))
    [problem] = found_by_ai(screen)
    assert problem["message"] == "“until your visit” and “each morning” may contradict each other."
    assert problem["lineIds"] == [screen.line(text)["id"] for text in CONTRADICTING]


def test_wrong_heading_names_both_headings(client: TestClient, fake_model: FakeModel):
    wrong = mistake("wrong_heading", "hot or shivery", "hot or shivery", belongs_under="Call 911")
    [problem] = found_by_ai(opened_with(client, fake_model, CALL, wrong))
    assert problem["message"] == "“hot or shivery” may belong under “Call 911”, not “Call us”."


@pytest.mark.parametrize(
    ("line", "message"),
    [
        (DRINK, "“water” may not tell patients clearly how much, how long or until when."),
        (CALL, "“hot” may not tell patients clearly when to call."),
    ],
)
def test_vague_line_says_what_patients_cannot_tell(
    client: TestClient, fake_model: FakeModel, line: int, message: str
):
    words = message.split("”")[0].strip("“")
    [problem] = found_by_ai(opened_with(client, fake_model, line, mistake("vague", words)))
    assert problem["message"] == message


@pytest.mark.parametrize(
    "unfounded",
    [
        mistake("vague", "plenty of water"),
        mistake("vague", ""),
        mistake("other_meaning", "water", "juice"),
        mistake("other_meaning", "water"),
        mistake("contradiction", "water", "dry", other_line=9),
        mistake("contradiction", "water", "wet", other_line=SHOWER),
        mistake("contradiction", "Drink", "water", other_line=DRINK),
        mistake("wrong_heading", "water", "water", belongs_under="Avoid"),
        mistake("wrong_heading", "water", "water", belongs_under="Do"),
        mistake("wrong_heading", "water", "water"),
    ],
    ids=lambda unfounded: f"{unfounded['kind']} {unfounded['other_words']}",
)
def test_unfounded_finding_is_dropped(
    client: TestClient, fake_model: FakeModel, unfounded: dict[str, Any]
):
    assert found_by_ai(opened_with(client, fake_model, DRINK, unfounded)) == []


@pytest.mark.parametrize("number", [0, -1, 4])
def test_finding_on_a_line_that_does_not_exist_is_dropped(
    client: TestClient, fake_model: FakeModel, number: int
):
    screen = opened_with(client, fake_model, number, mistake("vague", "water"))
    assert found_by_ai(screen) == []


def test_line_from_the_apps_own_list_is_never_vague(client: TestClient, fake_model: FakeModel):
    own = "Follow the medicine list you were given."
    drafted(client)
    lines = lines_in(fake_model.requests[-1]["messages"][-1]["content"])
    [number] = [number for number, text in lines.items() if text == own]
    fake_model.queue_checks(found({number: [mistake("vague", "medicine list")]}))
    assert found_by_ai(drafted(client)) == []


def test_what_a_rule_has_found_is_not_said_twice(client: TestClient, fake_model: FakeModel):
    fake_model.queue_checks(found({1: [mistake("vague", "heavy")]}))
    screen = opened(client, "No heavy lifting.")
    assert [each["kind"] for each in screen.shown["problems"]].count(Kind.vague) == 1
    assert found_by_ai(screen) == []


def test_finding_beside_what_a_rule_says_about_a_fever_is_kept(
    client: TestClient, fake_model: FakeModel
):
    fake_model.queue_checks(found({1: [mistake("vague", "do not feel right")]}))
    screen = opened(client, "Call us if you have a fever or do not feel right.")
    assert len(found_by_ai(screen)) == 1


# Settling a finding


@pytest.fixture
def vague(client: TestClient, fake_model: FakeModel) -> ReviewScreen:
    return opened(client, f"Drink water.\n{VAGUE}")


def test_finding_is_gone_when_its_line_changes(vague: ReviewScreen):
    vague.reword(VAGUE, "Rest for 2 days.")
    assert found_by_ai(vague) == []


def test_finding_is_gone_when_its_line_moves_to_another_heading(vague: ReviewScreen):
    vague.reword(VAGUE, VAGUE, actionLevel="normal")
    assert found_by_ai(vague) == []


def test_finding_is_back_when_the_change_is_undone(vague: ReviewScreen):
    vague.reword(VAGUE, "Rest for 2 days.")
    vague.settle("DELETE", f"/edits/{vague.shown['edits'][0]['id']}")
    assert len(found_by_ai(vague)) == 1


def test_finding_stays_when_another_line_changes(vague: ReviewScreen):
    vague.reword("Drink water.", "Drink tea.")
    assert len(found_by_ai(vague)) == 1


def test_finding_can_be_kept(vague: ReviewScreen):
    [problem] = found_by_ai(vague)
    vague.settle("POST", "/problems/keep", {"key": problem["key"]})
    assert found_by_ai(vague) == []


def test_kept_finding_stays_settled_after_another_check(vague: ReviewScreen):
    [problem] = found_by_ai(vague)
    vague.settle("POST", "/problems/keep", {"key": problem["key"]})
    assert check_again(vague).status_code == 200
    assert found_by_ai(vague) == []


# Two answers to one check


def test_finding_of_either_answer_is_kept(client: TestClient, fake_model: FakeModel):
    fake_model.queue_answers_to_a_check(
        found({DRINK: [mistake("vague", "water")]}), found({CALL: [mistake("vague", "hot")]})
    )
    words = [each["aiFinding"]["lines"][0]["words"] for each in found_by_ai(opened(client))]
    assert sorted(words) == ["hot", "water"]


def test_one_usable_answer_is_enough(client: TestClient, fake_model: FakeModel):
    usable = found({DRINK: [mistake("vague", "water")]})
    fake_model.queue_answers_to_a_check(Reply(status_code=500), usable)
    screen = opened(client)
    assert (screen.shown["aiCheck"]["outcome"], len(found_by_ai(screen))) == ("done", 1)


def test_missing_answer_is_logged_without_its_text(
    client: TestClient, fake_model: FakeModel, caplog: pytest.LogCaptureFixture
):
    unusable = Reply(content='{"xylophone": 1}')
    fake_model.queue_answers_to_a_check(unusable, found({}))
    opened(client)
    assert "One of the answers about a guide is missing: UnusableReplyError" in caplog.messages
    assert "xylophone" not in caplog.text


# A check that didn't run


@pytest.mark.parametrize(
    "reply",
    [REFUSAL, EMPTY_REPLY, CUT_OFF_REPLY, Reply(content="{}"), Reply(status_code=500)],
)
def test_guide_opens_although_its_check_failed(
    client: TestClient, fake_model: FakeModel, reply: Reply
):
    fake_model.queue_checks(reply)
    assert opened(client).shown["aiCheck"] == {
        "outcome": "failed",
        "changedLines": 3,
        "canRun": True,
    }


def test_guide_opens_although_its_check_is_too_slow(
    client: TestClient, fake_model: FakeModel, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(checker, "TIMEOUT_SECONDS", 0.1)
    fake_model.queue_checks(Reply(seconds=0.5))
    assert opened(client).shown["aiCheck"]["outcome"] == "too_slow"


def test_failed_check_is_not_quoted_in_the_log(
    client: TestClient, fake_model: FakeModel, caplog: pytest.LogCaptureFixture
):
    caplog.set_level(logging.DEBUG)
    fake_model.queue_checks(Reply(content='{"xylophone": 1}'))
    opened(client)
    assert "xylophone" not in caplog.text


def test_sample_is_not_checked_by_itself(client: TestClient, fake_model: FakeModel):
    screen = ReviewScreen(client, client.post("/api/guides/sample").json()["id"])
    assert screen.shown["aiCheck"]["outcome"] is None


def test_page_knows_that_no_check_can_run_without_a_key(
    client: TestClient,
    no_key: None,  # noqa: F811
):
    screen = ReviewScreen(client, client.post("/api/guides/sample").json()["id"])
    assert screen.shown["aiCheck"]["canRun"] is False


def test_guide_without_a_check_can_be_approved(client: TestClient, fake_model: FakeModel):
    fake_model.queue_checks(EMPTY_REPLY)
    screen = drafted(client)
    settle_all(screen)
    confirm_all(screen)
    assert screen.approve().status_code == 200


# Checking again


def test_page_counts_the_lines_that_changed_since_the_check(vague: ReviewScreen):
    vague.reword("Drink water.", "Drink tea.")
    vague.write("Rest a lot.")
    assert vague.shown["aiCheck"]["changedLines"] == 2


def test_second_check_covers_the_changed_lines(vague: ReviewScreen):
    vague.write("Rest a lot.")
    check_again(vague)
    assert vague.shown["aiCheck"] == {"outcome": "done", "changedLines": 0, "canRun": True}


def test_second_check_replaces_what_the_first_one_found(
    vague: ReviewScreen, fake_model: FakeModel
):
    fake_model.queue_checks(found({DRINK: [mistake("vague", "water")]}))
    check_again(vague)
    assert [each["aiFinding"]["lines"][0]["words"] for each in found_by_ai(vague)] == ["water"]


def test_second_check_that_fails_leaves_the_first_one(vague: ReviewScreen, fake_model: FakeModel):
    fake_model.queue_checks(Reply(status_code=429))
    response = check_again(vague)
    assert (response.status_code, response.json()["detail"]) == (
        503,
        "The AI service is busy, or the account is out of credit.",
    )
    vague.reload()
    assert len(found_by_ai(vague)) == 1


def test_check_without_a_key_is_refused(
    vague: ReviewScreen,
    fake_model: FakeModel,
    no_key: None,  # noqa: F811
):
    asked = len(fake_model.requests)
    assert (check_again(vague).status_code, len(fake_model.requests)) == (503, asked)


def test_new_findings_change_the_revision(vague: ReviewScreen, fake_model: FakeModel):
    before = vague.shown["revision"]
    fake_model.queue_checks(found({DRINK: [mistake("vague", "water")]}))
    check_again(vague)
    assert vague.shown["revision"] != before


def reworded_during_a_check(
    screen: ReviewScreen, fake_model: FakeModel, old: str, new: str
) -> tuple[Response, Response]:
    """The answers to a change, and to a check in another tab that began before it."""
    other_tab = ReviewScreen(screen.client, screen.address.rsplit("/", 1)[1])
    slow = Reply(content=reply_with({2: [mistake("vague", "Don’t overdo it")]}), seconds=0.6)
    fake_model.queue_checks(slow)
    asked = len(fake_model.requests)
    with ThreadPoolExecutor() as pool:
        check = pool.submit(check_again, other_tab)
        while len(fake_model.requests) == asked:
            time.sleep(0.01)
        return screen.reword(old, new), check.result()


def test_line_can_be_changed_while_the_model_works(vague: ReviewScreen, fake_model: FakeModel):
    change, check = reworded_during_a_check(vague, fake_model, "Drink water.", "Drink tea.")
    assert (change.status_code, check.status_code) == (200, 200)
    assert [line["text"] for line in check.json()["lines"]] == ["Drink tea.", VAGUE]


def test_finding_on_a_line_that_changed_meanwhile_is_dropped(
    vague: ReviewScreen, fake_model: FakeModel
):
    _, check = reworded_during_a_check(vague, fake_model, VAGUE, "Rest for 2 days.")
    assert [each for each in check.json()["problems"] if each["aiFinding"]] == []


# What the approval keeps


@pytest.fixture
def approved(client: TestClient, fake_model: FakeModel) -> ReviewScreen:
    screen = drafted(client)
    settle_all(screen)
    confirm_all(screen)
    assert screen.approve().status_code == 200
    return screen


def test_approved_version_keeps_the_model_and_the_prompt(approved: ReviewScreen):
    check = stored_version(approved).ai_check
    assert (check["model_version"], check["prompt_version"]) == (
        ANSWERING_MODEL,
        checker.PROMPT_VERSION,
    )


def test_database_refuses_another_check_on_an_approved_version(approved: ReviewScreen):
    version = stored_version(approved)
    with get_session() as session:
        stored = session.get(type(version), version.id)
        stored.ai_check = None
        with pytest.raises(Exception, match="A published version cannot be edited"):
            session.flush()
        session.rollback()


def test_next_draft_starts_with_the_check(approved: ReviewScreen):
    assert approved.send("POST", "/draft").json()["aiCheck"]["outcome"] == "done"
