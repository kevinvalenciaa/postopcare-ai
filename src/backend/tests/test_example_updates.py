"""What happens at a start to a database that has older examples than the app."""

from __future__ import annotations

from pathlib import Path
from threading import Barrier, Thread
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.patient_copies import CodeIn, make_code, show_copy
from api.patient_guides import OpenGuideOut, get_patient_guide
from api.review_shown import version_shown
from core.patient_copies import Choices, code_for
from db.example_addresses import EXAMPLE_ADDRESSES
from db.finished_guides import finished_guide_for
from db.guides import copy_to_new_guide, latest_version, publish_demo
from db.models import (
    ActionLevel,
    Base,
    Guide,
    GuideVersion,
    Option,
    make_engine,
    migrate,
)
from ingestion import example_guides
from ingestion.example_exporter import example_from
from ingestion.example_guides import ExampleGuide, ExamplePage, shipped_examples
from ingestion.example_updater import update_examples
from ingestion.source_importer import packet_for

SURGERY_IDS = list(EXAMPLE_ADDRESSES)
KNEE_SURGERY = "knee-replacement"
KNEE = EXAMPLE_ADDRESSES[KNEE_SURGERY]
Examples = dict[str, ExampleGuide]
NO_ACETAMINOPHEN = Choices(not_applying=frozenset({Option.acetaminophen}))


def with_the_allergy_under_call_us(example: ExampleGuide) -> ExampleGuide:
    lines = [
        line.model_copy(update={"action_level": ActionLevel.call_clinic})
        if "allergic" in line.text
        else line
        for line in example.lines
    ]
    return example.model_copy(update={"lines": lines})


def older_examples() -> Examples:
    return {id: with_the_allergy_under_call_us(each) for id, each in shipped_examples().items()}


def start(session: Session, examples: Examples | None = None) -> None:
    """What the app does with the examples when it starts."""
    update_examples(session, examples or shipped_examples())
    session.commit()


@pytest.fixture
def database(tmp_path: Path) -> Path:
    """One that an older app has started on."""
    path = tmp_path / "older.db"
    engine = make_engine(f"sqlite:///{path}")
    migrate(engine)
    with Session(engine, autoflush=False) as session:
        start(session, older_examples())
    engine.dispose()
    return path


@pytest.fixture
def session(database: Path):
    engine = make_engine(f"sqlite:///{database}")
    with Session(engine, autoflush=False) as session:
        yield session
    engine.dispose()


def newest(session: Session, surgery_id: str = KNEE_SURGERY) -> GuideVersion:
    return latest_version(session, EXAMPLE_ADDRESSES[surgery_id])


def level_of_the_allergy(guide: OpenGuideOut) -> str:
    [line] = [line for line in guide.lines if "allergic" in line.text]
    return line.group


def versions_of(session: Session, address: str) -> list[int]:
    numbers = select(GuideVersion.number).join(Guide).where(Guide.public_id == address)
    return sorted(session.scalars(numbers))


# The newer example


@pytest.mark.parametrize("surgery_id", SURGERY_IDS)
def test_newer_example_takes_the_place_of_the_older_one(session: Session, surgery_id: str):
    start(session)
    assert example_from(newest(session, surgery_id)) == shipped_examples()[surgery_id]


def test_patient_page_of_an_example_shows_the_newer_one(session: Session):
    before = level_of_the_allergy(get_patient_guide(KNEE, session))
    start(session)
    after = level_of_the_allergy(get_patient_guide(KNEE, session))
    assert (before, after) == ("call_clinic", "call_911")


def test_review_page_of_an_example_keeps_its_address(session: Session):
    start(session)
    shown = version_shown(newest(session), newest(session).signing_date)
    assert (shown.version_number, shown.patient_path) == (2, f"/h/{KNEE}")


def test_search_leads_to_the_same_address_after_an_update(session: Session):
    start(session)
    assert finished_guide_for(session, KNEE_SURGERY).patient_slug == KNEE


def test_new_text_of_a_published_page_counts_as_a_newer_example(
    session: Session, monkeypatch: pytest.MonkeyPatch
):
    start(session)
    packet = packet_for(KNEE_SURGERY)
    first, *others = packet.sources
    changed = first.model_copy(update={"title": "A newer title"})
    newer = packet.model_copy(update={"sources": [changed, *others]})
    monkeypatch.setattr(example_guides, "packet_for", lambda _: newer)
    start(session, {KNEE_SURGERY: shipped_examples()[KNEE_SURGERY]})
    assert newest(session).sources[0].title == "A newer title"


def test_operation_keeps_the_name_it_was_published_with(session: Session):
    """The database freezes it, so another name can't lead to a new version at every start."""
    renamed = shipped_examples()[KNEE_SURGERY].model_copy(update={"operation_name": "New knee"})
    start(session, {KNEE_SURGERY: renamed})
    start(session, {KNEE_SURGERY: renamed})
    assert newest(session).guide.operation_name == "Knee replacement"
    assert versions_of(session, KNEE) == [1, 2]


# Nothing to do


def everything_stored(database: Path) -> list[bytes]:
    """The newest changes stay in the second file until SQLite moves them into the first."""
    return [database.read_bytes(), Path(f"{database}-wal").read_bytes()]


def test_start_without_a_newer_example_writes_nothing(session: Session, database: Path):
    start(session)
    before = everything_stored(database)
    start(session)
    assert everything_stored(database) == before


def test_unchanged_example_is_not_newer_when_its_pages_are_read_in_another_order(
    session: Session,
):
    start(session)
    session.connection().exec_driver_sql("PRAGMA reverse_unordered_selects = ON")
    start(session)
    numbers = [versions_of(session, address) for address in EXAMPLE_ADDRESSES.values()]
    assert numbers == [[1, 2]] * len(EXAMPLE_ADDRESSES)


# What was there before


def every_row(session: Session) -> dict[tuple[str, int], dict[str, Any]]:
    return {
        (table.name, row["id"]): dict(row)
        for table in Base.metadata.sorted_tables
        for row in session.execute(select(table)).mappings()
    }


def test_update_changes_no_row_that_is_there(session: Session):
    copy = copy_to_new_guide(session, newest(session))
    publish_demo(session, copy)
    copy_to_new_guide(session, copy)  # a draft
    session.commit()
    before = every_row(session)
    start(session)
    after = every_row(session)
    assert {key: after.get(key) for key in before} == before
    assert len(after) > len(before)


def test_link_of_a_guide_made_from_an_example_shows_the_same(session: Session):
    copy = copy_to_new_guide(session, newest(session))
    publish_demo(session, copy)
    session.commit()
    code = code_for(copy.patient_slug, NO_ACETAMINOPHEN)
    before = get_patient_guide(copy.patient_slug, session, code)
    start(session)
    assert get_patient_guide(copy.patient_slug, session, code) == before


def code_on_the_screen(session: Session) -> str:
    version = newest(session)
    chosen = CodeIn(
        applying=[],
        not_applying=[Option.acetaminophen],
        reader="patient",
        version_number=version.number,
    )
    return make_code(chosen, version).code


def test_example_fitted_to_a_patient_stays_as_it_was_handed_over(session: Session):
    code = code_on_the_screen(session)
    before = get_patient_guide(KNEE, session, code)
    start(session)
    after = get_patient_guide(KNEE, session, code)
    assert after == before
    assert (after.version_number, after.patient_url[-len(code) :]) == (1, code)


def test_newer_example_can_be_fitted_at_the_same_address(session: Session):
    start(session)
    code = code_on_the_screen(session)
    fitted = get_patient_guide(KNEE, session, code)
    assert show_copy(newest(session), code).patient_path == f"/h/{KNEE}?c={code}"
    assert (fitted.version_number, level_of_the_allergy(fitted)) == (2, "call_911")
    assert fitted == show_copy(newest(session), code).guide


def test_code_that_no_version_knows_shows_every_line_of_the_newest(session: Session):
    start(session)
    assert get_patient_guide(KNEE, session, "damaged1") == get_patient_guide(KNEE, session)


# All or nothing


def test_failure_halfway_leaves_every_older_example(session: Session):
    before = every_row(session)
    session.rollback()
    examples = shipped_examples()
    *_, last = SURGERY_IDS
    without_its_page = examples[last].model_copy(
        update={"pages": [ExamplePage(id="no-such-page", left_out=None)]}
    )
    with pytest.raises(KeyError):
        start(session, examples | {last: without_its_page})
    session.rollback()
    assert every_row(session) == before


def test_two_starts_at_once_add_one_version(database: Path):
    starts, failures = 2, []
    together = Barrier(starts)

    def start_alone() -> None:
        engine = make_engine(f"sqlite:///{database}")
        try:
            with Session(engine, autoflush=False) as session:
                together.wait()
                start(session)
        except Exception as error:
            failures.append(error)
        finally:
            engine.dispose()

    threads = [Thread(target=start_alone) for _ in range(starts)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    engine = make_engine(f"sqlite:///{database}")
    with Session(engine) as session:
        numbers = [versions_of(session, address) for address in EXAMPLE_ADDRESSES.values()]
    engine.dispose()
    assert (failures, numbers) == ([], [[1, 2]] * len(EXAMPLE_ADDRESSES))
