"""A problem that comes back in another form can be settled again.

"Do not drive" is kept as it is. Once that line is deleted, the same words of the sheet are in no
line, and the reviewer has to say that they aren't needed.
"""

from __future__ import annotations

from typing import Any, Callable

import pytest
from fastapi.testclient import TestClient

from core.checks import Kind, Problem
from core.licences import Licence
from core.review.decisions import keep, kept_as
from db.models import ActionLevel, Choice, GuideVersion, Origin, Statement, Topic
from tests.test_reviews_api import ReviewScreen, open_draft, stored_version

LINE = "Do not drive"
SHEET_WITH_A_LIMIT = "Do not drive for 14 days."
SHEET_WITH_A_TORN_DONT = "Do not:\n• Drive\nPage 1 of 2\n• Swim"


def open_sheet(client: TestClient, sheet: str) -> ReviewScreen:
    pasted = {
        "publisher": "Your clinic",
        "title": "The sheet you pasted",
        "licence": Licence.clinic,
        "credit": "Your clinic",
        "text": sheet,
    }
    return open_draft(client, {"topic": "other", "text": LINE}, sources={"sheet": pasted})


def undo_the_edit(screen: ReviewScreen) -> None:
    screen.settle("DELETE", f"/edits/{screen.shown['edits'][0]['id']}")


def keep_as(screen: ReviewScreen, kind: Kind, choice: Choice) -> None:
    """Press the button on the problem, and look for the choice under "Your changes"."""
    problem = screen.problem(kind)
    assert problem["keepAs"] == choice
    assert screen.keep(kind).status_code == 200
    assert kind not in screen.kinds()
    [decision] = screen.shown["decisions"]
    assert (decision["choice"], decision["about"]) == (choice, problem["message"])


def test_a_kept_line_is_settled_again_once_it_is_deleted(client: TestClient):
    screen = open_sheet(client, SHEET_WITH_A_LIMIT)
    keep_as(screen, Kind.lost_words, Choice.as_it_is)
    screen.delete(LINE)
    keep_as(screen, Kind.lost_words, Choice.not_needed)


def test_words_left_out_are_settled_again_once_their_line_is_back(client: TestClient):
    screen = open_sheet(client, SHEET_WITH_A_LIMIT)
    screen.delete(LINE)
    keep_as(screen, Kind.lost_words, Choice.not_needed)
    undo_the_edit(screen)
    keep_as(screen, Kind.lost_words, Choice.as_it_is)


def test_a_torn_dont_is_settled_again_whenever_its_line_comes_or_goes(client: TestClient):
    screen = open_sheet(client, SHEET_WITH_A_TORN_DONT)
    keep_as(screen, Kind.dropped_dont, Choice.not_needed)
    screen.write("Swim")
    keep_as(screen, Kind.dropped_dont, Choice.as_it_is)
    undo_the_edit(screen)
    keep_as(screen, Kind.dropped_dont, Choice.not_needed)


def test_undoing_the_last_choice_brings_no_older_one_back(client: TestClient):
    screen = open_sheet(client, SHEET_WITH_A_LIMIT)
    keep_as(screen, Kind.lost_words, Choice.as_it_is)
    screen.delete(LINE)
    keep_as(screen, Kind.lost_words, Choice.not_needed)
    screen.settle("DELETE", f"/decisions/{screen.shown['decisions'][0]['id']}")
    undo_the_edit(screen)
    assert Kind.lost_words in screen.kinds()


def test_a_guide_with_a_changed_choice_can_be_approved(client: TestClient):
    screen = open_sheet(client, SHEET_WITH_A_LIMIT)
    keep_as(screen, Kind.lost_words, Choice.as_it_is)
    screen.reword(LINE, "Walk every day")
    for problem in screen.shown["problems"]:
        screen.settle("POST", "/problems/keep", {"key": problem["key"]})
    assert screen.approve().status_code == 200
    choices = {decision.about: decision.choice for decision in stored_version(screen).decisions}
    assert choices["“for 14 days” from your sheet is in no line."] is Choice.not_needed


def with_a_line(kind: Kind) -> Problem:
    line = Statement(
        topic=Topic.other, text="Rest", action_level=ActionLevel.none, origin=Origin.clinic
    )
    return Problem("same key", kind, "A line may be wrong.", needs=(), lines=(line,))


def without_a_line(kind: Kind) -> Problem:
    return Problem("same key", kind, "Something is missing.", needs=(), missing=Topic.other)


@pytest.mark.parametrize("kind", [kind for kind in Kind if kept_as(with_a_line(kind))])
@pytest.mark.parametrize(
    ("first", "then"), [(with_a_line, without_a_line), (without_a_line, with_a_line)]
)
def test_the_last_choice_counts_for_every_kind(
    kind: Kind, first: Callable[[Kind], Any], then: Callable[[Kind], Any]
):
    draft = GuideVersion()
    keep(draft, first(kind))
    keep(draft, then(kind))
    [decision] = draft.decisions
    assert (decision.choice, decision.about) == (kept_as(then(kind)), then(kind).message)
