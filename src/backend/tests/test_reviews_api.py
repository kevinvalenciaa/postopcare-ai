"""Settling a draft's problems, changing its lines and approving it."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Callable, Optional

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select
from sqlalchemy.orm import object_session

from core.checks import Kind
from core.licences import (
    OPEN_GOVERNMENT_LICENCE,
    Licence,
    RewordingNotAllowed,
    credit_for_line,
)
from core.review.decisions import suggestion_key
from core.review.line_groups import group_for
from db.guides import publish_demo
from db.models import (
    Choice,
    Guide,
    GuideVersion,
    Origin,
    Statement,
    VersionState,
    get_session,
)
from ingestion.source_importer import load_packets
from tests.fake_openai import FakeModel
from tests.patient_links import draft_guide

BLEEDING_LINE = "Call us right away if there is bleeding around your cuts."
UNCLEAR_REASON = "The office will want to know about hives."
PHONES = {"daytime_phone": "555-0100", "after_hours_phone": "555-0199"}


class ReviewScreen:
    """A guide open in one browser tab. It sends the revision it last saw, as the page does."""

    def __init__(self, client: TestClient, public_id: str) -> None:
        self.client, self.address = client, f"/api/guides/{public_id}"
        self.reload()

    def reload(self) -> None:
        self.shown = self.client.get(f"{self.address}/review").json()

    def send(self, method: str, path: str, body: Optional[dict] = None) -> Response:
        response = self.client.request(
            method,
            f"{self.address}{path}",
            json=body,
            headers={"If-Match": self.shown.get("revision", "")},
        )
        if response.is_success:
            self.shown = response.json()
        return response

    def settle(self, method: str, path: str, body: Optional[dict] = None) -> None:
        response = self.send(method, path, body)
        assert response.status_code == 200, response.text

    def line(self, text: str) -> dict[str, Any]:
        return next(line for line in self.shown["lines"] if line["text"] == text)

    @property
    def texts(self) -> list[str]:
        return [line["text"] for line in self.shown["lines"]]

    def problem(self, kind: Kind) -> dict[str, Any]:
        return next(problem for problem in self.shown["problems"] if problem["kind"] == kind)

    def kinds(self) -> list[str]:
        return [problem["kind"] for problem in self.shown["problems"]]

    def suggestion(self, text: str) -> dict[str, Any]:
        return next(each for each in self.shown["suggestions"] if each["text"] == text)

    def reword(self, old: str, new: str, **fields: Any) -> Response:
        line = self.line(old)
        kept = {key: line[key] for key in ("topic", "actionLevel")}
        return self.send("PUT", "/lines", {"lines": [named(line) | kept | {"text": new} | fields]})

    def write(
        self, text: str, topic: str = "other", action_level: Optional[str] = None
    ) -> Response:
        return self.send("POST", "/lines", written(text, topic, action_level))

    def write_out(self, old: str, text: str, **fields: Any) -> Response:
        line = self.line(old)
        body = {"was": as_shown(line), "text": text, "topic": line["topic"]} | fields
        return self.send("POST", f"/lines/{line['id']}/write-out", body)

    def try_to_delete(self, text: str, **fields: Any) -> Response:
        line = self.line(text)
        return self.send("DELETE", f"/lines/{line['id']}", {"was": as_shown(line)} | fields)

    def delete(self, text: str, **fields: Any) -> None:
        response = self.try_to_delete(text, **fields)
        assert response.status_code == 200, response.text

    def undo(self, edit: Optional[dict[str, Any]] = None) -> None:
        """Undo a change to a line, the first one if the test names none."""
        self.settle("DELETE", *undoing(edit or self.shown["edits"][0]))

    def keep(self, kind: Kind) -> Response:
        return self.send("POST", "/problems/keep", {"key": self.problem(kind)["key"]})

    def approve(self, **choices: Any) -> Response:
        return self.send("POST", "/approval", choices)


def written(
    text: str, topic: str = "other", action_level: Optional[str] = None
) -> dict[str, Optional[str]]:
    return {"text": text, "topic": topic, "actionLevel": action_level}


def as_shown(line: dict[str, Any]) -> dict[str, Any]:
    """What the page showed of a line that a change is for."""
    return {key: line[key] for key in ("text", "topic", "actionLevel", "option")}


def named(line: dict[str, Any]) -> dict[str, Any]:
    return {"id": line["id"], "was": as_shown(line)}


def undoing(edit: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return f"/edits/{edit['id']}", {"before": edit["before"], "after": edit["after"]}


def stored_version(screen: ReviewScreen) -> GuideVersion:
    """The latest version as the database has it. Its session stays open for its lines."""
    public_id = screen.address.rsplit("/", 1)[1]
    versions = select(GuideVersion).join(Guide).where(Guide.public_id == public_id)
    return get_session().scalars(versions.order_by(GuideVersion.number.desc())).first()


def stored_line(screen: ReviewScreen, text: str) -> Statement:
    return next(line for line in stored_version(screen).statements if line.text == text)


def patient_guide(client: TestClient, screen: ReviewScreen) -> dict[str, Any]:
    slug = screen.shown["patientPath"].removeprefix("/h/")
    return client.get(f"/api/patient-guides/{slug}").json()


@pytest.fixture
def sample(client: TestClient) -> ReviewScreen:
    return ReviewScreen(client, client.post("/api/guides/sample").json()["id"])


@pytest.fixture
def settled(sample: ReviewScreen) -> ReviewScreen:
    """The sample with its four problems settled."""
    sample.settle("POST", "/suggestions/add", {"key": sample.suggestion(BLEEDING_LINE)["key"]})
    sample.reword("You may shower after 24 hours.", "You may shower after 2 days.")
    sample.reword("No heavy lifting.", "Don’t lift more than 10 lb for 2 weeks.")
    sample.keep(Kind.no_source)
    assert sample.shown["problems"] == []
    return sample


@pytest.fixture
def approved(settled: ReviewScreen) -> ReviewScreen:
    assert settled.approve().status_code == 200
    return settled


def open_draft(client: TestClient, *lines: dict[str, Any], **fields: Any) -> ReviewScreen:
    """A draft of a surgery without published sources, written straight to the database."""
    content = {"operation_name": "Tonsil removal", "lines": list(lines), **PHONES, **fields}
    with get_session() as session:
        draft = draft_guide(session, content)
        session.commit()
        return ReviewScreen(client, draft.guide.public_id)


# Each way to settle a problem


def test_missing_warning_sign_is_settled_with_the_suggested_line(sample: ReviewScreen):
    [key] = sample.problem(Kind.missing)["suggestionKeys"]
    sample.settle("POST", "/suggestions/add", {"key": key})
    assert BLEEDING_LINE in sample.texts and Kind.missing not in sample.kinds()


def test_missing_warning_sign_is_settled_with_a_written_line(sample: ReviewScreen):
    sample.write("Call us if your cuts bleed through the bandage.", "bleeding", "call_clinic")
    assert Kind.missing not in sample.kinds()


def test_missing_phone_number_is_settled_by_typing_it(client: TestClient):
    screen = open_draft(client, after_hours_phone=None)
    phones = {"daytimePhone": "555-0100", "afterHoursPhone": "555-0111"}
    screen.settle("PUT", "/phones", phones)
    assert screen.shown["afterHoursPhone"] == "555-0111"
    assert "phone_numbers" not in [problem["missing"] for problem in screen.shown["problems"]]


def test_vague_limit_is_settled_with_numbers(sample: ReviewScreen):
    [line] = sample.problem(Kind.vague)["fillIn"]["lines"]
    assert line["parts"] == [
        "Don’t lift more than ",
        {"asksFor": "pounds"},
        " for ",
        {"asksFor": "time"},
        ".",
    ]
    sample.reword("No heavy lifting.", "Don’t lift more than 10 lb for 2 weeks.")
    assert Kind.vague not in sample.kinds()


def test_contradiction_is_settled_by_one_answer_in_both_lines(sample: ReviewScreen):
    fill_in = sample.problem(Kind.contradiction)["fillIn"]
    assert fill_in["choices"] == ["24 hours", "2 days"]
    lines = {line["id"]: line for line in sample.shown["lines"]}
    changed = [
        written("".join(part if isinstance(part, str) else "48 hours" for part in line["parts"]))
        | named(lines[line["lineId"]])
        | {"topic": lines[line["lineId"]]["topic"]}
        for line in fill_in["lines"]
    ]
    sample.settle("PUT", "/lines", {"lines": changed})
    assert "You may shower after 48 hours." in sample.texts
    assert "Keep the cuts dry for 48 hours." in sample.texts
    assert Kind.contradiction not in sample.kinds()


def test_unclear_reason_to_call_is_settled_by_moving_the_line(settled: ReviewScreen):
    settled.settle("POST", "/lines", written(UNCLEAR_REASON))
    assert settled.kinds() == [Kind.warning_level]
    settled.reword(UNCLEAR_REASON, UNCLEAR_REASON, actionLevel="call_clinic")
    assert settled.kinds() == []


def test_unclear_reason_to_call_can_be_kept(settled: ReviewScreen):
    settled.settle("POST", "/lines", written(UNCLEAR_REASON))
    settled.keep(Kind.warning_level)
    assert settled.kinds() == []


def test_blank_is_settled_by_filling_it_in(client: TestClient):
    screen = open_draft(client, {"topic": "follow_up", "text": "See Dr. ____ in 2 weeks."})
    screen.reword("See Dr. ____ in 2 weeks.", "See Dr. Okafor in 2 weeks.")
    assert Kind.blank not in screen.kinds()


def test_blank_is_settled_by_deleting_the_line(client: TestClient):
    screen = open_draft(client, {"topic": "follow_up", "text": "See Dr. ____ in 2 weeks."})
    screen.delete("See Dr. ____ in 2 weeks.")
    assert Kind.blank not in screen.kinds()


TABLE = {"topic": "other", "text": "DO DON'T\nRest Lift a child"}


def test_table_without_its_columns_is_settled_by_editing_the_line(client: TestClient):
    screen = open_draft(client, TABLE)
    assert Kind.mixed_sides in screen.kinds()
    screen.reword(TABLE["text"], "Rest often, and do not lift a child.")
    assert Kind.mixed_sides not in screen.kinds()


def test_table_without_its_columns_is_settled_by_deleting_the_line(client: TestClient):
    screen = open_draft(client, TABLE)
    screen.delete(TABLE["text"], leftOut=["Rest", "Lift a child"])
    assert Kind.mixed_sides not in screen.kinds()


def test_unclear_list_is_settled_as_what_is_ok(client: TestClient):
    screen = open_draft(client, UNCLEAR_LIST)
    choose_reading(screen, "do")
    assert Kind.mixed_sides not in screen.kinds()
    assert group_for_patients(client, screen) == "do"


def test_unclear_list_is_settled_as_donts(client: TestClient):
    screen = open_draft(client, UNCLEAR_LIST)
    choose_reading(screen, "dont")
    assert Kind.mixed_sides not in screen.kinds()
    assert group_for_patients(client, screen) == "avoid"


def test_undo_makes_the_list_unclear_again(client: TestClient):
    screen = open_draft(client, UNCLEAR_LIST)
    choose_reading(screen, "dont")
    screen.undo()
    assert screen.texts == [UNCLEAR_LIST["text"]]
    assert len(screen.problem(Kind.mixed_sides)["readings"]) == 2


def test_unclear_list_with_buttons_offers_them_first(client: TestClient):
    screen = open_draft(client, UNCLEAR_LIST)
    assert screen.problem(Kind.mixed_sides)["message"].endswith(
        "Choose below, or write out what is OK and what isn’t in lines of their own."
    )


def test_unclear_list_without_buttons_has_to_be_written_out(client: TestClient):
    screen = open_draft(client, {"topic": "activity", "text": "At home:\nDriving\nStairs with help"})
    assert "Choose below" not in screen.problem(Kind.mixed_sides)["message"]


UNCLEAR_LIST = {"topic": "activity", "text": "At home:\nDriving\nSwimming"}


def choose_reading(screen: ReviewScreen, side: str) -> None:
    problem = screen.problem(Kind.mixed_sides)
    readings = {each["side"]: each["text"] for each in problem["readings"]}
    line = next(line for line in screen.shown["lines"] if line["id"] == problem["lineIds"][0])
    changed = named(line) | {"topic": line["topic"], "text": readings[side]}
    screen.settle("PUT", "/lines", {"lines": [changed]})


def group_for_patients(client: TestClient, screen: ReviewScreen) -> str:
    draft = stored_version(screen)
    publish_demo(object_session(draft), draft)
    object_session(draft).commit()
    screen.reload()
    [line] = patient_guide(client, screen)["lines"]
    return line["group"]


# Writing out a table

ACTIVITIES = {
    "topic": "activity",
    "text": "Activity\tYes\tNo\nWalking\t✓\t\nStairs\t✓\t\nDriving\t\t✓\nSwimming\t\t✓",
}
WRITTEN_OUT = "You may walk.\nYou may use stairs.\nDo not drive or swim."


def test_table_is_written_out_as_several_lines(client: TestClient):
    screen = open_draft(client, ACTIVITIES)
    assert screen.write_out(ACTIVITIES["text"], WRITTEN_OUT).status_code == 200
    assert screen.texts == WRITTEN_OUT.split("\n")
    assert Kind.mixed_sides not in screen.kinds()


def test_lines_of_a_table_take_its_place(client: TestClient):
    first, last = ({"topic": "other", "text": text} for text in ("Rest often.", "Sleep well."))
    screen = open_draft(client, first, ACTIVITIES, last)
    screen.write_out(ACTIVITIES["text"], WRITTEN_OUT)
    assert screen.texts == ["Rest often.", *WRITTEN_OUT.split("\n"), "Sleep well."]


def test_lines_of_a_table_get_the_topic_chosen_for_them(client: TestClient):
    screen = open_draft(client, ACTIVITIES)
    screen.write_out(ACTIVITIES["text"], WRITTEN_OUT, topic="driving")
    assert {line["topic"] for line in screen.shown["lines"]} == {"driving"}


def test_lines_of_a_table_are_for_the_same_patients(client: TestClient):
    screen = open_draft(client, ACTIVITIES | {"option": "drain"})
    screen.write_out(ACTIVITIES["text"], WRITTEN_OUT)
    assert {line["option"] for line in screen.shown["lines"]} == {"drain"}


def test_line_of_a_table_that_sends_for_help_goes_under_its_group(client: TestClient):
    screen = open_draft(client, ACTIVITIES)
    call = "Call us if you fall."
    screen.write_out(ACTIVITIES["text"], f"{WRITTEN_OUT}\n{call}")
    assert screen.line(call)["actionLevel"] == "call_clinic"


def test_heading_typed_for_a_table_stays_above_its_items(client: TestClient):
    screen = open_draft(client, ACTIVITIES)
    text = "You may walk and use stairs.\nDo not:\nDrive\nSwim"
    screen.write_out(ACTIVITIES["text"], text)
    assert screen.texts == ["You may walk and use stairs.", "Do not:\nDrive\nSwim"]


@pytest.mark.parametrize(
    ("copied", "line"),
    [
        ("Driving\t\t✓", "Driving\t\t✓"),
        ("Walking\t✓\t\nDriving\t\t✓", "Walking\t✓\t\nDriving\t\t✓"),
        ("\tDriving", "(empty)\tDriving"),
    ],
)
def test_rows_copied_from_a_table_are_asked_about(client: TestClient, copied: str, line: str):
    screen = open_draft(client, ACTIVITIES)
    left_out = ["Walking", "Stairs", "Swimming"]
    assert screen.write_out(ACTIVITIES["text"], copied, leftOut=left_out).status_code == 200
    assert screen.texts == [line]
    assert Kind.mixed_sides in screen.kinds()


def test_dont_that_no_list_knows_is_asked_about_when_copied(client: TestClient):
    table = "You may\tDo not\nWalk\tDrive\n\tChew gum\n\tCook"
    screen = open_draft(client, {"topic": "activity", "text": table})
    screen.write_out(table, "Chew gum\nCook\nYou may walk.\nDo not drive.")
    assert Kind.mixed_sides in screen.kinds()


THINGS = {
    "topic": "other",
    "text": "Item\tYes\tNo\nChew gum\t\t✓\nFish oil\t\t✓\nMop floors\t\t✓",
}
BARE_ITEMS = "Chew gum, fish oil, mop floors"


@pytest.mark.parametrize("bare", [BARE_ITEMS, "Fish oil\nChew gum\nMop floors", "Mop floors"])
def test_line_that_only_names_items_of_a_table_is_asked_about(client: TestClient, bare: str):
    screen = open_draft(client, THINGS)
    screen.write_out(THINGS["text"], bare, leftOut=["Chew gum", "Fish oil"])
    assert screen.texts != [THINGS["text"]]
    asked = {id for each in problems_about_sides(screen) for id in each["lineIds"]}
    assert asked == {line["id"] for line in screen.shown["lines"]}


def test_table_edited_into_a_line_that_only_names_its_items_is_asked_about(client: TestClient):
    screen = open_draft(client, THINGS)
    assert screen.reword(THINGS["text"], BARE_ITEMS).status_code == 200
    assert Kind.mixed_sides in screen.kinds()


@pytest.mark.parametrize(("side", "group"), [("do", "do"), ("dont", "avoid")])
def test_items_of_a_table_are_settled_with_a_button(client: TestClient, side: str, group: str):
    screen = open_draft(client, THINGS)
    screen.write_out(THINGS["text"], BARE_ITEMS)
    choose_reading(screen, side)
    assert Kind.mixed_sides not in screen.kinds()
    assert group_for_patients(client, screen) == group


def test_please_in_front_of_the_line_settles_it(client: TestClient):
    screen = open_draft(client, {"topic": "activity", "text": "Item\tYes\tNo\nTake a bath\t✓\t"})
    screen.write_out("Item\tYes\tNo\nTake a bath\t✓\t", "Take a bath.")
    [problem] = problems_about_sides(screen)
    assert "start each part with “Please”" in problem["message"]
    screen.reword("Take a bath.", "Please take a bath.")
    assert Kind.mixed_sides not in screen.kinds()


def test_dont_below_a_row_that_says_ok_is_for_avoid(client: TestClient):
    table = "Activity\tYes\tNo\nWalk\t✓\t\nDrive\t\t✓"
    screen = open_draft(client, {"topic": "activity", "text": table})
    screen.write_out(table, "Walk: OK\nDo not drive.")
    assert screen.texts == ["Walk: OK", "Do not drive."]


@pytest.mark.parametrize("rows", ["Cook: Yes\nWalk: OK\nDrive", "Walk: OK\nCook\nDo not drive."])
def test_item_beside_rows_that_say_ok_is_asked_about(client: TestClient, rows: str):
    table = "Activity\tYes\tNo\nCook\t✓\t\nWalk\t✓\t\nDrive\t\t✓"
    screen = open_draft(client, {"topic": "activity", "text": table})
    screen.write_out(table, rows)
    [problem] = problems_about_sides(screen)
    assert problem["lineIds"] == [line["id"] for line in screen.shown["lines"]]


def test_rows_beside_an_ok_are_settled_by_writing_them_out(client: TestClient):
    table = "Activity\tYes\tNo\nWalk\t✓\t\nDrive\t\t✓"
    screen = open_draft(client, {"topic": "activity", "text": table})
    screen.write_out(table, "Walk: OK\nDrive")
    [problem] = problems_about_sides(screen)
    assert problem["isTable"]
    screen.write_out("Walk: OK\nDrive", "Walk: OK\nDo not drive.")
    assert screen.texts == ["Walk: OK", "Do not drive."]
    assert Kind.mixed_sides not in screen.kinds()


def test_line_with_the_items_of_a_table_cannot_lose_one(client: TestClient):
    screen = open_draft(client, THINGS)
    screen.write_out(THINGS["text"], BARE_ITEMS)
    response = screen.reword(BARE_ITEMS, "Do not chew gum.")
    assert response.json()["itemsInNoLine"] == ["fish oil", "mop floors"]


def test_two_lines_with_the_same_items_are_settled_one_after_the_other(client: TestClient):
    screen = open_draft(client, THINGS)
    screen.write_out(THINGS["text"], BARE_ITEMS)
    screen.write(BARE_ITEMS)
    choose_reading(screen, "dont")
    assert len(problems_about_sides(screen)) == 1
    choose_reading(screen, "dont")
    assert Kind.mixed_sides not in screen.kinds()


def test_guide_can_have_the_same_table_twice(client: TestClient):
    screen = open_draft(client, THINGS, THINGS)
    [problem] = problems_about_sides(screen)
    assert len(problem["lineIds"]) == 2


def test_line_that_was_on_the_sheet_beside_the_table_is_not_asked_about(client: TestClient):
    screen = open_draft(client, THINGS, {"topic": "other", "text": "Chew gum"})
    screen.write_out(THINGS["text"], "Do not chew gum, take fish oil or mop floors.")
    assert THINGS["text"] not in screen.texts
    assert Kind.mixed_sides not in screen.kinds()


MAY_ADD_A_STEP = {
    "topic": "showering",
    "text": "Avoid baths, just take showers.",
    "option": "drain",
}


def test_dont_that_may_add_a_step_can_be_written_out(client: TestClient):
    screen = open_draft(client, MAY_ADD_A_STEP)
    assert screen.problem(Kind.mixed_sides)["isTable"]


def test_dont_that_may_add_a_step_is_settled_by_writing_it_out(client: TestClient):
    screen = open_draft(client, MAY_ADD_A_STEP)
    screen.write_out(MAY_ADD_A_STEP["text"], "Do not take baths.\nYou may take showers.")
    assert Kind.mixed_sides not in screen.kinds()


def test_items_of_a_deleted_table_are_asked_about(client: TestClient):
    screen = open_draft(client, THINGS)
    screen.write(BARE_ITEMS)
    screen.delete(THINGS["text"])
    assert Kind.mixed_sides in screen.kinds()


def problems_about_sides(screen: ReviewScreen) -> list[dict[str, Any]]:
    return [each for each in screen.shown["problems"] if each["kind"] == Kind.mixed_sides]


def test_rows_that_say_from_when_are_lines_with_a_first_day(client: TestClient):
    table = "Activity\tWhen\nWalking\tToday\nDriving\t2 weeks\nSwimming\t6 weeks"
    screen = open_draft(client, {"topic": "activity", "text": table})
    screen.write_out(
        table, "Walking: OK\nDriving: OK after 2 weeks\nSwimming: OK after 6 weeks"
    )
    assert [(line["text"], line["firstDay"]) for line in screen.shown["lines"]] == [
        ("Walking: OK", None),
        ("Driving: OK after 2 weeks", 14),
        ("Swimming: OK after 6 weeks", 42),
    ]


def test_list_indented_with_tabs_is_no_table(client: TestClient):
    screen = open_draft(client, {"topic": "activity", "text": "Do not drive."})
    screen.reword("Do not drive.", "Do not:\n\tDrive\n\tSwim")
    assert Kind.mixed_sides not in screen.kinds()


@pytest.mark.parametrize("way", ["write_out", "reword"])
def test_items_in_no_line_are_asked_about(client: TestClient, way: str):
    screen = open_draft(client, ACTIVITIES)
    response = getattr(screen, way)(ACTIVITIES["text"], "You may walk.")
    assert response.status_code == 409
    assert response.json()["itemsInNoLine"] == ["Stairs", "Driving", "Swimming"]


def test_deleting_a_table_asks_about_its_items(client: TestClient):
    screen = open_draft(client, ACTIVITIES, {"topic": "activity", "text": "You may walk."})
    response = screen.try_to_delete(ACTIVITIES["text"])
    assert response.json()["itemsInNoLine"] == ["Stairs", "Driving", "Swimming"]


def test_nothing_changes_while_items_are_in_no_line(client: TestClient):
    screen = open_draft(client, ACTIVITIES)
    before = screen.shown
    screen.write_out(ACTIVITIES["text"], "You may walk.\nYou may use stairs.")
    screen.reload()
    assert screen.shown == before


def test_items_can_be_left_out(client: TestClient):
    screen = open_draft(client, ACTIVITIES)
    left_out = ["Stairs", "Driving", "Swimming"]
    screen.write_out(ACTIVITIES["text"], "You may walk.", leftOut=left_out)
    assert screen.texts == ["You may walk."]


def test_only_the_items_that_were_shown_can_be_left_out(client: TestClient):
    screen = open_draft(client, ACTIVITIES)
    response = screen.write_out(ACTIVITIES["text"], "You may walk.", leftOut=["Stairs", "Driving"])
    assert response.json()["itemsInNoLine"] == ["Swimming"]


def test_item_in_another_line_is_not_asked_about(client: TestClient):
    screen = open_draft(client, ACTIVITIES, {"topic": "activity", "text": "Do not swim."})
    text = "You may walk and use stairs.\nDo not drive."
    assert screen.write_out(ACTIVITIES["text"], text).status_code == 200


def test_item_in_a_line_for_some_patients_is_asked_about(client: TestClient):
    for_some = {"topic": "activity", "text": "Do not drive or swim.", "option": "drain"}
    screen = open_draft(client, ACTIVITIES, for_some)
    response = screen.write_out(ACTIVITIES["text"], "You may walk and use stairs.")
    assert response.json()["itemsInNoLine"] == ["Driving", "Swimming"]


def test_items_of_an_unclear_list_in_a_row_are_asked_about(client: TestClient):
    text = "Common mistakes: driving; swimming"
    screen = open_draft(client, {"topic": "activity", "text": text})
    assert screen.reword(text, "You may walk.").json()["itemsInNoLine"] == ["driving", "swimming"]


def test_clear_line_is_reworded_without_a_question(client: TestClient):
    text = "Do not:\nDrive\nSwim"
    screen = open_draft(client, {"topic": "activity", "text": text})
    assert screen.reword(text, "Do not drive.").status_code == 200


def test_undo_brings_back_the_table(client: TestClient):
    screen = open_draft(client, ACTIVITIES)
    screen.write_out(ACTIVITIES["text"], WRITTEN_OUT)
    edit = next(edit for edit in screen.shown["edits"] if edit["before"])
    screen.undo(edit)
    assert ACTIVITIES["text"] in screen.texts


OTHER_NUMBER = {"topic": "other", "text": "Call our office at 555-0142."}


def test_other_number_is_settled_by_editing_the_line(client: TestClient):
    screen = open_draft(client, OTHER_NUMBER)
    assert Kind.other_number in screen.kinds()
    screen.reword(OTHER_NUMBER["text"], "Call our office at 555-0100.")
    assert Kind.other_number not in screen.kinds()


def test_other_number_is_settled_by_changing_the_clinics_numbers(client: TestClient):
    screen = open_draft(client, OTHER_NUMBER)
    phones = {"daytimePhone": "(402) 555-0142", "afterHoursPhone": "555-0199"}
    screen.settle("PUT", "/phones", phones)
    assert Kind.other_number not in screen.kinds()


def test_other_number_can_be_kept(client: TestClient):
    screen = open_draft(client, OTHER_NUMBER)
    assert screen.problem(Kind.other_number)["keepAs"] == Choice.as_it_is
    screen.keep(Kind.other_number)
    screen.reword(OTHER_NUMBER["text"], "Call our nurse line at 555-0142.")
    assert Kind.other_number not in screen.kinds()


def test_keeping_a_number_does_not_keep_one_with_another_area_code(client: TestClient):
    screen = open_draft(client, {"topic": "other", "text": "Call our office at (402) 555-0142."})
    screen.keep(Kind.other_number)
    screen.reword("Call our office at (402) 555-0142.", "Call our office at (712) 555-0142.")
    assert Kind.other_number in screen.kinds()


def test_changing_the_clinics_numbers_raises_the_ones_left_in_lines(client: TestClient):
    screen = open_draft(client, {"topic": "other", "text": "Call our office at 555-0100."})
    assert Kind.other_number not in screen.kinds()
    phones = {"daytimePhone": "555-0142", "afterHoursPhone": "555-0199"}
    screen.settle("PUT", "/phones", phones)
    assert Kind.other_number in screen.kinds()


@pytest.mark.parametrize(
    ("kind", "choice"),
    [
        (Kind.missing, Choice.not_needed),
        (Kind.contradiction, Choice.both_right),
        (Kind.vague, Choice.as_it_is),
        (Kind.no_source, Choice.own_rule),
    ],
)
def test_problem_can_be_kept(sample: ReviewScreen, kind: Kind, choice: Choice):
    problem = sample.problem(kind)
    assert problem["keepAs"] == choice
    assert sample.keep(kind).status_code == 200
    assert kind not in sample.kinds()
    [decision] = sample.shown["decisions"]
    assert (decision["choice"], decision["about"]) == (choice, problem["message"])


QUOTED_ONLY = {
    "sources": {
        "page": {
            "publisher": "AHRQ",
            "title": "Lifting",
            "url": "https://www.ahrq.gov/lifting",
            "licence": Licence.ahrq,
            "credit": "AHRQ",
            "text": "Do not lift over 10 pounds for 2 weeks.",
        }
    }
}
REWORDED = {
    "topic": "lifting",
    "text": "Don’t lift more than 10 pounds for 2 weeks.",
    "origin": Origin.source,
    "source": "page",
    "quote": "Do not lift over 10 pounds for 2 weeks.",
}


@pytest.mark.parametrize(
    ("line", "fields", "kind"),
    [
        ({"topic": "other", "text": "Ask Dr. ____ about it."}, {}, Kind.blank),
        (TABLE, {}, Kind.mixed_sides),
        ({"topic": "other", "text": "Rest."}, {"daytime_phone": None}, Kind.missing),
        (REWORDED, QUOTED_ONLY, Kind.source_rights),
        (REWORDED | {"quote": "Lift less than 10 pounds."}, QUOTED_ONLY, Kind.quote),
    ],
    ids=[
        "blank",
        "table without its columns",
        "phone number",
        "wording the terms forbid",
        "quote not on the page",
    ],
)
def test_problem_only_a_change_can_settle(
    client: TestClient, line: dict[str, Any], fields: dict[str, Any], kind: Kind
):
    screen = open_draft(client, line, **fields)
    fixed = [problem for problem in screen.shown["problems"] if problem["keepAs"] is None]
    assert [problem["kind"] for problem in fixed] == [kind]
    refused = screen.send("POST", "/problems/keep", {"key": fixed[0]["key"]})
    assert refused.status_code == 409


def test_deleting_the_only_line_on_a_topic_raises_a_new_problem(sample: ReviewScreen):
    sample.delete("Avoid stairs for 2 days.")
    assert "No line is about how active to be." in [
        problem["message"] for problem in sample.shown["problems"]
    ]


def test_settled_problem_stays_settled_after_another_change(sample: ReviewScreen):
    sample.keep(Kind.vague)
    sample.write("Walk a little every day.", "activity")
    assert Kind.vague not in sample.kinds()


def test_decision_on_a_problem_that_is_gone_is_not_listed(sample: ReviewScreen):
    sample.keep(Kind.vague)
    sample.delete("No heavy lifting.")
    assert sample.shown["decisions"] == []


def test_missing_warning_sign_names_the_group_its_line_belongs_in(sample: ReviewScreen):
    assert sample.problem(Kind.missing)["missingLevel"] == "call_clinic"


# Changes to lines


def test_reworded_line_is_the_clinicians_own(settled: ReviewScreen):
    settled.reword(BLEEDING_LINE, "Call us at once if your cuts bleed.")
    line = stored_line(settled, "Call us at once if your cuts bleed.")
    assert (line.origin, line.quote) == (Origin.clinician, None)


def test_reworded_line_no_longer_shows_a_passage(settled: ReviewScreen):
    settled.reword(BLEEDING_LINE, "Call us at once if your cuts bleed.")
    assert settled.line("Call us at once if your cuts bleed.")["passage"] is None


def test_line_moved_to_another_topic_keeps_its_source(settled: ReviewScreen):
    settled.reword(BLEEDING_LINE, BLEEDING_LINE, topic="wound_care")
    line = stored_line(settled, BLEEDING_LINE)
    assert line.origin is Origin.source and line.source is not None and line.quote


def test_first_wording_brings_the_source_back(sample: ReviewScreen):
    sample.reword("No heavy lifting.", "Don’t lift.")
    sample.reword("Don’t lift.", "No heavy lifting.")
    line = stored_line(sample, "No heavy lifting.")
    assert line.origin is Origin.clinic and line.source is not None
    assert sample.shown["edits"] == []


def test_first_wording_of_a_suggested_line_brings_its_source_back(settled: ReviewScreen):
    added = stored_line(settled, BLEEDING_LINE)
    settled.reword(BLEEDING_LINE, "Call us at once if your cuts bleed.")
    settled.reword("Call us at once if your cuts bleed.", BLEEDING_LINE)
    line = stored_line(settled, BLEEDING_LINE)
    assert (line.origin, line.source_id, line.quote) == (
        Origin.source,
        added.source_id,
        added.quote,
    )


def test_days_come_from_the_new_words(sample: ReviewScreen):
    sample.reword("No heavy lifting.", "Don’t lift more than 10 lb for 2 weeks.")
    line = sample.line("Don’t lift more than 10 lb for 2 weeks.")
    assert (line["firstDay"], line["lastDay"]) == (0, 13)


def test_line_moved_to_medicines_never_ends(sample: ReviewScreen):
    text = "Keep the cuts dry for 2 days."
    sample.reword(text, text, topic="medicines")
    line = sample.line(text)
    assert (line["firstDay"], line["lastDay"]) == (None, None)


def test_new_line_goes_last(sample: ReviewScreen):
    sample.write("Walk a little every day.", "activity")
    assert sample.texts[-1] == "Walk a little every day."


def test_line_changed_twice_keeps_its_first_wording(sample: ReviewScreen):
    sample.reword("No heavy lifting.", "Don’t lift more than 10 lb for 2 weeks.")
    sample.reword("Don’t lift more than 10 lb for 2 weeks.", "Don’t lift for 2 weeks.")
    [edit] = sample.shown["edits"]
    assert edit["before"]["text"] == "No heavy lifting."
    assert edit["after"]["text"] == "Don’t lift for 2 weeks."


def test_deleted_line_is_listed_with_its_wording(sample: ReviewScreen):
    sample.delete("No heavy lifting.")
    [edit] = sample.shown["edits"]
    assert (edit["before"]["text"], edit["after"]) == ("No heavy lifting.", None)


def test_line_added_and_deleted_leaves_no_trace(sample: ReviewScreen):
    sample.write("Walk a little every day.", "activity")
    sample.delete("Walk a little every day.")
    assert sample.shown["edits"] == []


@pytest.mark.parametrize("change", ["reword", "delete", "add"])
def test_undo_puts_the_guide_back(sample: ReviewScreen, change: str):
    before = [{**line, "id": None} for line in sample.shown["lines"]]
    {
        "reword": lambda: sample.reword("No heavy lifting.", "Rest.", topic="other"),
        "delete": lambda: sample.delete("No heavy lifting."),
        "add": lambda: sample.write("Walk a little every day."),
    }[change]()
    sample.undo()
    assert [{**line, "id": None} for line in sample.shown["lines"]] == before
    assert sample.shown["edits"] == []


def test_undone_line_has_its_source_again(sample: ReviewScreen):
    sample.reword("No heavy lifting.", "Rest.")
    sample.undo()
    assert stored_line(sample, "No heavy lifting.").source.title == "The sheet you pasted"


def test_undoing_a_decision_opens_the_problem_again(sample: ReviewScreen):
    sample.keep(Kind.vague)
    sample.settle("DELETE", f"/decisions/{sample.shown['decisions'][0]['id']}")
    assert Kind.vague in sample.kinds()


def test_phone_number_that_is_too_short_is_not_saved(sample: ReviewScreen):
    refused = sample.send("PUT", "/phones", NEW_PHONES | {"daytimePhone": "555-010 ext. 1234"})
    assert refused.status_code == 422
    assert "at least 7 digits" in refused.json()["detail"][0]["msg"]


# The group a line goes in

PASS_OUT = "Call 911 if you pass out or can’t wake up fully."
DRESSING = "Call us right away if the dressing falls off."
QUESTIONS = "Call us with questions."
LISTED_SIGN = "Warning signs: Yellow skin or eyes."
SENDS_FOR_HELP = "Get help if you feel faint."
SENDS_TO_THE_ER = "Have someone drive you to the emergency room if your belly gets hard."
NAMES_AN_EMERGENCY = "A blue foot is a medical emergency."
MAY_SEND_FOR_HELP = "Give us a ring if your bandage gets soaked."
ALLERGIC_REACTION = "Call us if you have an allergic reaction."


@pytest.mark.parametrize(
    ("text", "chosen", "group"),
    [
        (PASS_OUT, None, "call_911"),
        (PASS_OUT, "none", "call_911"),
        (PASS_OUT, "normal", "call_911"),
        (PASS_OUT, "call_clinic", "call_911"),
        (SENDS_TO_THE_ER, None, "call_911"),
        (SENDS_TO_THE_ER, "none", "call_911"),
        (NAMES_AN_EMERGENCY, None, "call_911"),
        (NAMES_AN_EMERGENCY, "none", "none"),
        (MAY_SEND_FOR_HELP, None, "call_clinic"),
        (MAY_SEND_FOR_HELP, "none", "none"),
        (DRESSING, None, "call_clinic"),
        ("Call us for a fever.", "none", "call_clinic"),
        (LISTED_SIGN, None, "call_clinic"),
        (LISTED_SIGN, "none", "call_clinic"),
        (SENDS_FOR_HELP, None, "call_clinic"),
        (SENDS_FOR_HELP, "none", "call_clinic"),
        ("Come back to the hospital if your cut opens.", "normal", "call_clinic"),
        ("Report any numbness.", "none", "call_clinic"),
        ("Call us if you feel faint.", "none", "call_clinic"),
        (ALLERGIC_REACTION, None, "call_clinic"),
        (ALLERGIC_REACTION, "none", "call_clinic"),
        (QUESTIONS, None, "call_clinic"),
        (QUESTIONS, "none", "none"),
        ("Rest.", None, "none"),
        ("Some soreness is fine.", "normal", "normal"),
        ("Your lips look blue.", "call_911", "call_911"),
    ],
)
def test_typed_line_is_never_less_urgent_than_its_words(
    sample: ReviewScreen, text: str, chosen: Optional[str], group: str
):
    sample.write(text, "other", chosen)
    assert sample.line(text)["actionLevel"] == group


@pytest.mark.parametrize("chosen", [None, "none"])
def test_edited_line_moves_up_with_its_words(sample: ReviewScreen, chosen: Optional[str]):
    sample.reword("Eat small meals at first.", PASS_OUT, actionLevel=chosen)
    assert sample.line(PASS_OUT)["actionLevel"] == "call_911"


def test_edit_that_leaves_the_group_alone_follows_the_new_words(sample: ReviewScreen):
    sample.reword("Eat small meals at first.", DRESSING, actionLevel=None)
    assert sample.line(DRESSING)["actionLevel"] == "call_clinic"


@pytest.mark.parametrize("text", [ALLERGIC_REACTION, MAY_SEND_FOR_HELP])
def test_call_that_was_no_warning_moves_up_with_its_new_words(sample: ReviewScreen, text: str):
    sample.write(QUESTIONS, "other", "none")
    sample.reword(QUESTIONS, text, actionLevel=None)
    assert sample.line(text)["actionLevel"] == "call_clinic"


def test_line_that_a_reviewer_moved_to_plain_advice_stays_there(sample: ReviewScreen):
    sample.write(MAY_SEND_FOR_HELP, "other", "none")
    sample.reword(MAY_SEND_FOR_HELP, "Give us a ring if it gets soaked.", actionLevel=None)
    assert sample.line("Give us a ring if it gets soaked.")["actionLevel"] == "none"


def test_edit_that_leaves_the_group_alone_never_lowers_it(sample: ReviewScreen):
    sample.write(PASS_OUT)
    sample.reword(PASS_OUT, "Get help at once if you pass out.", actionLevel=None)
    assert sample.line("Get help at once if you pass out.")["actionLevel"] == "call_911"


def test_edit_that_leaves_the_group_alone_keeps_a_call_that_is_no_warning(sample: ReviewScreen):
    sample.write(QUESTIONS, "other", "none")
    sample.reword(QUESTIONS, "Call us with any questions.", actionLevel=None)
    assert sample.line("Call us with any questions.")["actionLevel"] == "none"


def test_line_cannot_move_to_a_group_below_its_words(sample: ReviewScreen):
    sample.write(PASS_OUT)
    sample.reword(PASS_OUT, PASS_OUT, actionLevel="none")
    assert sample.line(PASS_OUT)["actionLevel"] == "call_911"


def test_undo_cannot_put_a_line_in_a_group_below_its_words(client: TestClient):
    screen = open_draft(client, {"topic": "other", "text": PASS_OUT, "action_level": "none"})
    screen.delete(PASS_OUT)
    screen.undo()
    assert screen.line(PASS_OUT)["actionLevel"] == "call_911"


def test_typed_911_line_is_on_get_help(settled: ReviewScreen, client: TestClient):
    settled.write(PASS_OUT)
    settled.settle("POST", "/approval", {})
    [line] = [each for each in patient_guide(client, settled)["lines"] if each["text"] == PASS_OUT]
    assert line["group"] == "call_911"


@pytest.mark.parametrize("packet", load_packets().values(), ids=lambda packet: packet.name)
def test_no_suggested_line_is_less_urgent_than_its_words(packet):
    for line in packet.suggested_lines:
        assert group_for(line.text, line.action_level) is line.action_level


def group_preview(client: TestClient, text: str, before: Optional[dict] = None) -> dict:
    response = client.post("/api/guides/line-group", json={"text": text, "before": before})
    assert response.status_code == 200, response.text
    return response.json()


def test_group_is_shown_before_saving(client: TestClient):
    preview = group_preview(client, PASS_OUT)
    assert (preview["group"], preview["choices"]) == ("call_911", ["call_911"])


def test_line_that_only_offers_help_can_be_plain_advice(client: TestClient):
    preview = group_preview(client, QUESTIONS)
    assert preview["group"] == "call_clinic"
    assert preview["choices"] == ["call_911", "call_clinic", "none"]


def test_group_shown_for_an_edit_is_the_one_that_is_saved(sample: ReviewScreen):
    before = sample.line("Eat small meals at first.")
    shown = group_preview(
        sample.client, DRESSING, {"text": before["text"], "actionLevel": before["actionLevel"]}
    )
    sample.reword(before["text"], DRESSING, actionLevel=None)
    assert shown["group"] == sample.line(DRESSING)["actionLevel"]


WALK = "Walk every day."


@pytest.mark.parametrize(
    ("old_text", "old_group", "text"),
    [
        (PASS_OUT, "call_911", WALK),
        (DRESSING, "call_clinic", WALK),
        ("Your lips look blue.", "call_911", WALK),
        ("Call 911 if you have chest pain.", "call_911", "Some chest pain is normal."),
    ],
)
def test_line_that_stops_sending_for_help_needs_a_choice(
    sample: ReviewScreen, old_text: str, old_group: str, text: str
):
    sample.write(old_text, "other", old_group)
    refused = sample.reword(old_text, text, actionLevel=None)
    assert refused.status_code == 409
    assert "Choose a group" in refused.json()["detail"]
    assert refused.json()["isGroupMissing"]
    sample.reload()
    assert sample.line(old_text)["actionLevel"] == old_group


@pytest.mark.parametrize(
    ("chosen", "group"), [("none", "call_911"), ("normal", "call_911"), ("call_clinic", "call_clinic")]
)
def test_group_that_the_new_words_rule_out_was_not_chosen_for_them(
    sample: ReviewScreen, chosen: str, group: str
):
    sample.write(PASS_OUT)
    sample.reword(PASS_OUT, DRESSING, actionLevel=chosen)
    assert sample.line(DRESSING)["actionLevel"] == group


@pytest.mark.parametrize("chosen", ["call_911", "call_clinic", "none"])
def test_line_that_stops_sending_for_help_goes_where_the_reviewer_says(
    sample: ReviewScreen, chosen: str
):
    sample.write(PASS_OUT)
    sample.reword(PASS_OUT, WALK, actionLevel=chosen)
    assert sample.line(WALK)["actionLevel"] == chosen


@pytest.mark.parametrize(
    ("old_text", "old_group", "text"),
    [
        (PASS_OUT, "call_911", "Get help at once if you pass out."),
        (PASS_OUT, "call_911", MAY_SEND_FOR_HELP),
        (DRESSING, "call_clinic", LISTED_SIGN),
        ("Your lips look blue.", "call_911", "Your  lips look blue."),
        ("Eat small meals.", "none", WALK),
        ("Some soreness is normal.", "normal", WALK),
    ],
)
def test_choice_is_only_needed_without_a_reason_for_the_group(
    client: TestClient, old_text: str, old_group: str, text: str
):
    before = {"text": old_text, "actionLevel": old_group}
    assert group_preview(client, text, before)["mustChoose"] is False


def test_needed_choice_is_shown_before_saving(client: TestClient):
    preview = group_preview(client, WALK, {"text": PASS_OUT, "actionLevel": "call_911"})
    assert preview["mustChoose"] is True
    assert preview["group"] == "call_911"


def test_new_line_needs_no_choice(client: TestClient):
    assert group_preview(client, WALK)["mustChoose"] is False


# Words that make no line


@pytest.mark.parametrize("text", ["", "   ", "10 – 14"])
def test_line_without_words_is_refused(sample: ReviewScreen, text: str):
    assert sample.write(text).status_code == 422


# Details that may be about a patient


def test_typed_date_is_shown_before_anything_is_saved(sample: ReviewScreen):
    refused = sample.write("Come back on March 3, 2027.", "follow_up")
    assert refused.status_code == 409
    [detail] = refused.json()["patientDetails"]
    assert detail["text"] == "March 3, 2027"
    sample.reload()
    assert "Come back on March 3, 2027." not in sample.texts


def test_confirmed_detail_is_saved(sample: ReviewScreen):
    text = "Come back on March 3, 2027."
    found = sample.write(text, "follow_up").json()["patientDetails"]
    sample.settle("POST", "/lines", written(text, "follow_up") | {"confirmedDetails": found})
    assert text in sample.texts


def test_detail_the_line_already_had_is_not_asked_about_again(client: TestClient):
    text = "This sheet was revised March 2026."
    screen = open_draft(client, {"topic": "other", "text": text})
    assert screen.reword(text, text, topic="pain").status_code == 200


# Suggested lines


def test_nothing_is_added_by_default(sample: ReviewScreen):
    assert {each["answer"] for each in sample.shown["suggestions"]} == {"unanswered"}


def test_added_line_stays_in_the_section(sample: ReviewScreen):
    sample.settle("POST", "/suggestions/add", {"key": sample.suggestion(BLEEDING_LINE)["key"]})
    suggestion = sample.suggestion(BLEEDING_LINE)
    assert suggestion["answer"] == "added"
    assert suggestion["lineId"] == sample.line(BLEEDING_LINE)["id"]


def test_added_line_quotes_the_whole_passage(sample: ReviewScreen):
    suggestion = sample.suggestion(BLEEDING_LINE)
    sample.settle("POST", "/suggestions/add", {"key": suggestion["key"]})
    line = stored_line(sample, BLEEDING_LINE)
    assert (line.origin, line.quote) == (Origin.source, suggestion["passage"]["text"])
    assert line.source.url == suggestion["passage"]["link"]


def test_source_dated_by_its_month_has_no_day(sample: ReviewScreen):
    booklet = sample.suggestion("Get exercise a few times a day. Walking is good.")["passage"]
    assert booklet["lastReviewedOn"] == "2023-11"


def test_every_suggested_line_can_be_added(sample: ReviewScreen):
    for key in [each["key"] for each in sample.shown["suggestions"]]:
        if key in [each["key"] for each in sample.shown["suggestions"]]:
            sample.settle("POST", "/suggestions/add", {"key": key})
    assert {each["answer"] for each in sample.shown["suggestions"]} == {"added"}
    assert sample.kinds().count(Kind.quote) == sample.kinds().count(Kind.source_rights) == 0


def test_skipped_line_stays_out_and_can_come_back(sample: ReviewScreen):
    key = sample.suggestion(BLEEDING_LINE)["key"]
    sample.settle("POST", "/suggestions/skip", {"key": key})
    assert sample.suggestion(BLEEDING_LINE)["answer"] == "skipped"
    assert BLEEDING_LINE not in sample.texts
    sample.settle("POST", "/suggestions/add", {"key": key})
    assert sample.shown["decisions"] == []


def test_line_that_another_one_covers_is_no_longer_offered(sample: ReviewScreen):
    sample.write("Call us if you have bleeding around your cuts.", "bleeding", "call_clinic")
    assert BLEEDING_LINE not in [each["text"] for each in sample.shown["suggestions"]]


def test_draft_older_than_a_source_gets_its_own_copy(sample: ReviewScreen):
    suggestion = sample.suggestion(BLEEDING_LINE)
    page = suggestion["passage"]["link"]
    with get_session() as session:
        draft = session.get_one(GuideVersion, stored_version(sample).id)
        draft.sources = [each for each in draft.sources if each.url != page]
        session.commit()
    sample.settle("POST", "/suggestions/add", {"key": suggestion["key"]})
    assert stored_line(sample, BLEEDING_LINE).source.url == page


def test_surgery_without_a_published_source_has_no_suggestions(client: TestClient):
    assert open_draft(client, {"topic": "other", "text": "Rest."}).shown["suggestions"] == []


@pytest.mark.parametrize("packet", load_packets().values(), ids=lambda packet: packet.name)
def test_no_two_suggested_lines_share_a_key(packet):
    keys = [suggestion_key(line) for line in packet.suggested_lines]
    assert len(keys) == len(set(keys))


# Approval


def test_settled_guide_opens_its_patient_page(settled: ReviewScreen, client: TestClient):
    texts = settled.texts
    settled.settle("POST", "/approval", {})
    assert settled.shown["status"] == "published"
    assert [line["text"] for line in patient_guide(client, settled)["lines"]] == texts


def test_approval_is_signed_as_a_demo(approved: ReviewScreen):
    version = stored_version(approved)
    assert version.state is VersionState.demo and version.approver_id is None
    assert approved.shown["signedByName"] == "Demo reviewer"


def test_open_problem_refuses_approval(settled: ReviewScreen):
    settled.write("Ask Dr. ____ about your medicines.", "medicines")
    refused = settled.approve()
    assert refused.status_code == 409
    assert [problem["kind"] for problem in refused.json()["review"]["problems"]] == [Kind.blank]
    assert stored_version(settled).state is VersionState.draft


def test_table_without_its_columns_refuses_approval(settled: ReviewScreen):
    settled.write(TABLE["text"], "other")
    assert settled.approve().status_code == 409
    settled.delete(TABLE["text"], leftOut=["Rest", "Lift a child"])
    assert settled.approve().status_code == 200


def test_missing_phone_number_refuses_approval(settled: ReviewScreen):
    settled.settle("PUT", "/phones", {"daytimePhone": "", "afterHoursPhone": "555-0199"})
    assert settled.approve().status_code == 409
    assert stored_version(settled).state is VersionState.draft


def test_outdated_page_cannot_approve(settled: ReviewScreen, client: TestClient):
    other_tab = ReviewScreen(client, settled.address.rsplit("/", 1)[1])
    other_tab.write("Walk a little every day.", "activity")
    refused = settled.approve()
    assert refused.status_code == 412
    assert refused.json()["review"] == other_tab.shown
    assert stored_version(settled).state is VersionState.draft


def on_date(monkeypatch: pytest.MonkeyPatch, today: date) -> None:
    class FixedDate(date):
        @classmethod
        def today(cls) -> date:
            return today

    monkeypatch.setattr("api.reviews.date", FixedDate)


def test_page_left_open_past_midnight_can_still_approve(
    settled: ReviewScreen, monkeypatch: pytest.MonkeyPatch
):
    """The source of the bleeding line was due for review on December 20."""
    on_date(monkeypatch, date(2026, 12, 20))
    settled.reload()
    on_date(monkeypatch, date(2026, 12, 21))
    settled.settle("POST", "/approval", {})


EVENING_IN_NEW_YORK = datetime(2026, 12, 26, 1, 30)  # UTC


def test_signing_date_is_the_reviewers_own(
    settled: ReviewScreen, client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr("db.guides.utc_now", lambda: EVENING_IN_NEW_YORK)
    settled.settle("POST", "/approval", {"utcOffsetMinutes": -300})
    assert settled.shown["signedOn"] == "2026-12-25"
    assert patient_guide(client, settled)["signedOn"] == "2026-12-25"


@pytest.mark.parametrize("minutes", [-721, 841])
def test_offset_of_no_time_zone_is_refused(settled: ReviewScreen, minutes: int):
    assert settled.approve(utcOffsetMinutes=minutes).status_code == 422


NEW_PHONES = {"daytimePhone": "402-555-0136", "afterHoursPhone": "402-555-0137"}


def test_new_phone_numbers_are_told_apart_from_those_of_open_links(approved: ReviewScreen):
    approved.settle("POST", "/draft")
    assert approved.shown["openLinksHaveOtherPhones"] is False
    approved.settle("PUT", "/phones", NEW_PHONES)
    assert approved.shown["openLinksHaveOtherPhones"] is True


def test_closed_link_gives_the_new_phone_numbers(approved: ReviewScreen, client: TestClient):
    older = approved.shown["patientPath"].removeprefix("/h/")
    approved.settle("POST", "/draft")
    approved.settle("PUT", "/phones", NEW_PHONES)
    approved.settle("POST", "/approval", {"closeOlderLinks": True})
    closed = client.get(f"/api/patient-guides/{older}").json()
    assert closed == {"status": "withdrawn", "isDemo": True, **NEW_PHONES}


def test_change_without_a_revision_is_refused(sample: ReviewScreen, client: TestClient):
    assert client.post(f"{sample.address}/approval", json={}).status_code == 422


def test_outdated_page_cannot_change_a_line(sample: ReviewScreen, client: TestClient):
    other_tab = ReviewScreen(client, sample.address.rsplit("/", 1)[1])
    other_tab.write("Walk a little every day.", "activity")
    assert sample.reword("No heavy lifting.", "Rest.").status_code == 412


# A change is only for the line that the page showed

STAIRS, SHOWER = "Hold the rail on stairs.", "Shower after 2 days."
WALK = "Walk a little every day."


@pytest.fixture
def two_lines(client: TestClient) -> ReviewScreen:
    return open_draft(
        client, {"topic": "showering", "text": SHOWER}, {"topic": "activity", "text": STAIRS}
    )


def replace_the_last_line(screen: ReviewScreen) -> None:
    old = screen.line(STAIRS)
    screen.delete(STAIRS)
    screen.write(WALK, "activity")
    assert screen.line(WALK)["id"] == old["id"]  # SQLite gives a deleted last id out again


MEANWHILE = {
    "corrected": lambda screen: screen.reword(STAIRS, "Hold the rail on stairs for 2 weeks."),
    "moved to another topic": lambda screen: screen.reword(STAIRS, STAIRS, topic="other"),
    "moved to another group": lambda screen: screen.reword(
        STAIRS, STAIRS, actionLevel="call_clinic"
    ),
    "marked for some": lambda screen: screen.reword(STAIRS, STAIRS, audience="drain"),
    "deleted": lambda screen: screen.delete(STAIRS),
    "replaced by a new line": replace_the_last_line,
}

LATE_CHANGES = {
    "reword": lambda line: (
        "PUT",
        "/lines",
        {"lines": [named(line) | {"text": "Take the elevator.", "topic": line["topic"]}]},
    ),
    "write out": lambda line: (
        "POST",
        f"/lines/{line['id']}/write-out",
        {"was": as_shown(line), "text": "Take the elevator.\nRest.", "topic": line["topic"]},
    ),
    "delete": lambda line: ("DELETE", f"/lines/{line['id']}", {"was": as_shown(line)}),
}


@pytest.mark.parametrize("change", LATE_CHANGES)
@pytest.mark.parametrize("meanwhile", MEANWHILE)
def test_change_to_a_line_that_is_different_now_is_refused_every_time(
    two_lines: ReviewScreen, meanwhile: str, change: str
):
    line = two_lines.line(STAIRS)
    MEANWHILE[meanwhile](two_lines)
    before = two_lines.shown
    late = LATE_CHANGES[change](line)
    assert [two_lines.send(*late).status_code for _ in range(2)] == [412, 412]
    two_lines.reload()
    assert two_lines.shown == before


def test_refused_change_answers_with_the_guide_as_it_is(two_lines: ReviewScreen):
    late = LATE_CHANGES["reword"](two_lines.line(STAIRS))
    replace_the_last_line(two_lines)
    assert two_lines.send(*late).json()["review"] == two_lines.shown


def test_change_to_two_lines_is_refused_if_one_is_different_now(two_lines: ReviewScreen):
    changed = [
        named(line) | {"text": f"{line['text']} Rest.", "topic": line["topic"]}
        for line in two_lines.shown["lines"]
    ]
    MEANWHILE["corrected"](two_lines)
    before = two_lines.texts
    assert two_lines.send("PUT", "/lines", {"lines": changed}).status_code == 412
    two_lines.reload()
    assert two_lines.texts == before


@pytest.mark.parametrize("change", LATE_CHANGES)
def test_change_to_a_line_is_saved_when_only_another_line_is_different(
    two_lines: ReviewScreen, change: str
):
    late = LATE_CHANGES[change](two_lines.line(STAIRS))
    two_lines.reword(SHOWER, "Shower after 3 days.")
    assert two_lines.send(*late).status_code == 200
    assert STAIRS not in two_lines.texts


def undo_and_reword_another(screen: ReviewScreen) -> None:
    [old] = screen.shown["edits"]
    screen.undo(old)
    screen.reword(SHOWER, "Shower after 3 days.")
    assert screen.shown["edits"][0]["id"] == old["id"]


@pytest.mark.parametrize(
    "meanwhile",
    [
        lambda screen: screen.reword(WALK, "Walk twice a day."),
        lambda screen: screen.undo(),
        undo_and_reword_another,
    ],
    ids=["changed again", "undone", "undone, with another change in its place"],
)
def test_undo_of_a_change_that_is_different_now_is_refused_every_time(
    two_lines: ReviewScreen, meanwhile: Callable[[ReviewScreen], object]
):
    two_lines.reword(STAIRS, WALK)
    [edit] = two_lines.shown["edits"]
    meanwhile(two_lines)
    before = two_lines.shown
    late = ("DELETE", *undoing(edit))
    assert [two_lines.send(*late).status_code for _ in range(2)] == [412, 412]
    two_lines.reload()
    assert two_lines.shown == before


def test_change_that_does_not_say_what_the_line_was_is_refused(two_lines: ReviewScreen):
    two_lines.reword(STAIRS, WALK)
    line, [edit] = two_lines.line(WALK), two_lines.shown["edits"]
    words = {"text": "Rest.", "topic": "other"}
    unnamed = [
        ("PUT", "/lines", {"lines": [words | {"id": line["id"]}]}),
        ("POST", f"/lines/{line['id']}/write-out", words),
        ("DELETE", f"/lines/{line['id']}", {}),
        ("DELETE", f"/edits/{edit['id']}", {}),
    ]
    assert [two_lines.send(*change).status_code for change in unnamed] == [422] * 4


def test_published_changes_list_what_was_done(approved: ReviewScreen):
    assert len(approved.shown["edits"]) == 3
    assert [decision["choice"] for decision in approved.shown["decisions"]] == [Choice.own_rule]


def test_decision_that_settles_nothing_is_not_published(sample: ReviewScreen):
    sample.keep(Kind.vague)
    sample.reword("No heavy lifting.", "Don’t lift more than 10 lb for 2 weeks.")
    for kind in (Kind.missing, Kind.contradiction, Kind.no_source):
        sample.keep(kind)
    sample.settle("POST", "/approval", {})
    assert Choice.as_it_is not in [each["choice"] for each in sample.shown["decisions"]]


# Lines for some patients

MEALS = "Eat small meals at first."
DRAIN = "If you have a drain, empty it twice a day."
STITCHES = "Your stitches need to come out at a follow-up visit."


def test_a_line_can_be_marked_for_some_patients(sample: ReviewScreen):
    sample.reword(MEALS, MEALS, audience="drain")
    assert sample.line(MEALS)["option"] == "drain"


def test_a_mark_is_listed_and_can_be_undone(sample: ReviewScreen):
    before = sample.shown["lines"]
    sample.reword(MEALS, MEALS, audience="drain")
    [edit] = sample.shown["edits"]
    assert (edit["before"]["option"], edit["after"]["option"]) == (None, "drain")
    sample.undo(edit)
    assert (sample.shown["lines"], sample.shown["edits"]) == (before, [])


def test_a_mark_set_back_to_everyone_is_no_change(sample: ReviewScreen):
    sample.reword(MEALS, MEALS, audience="drain")
    sample.reword(MEALS, MEALS, audience="everyone")
    assert (sample.line(MEALS)["option"], sample.shown["edits"]) == (None, [])


def test_a_mark_on_a_suggested_line_keeps_its_days_and_source(sample: ReviewScreen):
    company = "Have someone stay with you for the first 24 hours after surgery."
    sample.settle("POST", "/suggestions/add", {"key": sample.suggestion(company)["key"]})
    before = sample.line(company)
    sample.reword(company, company, audience="opioid")
    assert sample.line(company) == before | {"option": "opioid"}


def test_a_line_that_is_only_for_some_leaves_its_topic_open(sample: ReviewScreen):
    [food] = [line["text"] for line in sample.shown["lines"] if line["topic"] == "food"]
    problems = len(sample.shown["problems"])
    sample.reword(food, food, audience="drain")
    assert len(sample.shown["problems"]) == problems + 1


@pytest.mark.parametrize("audience", ["crutches", "", "Everyone"])
def test_a_line_is_only_for_patients_on_the_list(sample: ReviewScreen, audience: str):
    assert sample.reword(MEALS, MEALS, audience=audience).status_code == 422


def test_the_words_of_a_new_line_mark_it(sample: ReviewScreen):
    sample.write(DRAIN)
    assert sample.line(DRAIN)["option"] == "drain"


def test_a_mark_from_the_words_goes_with_them(sample: ReviewScreen):
    sample.write(DRAIN)
    for_others_too = "If you have a drain or a catheter, keep it dry."
    sample.reword(DRAIN, for_others_too)
    assert sample.line(for_others_too)["option"] is None


def test_a_line_set_back_to_everyone_stays_so_after_other_changes(sample: ReviewScreen):
    sample.write(DRAIN)
    sample.reword(DRAIN, DRAIN, audience="everyone")
    reworded = "If you have a drain, empty it every morning."
    sample.reword(DRAIN, reworded)
    assert sample.line(reworded)["option"] is None


def test_a_mark_that_the_reviewer_chose_stays_after_new_words(sample: ReviewScreen):
    sample.reword(MEALS, MEALS, audience="drain")
    sample.reword(MEALS, "Eat small meals.")
    assert sample.line("Eat small meals.")["option"] == "drain"


def test_a_suggested_line_keeps_its_mark_after_new_words(sample: ReviewScreen):
    sample.settle("POST", "/suggestions/add", {"key": sample.suggestion(STITCHES)["key"]})
    reworded = "Your stitches need to come out."
    sample.reword(STITCHES, reworded)
    assert sample.line(reworded)["option"] == "stitches"


@pytest.mark.parametrize(
    ("text", "before", "audience"),
    [
        (DRAIN, None, "drain"),
        (MEALS, None, "everyone"),
        (MEALS, {"text": MEALS, "actionLevel": "none", "option": "drain"}, "drain"),
        (DRAIN, {"text": DRAIN, "actionLevel": "none", "option": None}, "everyone"),
        (MEALS, {"text": DRAIN, "actionLevel": "none", "option": "drain"}, "everyone"),
    ],
)
def test_whom_a_line_is_for_is_shown_before_saving(
    client: TestClient, text: str, before: Optional[dict], audience: str
):
    assert group_preview(client, text, before)["audience"] == audience


def every_change(screen: ReviewScreen) -> list[tuple[str, str, Optional[dict]]]:
    """Each request that could change a version, naming rows it really has."""
    version = stored_version(screen)
    line, edit, decision = version.statements[0], version.edits[0], version.decisions[0]
    was = {
        "text": line.text,
        "topic": line.topic,
        "actionLevel": line.action_level,
        "option": line.option,
    }
    changed = written(line.text, line.topic, line.action_level) | {"id": line.id, "was": was}
    written_out = {"was": was, "text": "Rest.", "topic": line.topic}
    suggestion = {"key": "suggestion:any"}
    return [
        ("PUT", "/phones", NEW_PHONES),
        ("POST", "/lines", written("Rest.")),
        ("PUT", "/lines", {"lines": [changed | {"text": "Rest."}]}),
        ("PUT", "/lines", {"lines": [changed | {"audience": "drain"}]}),
        ("DELETE", f"/lines/{line.id}", {"was": was}),
        ("POST", f"/lines/{line.id}/write-out", written_out),
        ("POST", "/problems/keep", {"key": decision.key}),
        ("POST", "/suggestions/add", suggestion),
        ("POST", "/suggestions/skip", suggestion),
        ("POST", "/left-out/add", {"key": "left_out:any"}),
        ("POST", "/left-out/confirm", {"key": "left_out:any"}),
        ("POST", "/topics/confirm", {"topic": line.topic}),
        ("DELETE", f"/edits/{edit.id}", {"before": None, "after": was}),
        ("DELETE", f"/decisions/{decision.id}", None),
        ("POST", "/ai-check", None),
        ("POST", "/approval", {"closeOlderLinks": True}),
    ]


def test_no_endpoint_changes_a_published_version(approved: ReviewScreen):
    before = approved.shown
    for method, path, body in every_change(approved):
        refused = approved.send(method, path, body)
        assert refused.status_code == 409, f"{method} {path}: {refused.text}"
    approved.reload()
    assert approved.shown == before


def test_every_endpoint_that_changes_a_guide_is_tried_on_a_published_one(
    approved: ReviewScreen, client: TestClient
):
    tried = {(method, re.split(r"\d", path)[0]) for method, path, _ in every_change(approved)}
    paths = client.get("/openapi.json").json()["paths"]
    prefix = "/api/guides/{public_id}"
    offered = {
        (method.upper(), path.removeprefix(prefix).split("{")[0])
        for path, methods in paths.items()
        for method in methods
        if path.startswith(prefix) and method != "get"
    }
    # The first starts another version. The second only answers with a code for a patient's link.
    assert offered - tried == {("POST", "/draft"), ("POST", "/copy/code")}


def test_nothing_creates_an_approved_version(approved: ReviewScreen):
    approved.settle("POST", "/draft")
    approved.write("Walk a little every day.", "activity")
    approved.settle("POST", "/approval", {"closeOlderLinks": True})
    states = [version.state for version in stored_version(approved).guide.versions]
    assert sorted(states) == [VersionState.demo, VersionState.withdrawn]


def test_guide_a_source_forbids_is_not_published(client: TestClient):
    """The checks catch this first. Publishing refuses it on its own, too."""
    screen = open_draft(client, REWORDED, **QUOTED_ONLY)
    with pytest.raises(RewordingNotAllowed), get_session() as session:
        publish_demo(session, session.get_one(GuideVersion, stored_version(screen).id))


def test_line_a_source_forbids_is_not_saved(client: TestClient):
    screen = open_draft(client, REWORDED, **QUOTED_ONLY)
    refused = screen.reword(REWORDED["text"], REWORDED["text"], topic="activity")
    assert refused.status_code == 409 and "terms" in refused.json()["detail"]


# Credits on the patient page


def credits(client: TestClient, screen: ReviewScreen) -> list[str]:
    return patient_guide(client, screen)["credits"]


def test_added_line_is_credited_to_patients(approved: ReviewScreen, client: TestClient):
    line = stored_line(approved, BLEEDING_LINE)
    credit = credit_for_line(line.source, line.text, line.quote)
    assert str(credit) in credits(client, approved)


NHS_WORDS = "You should only do as much as you feel able to in the days after your operation."
QUOTED_LINE = {
    "topic": "activity",
    "text": NHS_WORDS,
    "origin": Origin.source,
    "source": "page",
    "quote": NHS_WORDS,
}
NHS_ADDRESS = "https://www.nhs.uk/tests-and-treatments/having-surgery/recovery/"
REWORDED_NHS_CREDIT = (
    "Contains public sector information licensed under the Open Government Licence v3.0. "
    + OPEN_GOVERNMENT_LICENCE
)


NHS_SOURCES = {
    "page": {
        "publisher": "NHS website",
        "title": "Recovery",
        "url": NHS_ADDRESS,
        "licence": Licence.nhs,
        "credit": "Stored",
        "text": NHS_WORDS,
    }
}


@pytest.fixture
def quoting(client: TestClient) -> ReviewScreen:
    """A draft with one line, in the words of the NHS."""
    return open_draft(client, QUOTED_LINE, sources=NHS_SOURCES)


def as_patients_see_it(client: TestClient, screen: ReviewScreen) -> dict[str, Any]:
    with get_session() as session:
        publish_demo(session, session.get_one(GuideVersion, stored_version(screen).id))
        session.commit()
    screen.reload()
    return patient_guide(client, screen)


def test_changed_quote_no_longer_says_whose_words_it_is(quoting: ReviewScreen, client: TestClient):
    quoting.reword(NHS_WORDS, "Do only what you feel able to.")
    [line] = as_patients_see_it(client, quoting)["lines"]
    assert line["quotedFrom"] is None


def test_changed_quote_is_credited_as_reworded(quoting: ReviewScreen, client: TestClient):
    quoting.reword(NHS_WORDS, "Do only what you feel able to.")
    assert as_patients_see_it(client, quoting)["credits"] == [REWORDED_NHS_CREDIT]


def test_quote_changed_twice_is_credited_as_reworded(quoting: ReviewScreen, client: TestClient):
    quoting.reword(NHS_WORDS, "Do only what you feel able to.")
    quoting.reword("Do only what you feel able to.", "Do what you feel able to.")
    assert as_patients_see_it(client, quoting)["credits"] == [REWORDED_NHS_CREDIT]


def test_line_that_was_already_reworded_keeps_its_credit(client: TestClient):
    screen = open_draft(client, QUOTED_LINE | {"text": "Do what you can."}, sources=NHS_SOURCES)
    screen.reword("Do what you can.", "Do only what you feel able to.")
    assert as_patients_see_it(client, screen)["credits"] == [REWORDED_NHS_CREDIT]


def test_changed_line_keeps_its_credit_in_the_next_version(
    quoting: ReviewScreen, client: TestClient
):
    quoting.reword(NHS_WORDS, "Do only what you feel able to.")
    as_patients_see_it(client, quoting)
    quoting.settle("POST", "/draft")
    quoting.reword("Do only what you feel able to.", "Do what you feel able to.")
    assert as_patients_see_it(client, quoting)["credits"] == [REWORDED_NHS_CREDIT]


def test_every_line_that_one_is_written_out_as_keeps_its_credit(client: TestClient):
    table = QUOTED_LINE | {"text": ACTIVITIES["text"]}
    screen = open_draft(client, table, sources=NHS_SOURCES)
    screen.write_out(ACTIVITIES["text"], WRITTEN_OUT)
    lines = stored_version(screen).statements
    assert [line.source and line.source.url for line in lines] == [NHS_ADDRESS] * len(lines)


def test_deleted_line_takes_its_credit_along(quoting: ReviewScreen, client: TestClient):
    quoting.write("Walk to the mailbox twice a day.")
    quoting.reword(NHS_WORDS, "Do only what you feel able to.")
    quoting.delete("Do only what you feel able to.")
    assert as_patients_see_it(client, quoting)["credits"] == []


def test_changed_quote_is_the_clinicians_own_line(quoting: ReviewScreen):
    quoting.reword(NHS_WORDS, "Do only what you feel able to.")
    line = stored_line(quoting, "Do only what you feel able to.")
    assert (line.origin, line.quote) == (Origin.clinician, None)


def test_changed_quote_of_a_page_that_forbids_it_is_not_credited(client: TestClient):
    words = QUOTED_ONLY["sources"]["page"]["text"]
    screen = open_draft(client, REWORDED | {"text": words, "quote": words}, **QUOTED_ONLY)
    screen.reword(words, "Do not lift over 5 pounds for 2 weeks.")
    assert as_patients_see_it(client, screen)["credits"] == []


# A new version


def test_changing_a_published_guide_starts_a_draft(settled: ReviewScreen):
    texts = settled.texts
    settled.settle("POST", "/approval", {})
    settled.settle("POST", "/draft")
    assert (settled.shown["status"], settled.shown["versionNumber"]) == ("draft", 2)
    assert settled.shown["openVersion"] == 1
    assert (settled.texts, settled.shown["edits"]) == (texts, [])


def test_new_draft_keeps_what_was_settled(approved: ReviewScreen):
    approved.settle("POST", "/draft")
    assert approved.shown["problems"] == []
    assert [each["choice"] for each in approved.shown["decisions"]] == [Choice.own_rule]


def test_starting_a_draft_twice_gives_the_same_one(approved: ReviewScreen):
    approved.settle("POST", "/draft")
    first = approved.shown
    approved.settle("POST", "/draft")
    assert approved.shown == first


def approve_second_version(screen: ReviewScreen, **choices: bool) -> str:
    """The path of the first version's patient page, after a second one is approved."""
    path = screen.shown["patientPath"]
    screen.settle("POST", "/draft")
    screen.write("Walk a little every day.", "activity")
    screen.settle("POST", "/approval", choices)
    return path


def link_status(client: TestClient, path: str) -> str:
    return client.get(f"/api/patient-guides/{path.removeprefix('/h/')}").json()["status"]


def test_older_link_stays_open_by_default(approved: ReviewScreen, client: TestClient):
    assert link_status(client, approve_second_version(approved)) == "open"


def test_older_link_closes_when_asked(approved: ReviewScreen, client: TestClient):
    older = approve_second_version(approved, closeOlderLinks=True)
    assert link_status(client, older) == "withdrawn"
    assert link_status(client, approved.shown["patientPath"]) == "open"


def test_status_follows_the_guide(settled: ReviewScreen):
    status = f"{settled.address}/status"
    assert settled.client.get(status).json() == {"status": "draft"}
    settled.approve()
    assert settled.client.get(status).json() == {"status": "published"}
    settled.settle("POST", "/draft")
    assert settled.client.get(status).json() == {"status": "draft"}


def test_unknown_guide_has_no_status(client: TestClient):
    assert client.get("/api/guides/nothing-here/status").status_code == 404


def test_unknown_guide_is_not_found(client: TestClient):
    assert client.get("/api/guides/nothing-here/review").status_code == 404


# A pasted sheet for a surgery with no published source


def test_pasted_sheet_without_a_published_source_can_be_approved(
    client: TestClient, fake_model: FakeModel
):
    pasted = {"surgery": "Tonsil removal", "sheet": "Drink plenty of water."}
    phones = {"daytimePhone": "555-0100", "afterHoursPhone": "555-0199"}
    screen = ReviewScreen(client, client.post("/api/guides", json=pasted | phones).json()["id"])
    while screen.shown["problems"]:
        key = screen.shown["problems"][0]["key"]
        screen.settle("POST", "/problems/keep", {"key": key})
    assert screen.approve().status_code == 200
