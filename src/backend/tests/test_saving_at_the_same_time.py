"""What others can do while a change is being saved.

The rules read a whole guide, which takes longer with every new rule. Nobody else may have to wait
for them, and still an approval must not cover a line that they haven't seen.
"""

from __future__ import annotations

import os
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier
from typing import Any, Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from core.review import state
from db import models
from db.locks import keep_trying_while_locked
from db.models import VersionState, make_engine, migrate
from tests.test_reviews_api import (  # noqa: F401  fixtures
    ReviewScreen,
    approved,
    patient_guide,
    sample,
    settled,
    stored_version,
)

SECONDS_TO_MEET = 3
SECONDS_TO_SAVE = 0.3
NEW_LINE = "Walk to the mailbox twice a day."
RISKY_LINE = "Drive home."

CHANGES: dict[str, Callable[[ReviewScreen], Any]] = {
    "adding a line": lambda screen: screen.write(NEW_LINE),
    "changing a line": lambda screen: screen.reword(screen.texts[0], NEW_LINE),
    "approving": lambda screen: screen.approve(),
}
every_change = pytest.mark.parametrize("change", CHANGES.values(), ids=CHANGES)


def second_connection() -> sqlite3.Connection:
    """It never waits, so it fails at once if it is locked out."""
    path = os.environ["DATABASE_URL"].removeprefix("sqlite:///")
    return sqlite3.connect(path, timeout=0, isolation_level=None)


def while_the_rules_run(monkeypatch: pytest.MonkeyPatch, act: Callable[[], Any]) -> None:
    """As if a rule were so slow that somebody does this in the meantime."""
    check_guide = state.check_guide

    def slow_check(*guide: Any) -> Any:
        findings = check_guide(*guide)
        act()
        return findings

    monkeypatch.setattr(state, "check_guide", slow_check)


def once(act: Callable[[], Any]) -> Callable[[], None]:
    """The rules run again for every answer, also for what is done while they run."""
    left = [act]
    return lambda: left.pop()() if left else None


@every_change
def test_others_can_save_while_the_rules_run(
    settled: ReviewScreen,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
    change: Callable[[ReviewScreen], Any],
):
    def save_something_else() -> None:
        with closing(second_connection()) as other:
            other.execute("BEGIN IMMEDIATE")
            other.execute("ROLLBACK")

    while_the_rules_run(monkeypatch, save_something_else)
    assert change(settled).status_code == 200


def test_two_people_can_save_at_the_same_time(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    """Both are in the middle of the rules at once, which only works if neither locks the other."""
    guides = [
        ReviewScreen(client, client.post("/api/guides/sample").json()["id"]) for _ in range(2)
    ]
    both_run = Barrier(len(guides))
    while_the_rules_run(monkeypatch, lambda: both_run.wait(SECONDS_TO_MEET))
    with ThreadPoolExecutor() as people:
        answers = list(people.map(lambda screen: screen.write(NEW_LINE), guides))
    assert [answer.status_code for answer in answers] == [200, 200]


def test_patient_page_opens_while_someone_saves(
    client: TestClient,
    approved: ReviewScreen,  # noqa: F811
):
    with closing(second_connection()) as other:
        other.execute("BEGIN EXCLUSIVE")  # as strong as it gets, as at the end of every save
        assert patient_guide(client, approved)["status"] == "open"


def test_approval_never_covers_a_line_that_the_rules_have_not_seen(
    client: TestClient,
    settled: ReviewScreen,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
):
    colleague = ReviewScreen(client, settled.address.rsplit("/", 1)[1])
    while_the_rules_run(monkeypatch, once(lambda: colleague.write(RISKY_LINE)))

    answer = settled.approve()

    assert answer.status_code == 412
    assert RISKY_LINE in [line["text"] for line in answer.json()["review"]["lines"]]
    assert stored_version(settled).state is VersionState.draft


def test_a_guide_approved_in_the_meantime_cannot_be_changed(
    client: TestClient,
    settled: ReviewScreen,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
):
    colleague = ReviewScreen(client, settled.address.rsplit("/", 1)[1])
    while_the_rules_run(monkeypatch, once(colleague.approve))

    answer = settled.write(RISKY_LINE)

    assert answer.status_code == 409
    assert RISKY_LINE not in [line.text for line in stored_version(settled).statements]


def test_a_change_to_another_guide_refuses_nothing(
    client: TestClient,
    sample: ReviewScreen,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
):
    other = ReviewScreen(client, client.post("/api/guides/sample").json()["id"])
    while_the_rules_run(monkeypatch, once(lambda: other.write(NEW_LINE)))
    assert sample.write(NEW_LINE).status_code == 200


# Switching a database from before


@pytest.fixture
def older_database(tmp_path: Path) -> Path:
    """The file itself keeps how it is stored, so this one has to be switched."""
    path = tmp_path / "older.db"
    with closing(sqlite3.connect(path)) as older:
        older.execute("PRAGMA journal_mode = DELETE")
        older.execute("CREATE TABLE notes (text)")
    return path


@pytest.fixture
def someone_saving(older_database: Path) -> Iterator[sqlite3.Connection]:
    """In the middle of a save. Another thread may end it."""
    connection = sqlite3.connect(older_database, isolation_level=None, check_same_thread=False)
    with closing(connection):
        connection.execute("BEGIN IMMEDIATE")
        yield connection


def start_on(database: Path) -> None:
    migrate(make_engine(f"sqlite:///{database}"))


def test_an_older_database_lets_people_read_while_someone_saves(older_database: Path):
    start_on(older_database)

    with closing(sqlite3.connect(older_database)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone() == ("wal",)


def test_a_start_waits_for_someone_who_saves_in_an_older_database(
    older_database: Path, someone_saving: sqlite3.Connection
):
    def finish_the_save() -> None:
        time.sleep(SECONDS_TO_SAVE)
        someone_saving.execute("COMMIT")

    with ThreadPoolExecutor() as someone:
        someone.submit(finish_the_save)
        start_on(older_database)

    assert someone_saving.execute("PRAGMA journal_mode").fetchone() == ("wal",)


def test_a_start_gives_up_on_a_save_that_does_not_end(
    older_database: Path, someone_saving: sqlite3.Connection, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(models, "LOCK_TIMEOUT_SECONDS", SECONDS_TO_SAVE)
    with pytest.raises(OperationalError, match="database is locked"):
        start_on(older_database)


def test_only_a_lock_is_worth_another_try(tmp_path: Path):
    tries = []

    def read_what_is_not_there() -> None:
        tries.append("one more")
        with make_engine(f"sqlite:///{tmp_path}/empty.db").connect() as empty:
            empty.exec_driver_sql("SELECT * FROM notes")

    with pytest.raises(OperationalError, match="no such table"):
        keep_trying_while_locked(read_what_is_not_there, SECONDS_TO_SAVE)
    assert len(tries) == 1
