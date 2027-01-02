"""The rules run once for each state of a guide, and nothing they found is shown for another."""

from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import fields, is_dataclass
from datetime import date, timedelta
from random import Random
from typing import Any, Callable, Iterator, Optional

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy.orm import Session

from core.checks import Findings, Kind, Note, NoteKind, Problem
from core.checks.rules import check_guide as run_the_rules
from core.licences import Licence
from core.review import state
from core.review.changes import WrittenLine, change_line
from core.review.kept_checks import MOST_KEPT, GuideAsRead, KeptChecks, RowPlace
from db.guides import columns_of, copy_to_draft, publish_demo
from db.models import GuideVersion, Topic
from ingestion.source_importer import PacketSource, SuggestedLine, load_packets, packet_for
from tests.fake_openai import FakeModel
from tests.patient_links import draft_guide
from tests.random_reviews import click_somewhere
from tests.test_drafts_api import drafted
from tests.test_reviews_api import (  # noqa: F401  fixtures
    PHONES,
    ReviewScreen,
    approved,
    sample,
    settled,
)

TODAY = date(2026, 12, 31)
PAGE = {
    "publisher": "MedlinePlus",
    "title": "Tonsillectomy",
    "url": "https://medlineplus.gov/tonsillitis.html",
    "licence": Licence.medlineplus,
    "credit": "Stored credit",
    "text": "Rest at home.",
}
CONTENT = {
    "operation_name": "Tonsil removal",
    **PHONES,
    "sources": {"page": PAGE},
    "lines": [
        {"topic": "activity", "text": "Rest.", "source": "page", "quote": "Rest at home."},
        {"topic": "food", "text": "Drink water."},
    ],
}


class CountedRules:
    """Rules that have something to say about every line."""

    def __init__(self) -> None:
        self.runs = 0

    def __call__(self, version: GuideVersion, *_: Any) -> Findings:
        self.runs += 1
        lines = tuple(version.statements)
        problem = Problem(key="all", kind=Kind.vague, message="Vague.", needs=(), lines=lines)
        return Findings((problem,), (Note(NoteKind.reading_level, "Easy.", lines),))


@pytest.fixture
def rules() -> CountedRules:
    return CountedRules()


@pytest.fixture
def kept(rules: CountedRules) -> KeptChecks:
    return KeptChecks(rules, most=2)


@pytest.fixture
def version(session: Session) -> GuideVersion:
    """The second version of a guide. A line was changed in each."""
    first = draft_guide(session, CONTENT)
    reword(session, first, "Drink a lot of water.")
    publish_demo(session, first)
    second = copy_to_draft(session, first)
    reword(session, second, "Drink water often.")
    session.commit()
    return second


def reword(session: Session, version: GuideVersion, text: str) -> None:
    change_line(session, version.statements[1], WrittenLine(text, Topic.food, action_level=None))


# When the rules run


def test_same_state_is_checked_once(
    kept: KeptChecks, rules: CountedRules, version: GuideVersion
):
    first, second = (kept.check(version, None, TODAY) for _ in range(2))
    assert (rules.runs, first) == (1, second)


def test_another_day_is_checked_again(
    kept: KeptChecks, rules: CountedRules, version: GuideVersion
):
    for day in (TODAY, TODAY + timedelta(days=1)):
        kept.check(version, None, day)
    assert rules.runs == 2


def test_other_published_pages_are_checked_again(
    kept: KeptChecks, rules: CountedRules, version: GuideVersion
):
    for packet in (None, *load_packets().values()):
        kept.check(version, packet, TODAY)
    assert rules.runs == 1 + len(load_packets())


def test_a_state_is_checked_again_after_others_took_its_place(
    kept: KeptChecks, rules: CountedRules, version: GuideVersion
):
    for days in (0, 1, 2, 0):
        kept.check(version, None, TODAY + timedelta(days=days))
    assert rules.runs == 4


ROWS: dict[str, Callable[[GuideVersion], Any]] = {
    "the guide": lambda version: version.guide,
    "the version": lambda version: version,
    "a line": lambda version: version.statements[0],
    "a source": lambda version: version.sources[0],
    "a change": lambda version: version.edits[0],
    "an earlier version": lambda version: version.guide.versions[0],
    "a change in an earlier version": lambda version: version.guide.versions[0].edits[0],
}


@pytest.mark.parametrize("find", ROWS.values(), ids=ROWS)
def test_whatever_changes_in_a_row_is_another_state(
    version: GuideVersion, find: Callable[[GuideVersion], Any]
):
    row, before = find(version), GuideAsRead(version).copy.digest
    for column in columns_of(row):
        value = getattr(row, column)
        setattr(row, column, "something else")
        assert GuideAsRead(version).copy.digest != before, column
        setattr(row, column, value)
    assert GuideAsRead(version).copy.digest == before


def test_the_order_of_the_lines_is_a_part_of_the_state(version: GuideVersion):
    before = GuideAsRead(version).copy.digest
    version.statements.reverse()
    assert GuideAsRead(version).copy.digest != before


# What the rules get, and what is kept


def test_rules_cannot_read_what_the_key_does_not_cover(version: GuideVersion):
    """No rule reads the answers. One that did would show what it found for other answers."""
    kept = KeptChecks(lambda copy, *_: copy.decisions, most=1)
    with pytest.raises(AttributeError, match="decisions"):
        kept.check(version, None, TODAY)


def test_rules_cannot_change_what_they_read(version: GuideVersion):
    with pytest.raises(AttributeError, match="text"):
        GuideAsRead(version).copy.statements[0].text = "Drive home."


def test_findings_are_about_the_lines_of_the_guide_at_hand(
    kept: KeptChecks, version: GuideVersion
):
    for _checked_or_kept in range(2):
        findings = kept.check(version, None, TODAY)
        assert findings.problems[0].lines == tuple(version.statements)
        assert findings.notes[0].lines == tuple(version.statements)


def parts(value: Any) -> Iterator[Any]:
    """Everything in a finding that isn't made of other parts."""
    if isinstance(value, tuple):
        for each in value:
            yield from parts(each)
    elif is_dataclass(value) and not isinstance(value, RowPlace):
        assert value.__dataclass_params__.frozen
        yield from parts(tuple(getattr(value, each.name) for each in fields(value)))
    else:
        yield value


@pytest.mark.parametrize("surgery_id", ["knee-replacement", "keyhole-gallbladder-removal"])
def test_nobody_can_change_what_is_kept(
    client: TestClient, fake_model: FakeModel, monkeypatch: pytest.MonkeyPatch, surgery_id: str
):
    kept_values: list[Any] = []

    def check(version: GuideVersion, *rest: Any) -> Findings:
        guide = GuideAsRead(version)
        kept_values.extend(parts(guide.with_places(run_the_rules(guide.copy, *rest))))
        return run_the_rules(version, *rest)

    monkeypatch.setattr(state, "check_guide", check)
    drafted(client, surgery_id)
    never_change = (str, bool, type(None), RowPlace, PacketSource, SuggestedLine)
    assert kept_values and all(isinstance(value, never_change) for value in kept_values)
    assert all(each.model_config["frozen"] for each in (PacketSource, SuggestedLine))


# On the review page


@pytest.fixture
def runs(monkeypatch: pytest.MonkeyPatch) -> Counter:
    """How often the rules ran, by the id of the version."""
    counted: Counter = Counter()

    def rules(version: GuideVersion, *rest: Any) -> Findings:
        counted[version.id] += 1
        return run_the_rules(version, *rest)

    monkeypatch.setattr(state, "check_guide", KeptChecks(rules, MOST_KEPT).check)
    return counted


def test_a_changed_line_is_checked_once(runs: Counter, sample: ReviewScreen):  # noqa: F811
    before = runs.total()
    sample.write("Walk a little every day.")
    sample.reload()
    assert runs.total() == before + 1


def test_an_answer_needs_no_check(runs: Counter, sample: ReviewScreen):  # noqa: F811
    before = runs.total()
    assert sample.keep(Kind.no_source).status_code == 200
    sample.reload()
    assert runs.total() == before


def test_two_guides_with_the_same_text_are_checked_apart(runs: Counter, client: TestClient):
    for _ in range(2):
        ReviewScreen(client, client.post("/api/guides/sample").json()["id"])
    assert sorted(runs.values()) == [1, 1]


# Compared with rules that run every time


def shown_afresh(screen: ReviewScreen, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    with monkeypatch.context() as without_kept_checks:
        without_kept_checks.setattr(state, "check_guide", run_the_rules)
        return screen.client.get(f"{screen.address}/review").json()


def review_in(answer: Response) -> Optional[dict[str, Any]]:
    """What the page shows next. A refused change comes with a review only if it is outdated."""
    return answer.json() if answer.is_success else answer.json().get("review")


def another_draft(approved: ReviewScreen) -> ReviewScreen:  # noqa: F811
    approved.settle("POST", "/draft")
    return approved


def same_sheet_twice(client: TestClient) -> list[ReviewScreen]:
    return [ReviewScreen(client, client.post("/api/guides/sample").json()["id"]) for _ in range(2)]


CLICKS_IN_A_ROW = 40


def assert_same_as_afresh(
    screens: list[ReviewScreen], chance: Random, monkeypatch: pytest.MonkeyPatch
) -> None:
    for _ in range(CLICKS_IN_A_ROW):
        screen = chance.choice(screens)
        answer = click_somewhere(screen, chance)
        if answer is None:
            continue
        assert answer.status_code < 500, answer.text
        afresh = shown_afresh(screen, monkeypatch)
        assert review_in(answer) in (None, afresh)
        screen.reload()
        assert screen.shown == afresh


@pytest.mark.parametrize("seed", range(3))
def test_sheets_with_the_same_text(
    client: TestClient, fake_model: FakeModel, monkeypatch: pytest.MonkeyPatch, seed: int
):
    assert_same_as_afresh(same_sheet_twice(client), Random(seed), monkeypatch)


def test_draft_from_published_pages(
    client: TestClient, fake_model: FakeModel, monkeypatch: pytest.MonkeyPatch
):
    assert_same_as_afresh([drafted(client)], Random(0), monkeypatch)


def test_next_version_of_an_approved_guide(
    approved: ReviewScreen,  # noqa: F811
    fake_model: FakeModel,
    monkeypatch: pytest.MonkeyPatch,
):
    assert_same_as_afresh([another_draft(approved)], Random(0), monkeypatch)


def test_two_people_in_the_same_guide(
    client: TestClient,
    sample: ReviewScreen,  # noqa: F811
    fake_model: FakeModel,
    monkeypatch: pytest.MonkeyPatch,
):
    kept, compared = KeptChecks(run_the_rules, MOST_KEPT), []

    def check_twice(*guide: Any) -> Findings:
        findings = kept.check(*guide)
        compared.append(findings == run_the_rules(*guide))
        return findings

    def click_around(seed: int) -> list[int]:
        chance = Random(seed)
        screen = ReviewScreen(client, sample.address.rsplit("/", 1)[1])
        answers = []
        for _ in range(CLICKS_IN_A_ROW):
            answer = click_somewhere(screen, chance)
            answers.append(answer.status_code if answer else 200)
            screen.reload()
        return answers

    monkeypatch.setattr(state, "check_guide", check_twice)
    with ThreadPoolExecutor() as people:
        answers = [status for each in people.map(click_around, range(2)) for status in each]
    assert max(answers) < 500
    assert compared and all(compared)
