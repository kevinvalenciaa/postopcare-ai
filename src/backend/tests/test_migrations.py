from pathlib import Path
from typing import Any, Iterator

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, inspect
from sqlalchemy.orm import Session

from db.models import Base, Guide, get_engine, make_engine, migrate

LAST_VERSION_WITH_HANDOUTS = "0005"
OLD_TABLES = {"citations", "handout_sections", "handouts", "chunks", "documents"}
GUIDE_TABLES = ["guides", "guide_versions", "sources", "statements"]
LAST_VERSION_WITH_PROCEDURES = "0006"


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    engine = make_engine(f"sqlite:///{tmp_path}/app.db")
    yield engine
    engine.dispose()


@pytest.fixture
def engine_from_before_migrations(engine: Engine) -> Engine:
    """The tables as the app used to create them, holding one saved handout."""
    migrate(engine, to="0001")
    with engine.begin() as connection:
        connection.exec_driver_sql("DROP TABLE alembic_version")
        _add_old_handout(connection)
    return engine


@pytest.fixture
def engine_with_guides_and_handouts(engine: Engine) -> Engine:
    migrate(engine, to=LAST_VERSION_WITH_HANDOUTS)
    with engine.begin() as connection:
        _add_old_handout(connection)
        _add_published_guide(connection)
    return engine


@pytest.fixture
def app_on_older_database(
    client: TestClient,
    engine_with_guides_and_handouts: Engine,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[TestClient]:
    """The app, started on a database that it has to upgrade first."""
    monkeypatch.setenv("DATABASE_URL", str(engine_with_guides_and_handouts.url))
    get_engine.cache_clear()
    with TestClient(client.app) as started_app:
        yield started_app
    get_engine().dispose()
    get_engine.cache_clear()


def _add_old_handout(connection: Connection) -> None:
    """One row in every table that only the old handouts used."""
    _insert(
        connection,
        "procedures",
        id=1,
        slug="hernia",
        name="Hernia",
        specialty="Surgery",
    )
    _insert(
        connection,
        "handouts",
        id=1,
        procedure_id=1,
        slug="abc",
        generated_at="2026-05-02",
        status="draft",
        published=1,
    )
    _insert(
        connection,
        "handout_sections",
        id=1,
        handout_id=1,
        section_name="pain",
        body_md="Rest.",
    )
    _insert(
        connection,
        "documents",
        id=1,
        source_type="pdf",
        source_id="a",
        fetched_at="2026-05-02",
    )
    _insert(
        connection,
        "chunks",
        id=1,
        document_id=1,
        chunk_index=0,
        text="a",
        char_start=0,
        char_end=1,
    )
    _insert(connection, "citations", id=1, section_id=1, document_id=1, inline_number=1)


def _add_published_guide(connection: Connection) -> None:
    _insert(
        connection,
        "guides",
        id=1,
        public_id="hernia-guide",
        operation_name="Hernia repair",
        created_at="2026-12-01",
    )
    _insert(
        connection,
        "guide_versions",
        id=1,
        guide_id=1,
        number=1,
        state="draft",
        created_at="2026-12-01",
        daytime_phone="555-0100",
        after_hours_phone="555-0199",
    )
    _insert(
        connection,
        "sources",
        id=1,
        version_id=1,
        publisher="Your clinic",
        title="The sheet you pasted",
        licence="clinic",
        credit="Your clinic",
        text="Rest today.",
        fetched_on="2026-12-01",
    )
    _insert(
        connection,
        "statements",
        id=1,
        version_id=1,
        position=0,
        topic="activity",
        text="Rest today.",
        action_level="none",
        origin="clinic",
        source_id=1,
        numbers="[]",
    )
    connection.exec_driver_sql(
        "UPDATE guide_versions SET state = 'demo', patient_slug = 'hernia-link',"
        " signed_by_name = 'Demo reviewer', signed_at = '2026-12-02', signed_on = '2026-12-02'"
    )


def _insert(connection: Connection, table: str, **row: Any) -> None:
    columns, places = ", ".join(row), ", ".join("?" * len(row))
    connection.exec_driver_sql(
        f"INSERT INTO {table} ({columns}) VALUES ({places})", tuple(row.values())
    )


def _stored_guides(engine: Engine) -> dict[str, list[tuple]]:
    with engine.connect() as connection:
        return {
            table: [
                tuple(row)
                for row in connection.exec_driver_sql(f"SELECT * FROM {table}")
            ]
            for table in GUIDE_TABLES
        }


def _differences_from_models(engine: Engine) -> list:
    with engine.connect() as connection:
        return compare_metadata(MigrationContext.configure(connection), Base.metadata)


def test_empty_database_gets_every_table(engine: Engine):
    migrate(engine)
    assert _differences_from_models(engine) == []


def test_older_database_gets_the_new_tables(engine_from_before_migrations: Engine):
    migrate(engine_from_before_migrations)
    assert _differences_from_models(engine_from_before_migrations) == []


def test_old_handouts_are_dropped(engine_with_guides_and_handouts: Engine):
    migrate(engine_with_guides_and_handouts)
    assert OLD_TABLES.isdisjoint(
        inspect(engine_with_guides_and_handouts).get_table_names()
    )


def test_guides_beside_old_handouts_stay_as_they_were(
    engine_with_guides_and_handouts: Engine,
):
    stored = _stored_guides(engine_with_guides_and_handouts)
    migrate(engine_with_guides_and_handouts, to="0006")
    assert _stored_guides(engine_with_guides_and_handouts) == stored


def test_patients_can_still_open_an_older_guide(app_on_older_database: TestClient):
    guide = app_on_older_database.get("/api/patient-guides/hernia-link").json()
    assert [line["text"] for line in guide["lines"]] == ["Rest today."]


def test_a_reviewer_can_still_open_an_older_guide(app_on_older_database: TestClient):
    review = app_on_older_database.get("/api/guides/hernia-guide/review").json()
    assert (review["operationName"], review["status"]) == ("Hernia repair", "published")


@pytest.fixture
def engine_with_named_guides(engine: Engine) -> Engine:
    """Drafts from before guides were linked to surgeries, and one published guide."""
    migrate(engine, to=LAST_VERSION_WITH_PROCEDURES)
    names = [
        "Right total knee replacement (TKR)",
        "Knee replacment",
        "Hernia repair",
        "Concussion",
    ]
    with engine.begin() as connection:
        _insert(
            connection,
            "procedures",
            id=1,
            slug="hip",
            name="Hip",
            specialty="Orthopedic",
        )
        _add_published_guide(connection)
        for id, name in enumerate(names, start=2):
            _insert(
                connection,
                "guides",
                id=id,
                public_id=f"guide-{id}",
                operation_name=name,
                created_at="2026-12-01",
            )
    return engine


def test_older_guides_are_linked_only_where_the_name_is_sure(
    engine_with_named_guides: Engine,
):
    migrate(engine_with_named_guides)
    with Session(engine_with_named_guides) as session:
        links = {
            guide.operation_name: guide.surgery_id for guide in session.query(Guide)
        }
    assert links == {
        "Right total knee replacement (TKR)": "knee-replacement",
        "Knee replacment": None,
        "Hernia repair": None,
        "Concussion": None,
    }


def test_published_guide_is_linked_too(engine_with_named_guides: Engine):
    with engine_with_named_guides.begin() as connection:
        connection.exec_driver_sql("DROP TRIGGER published_operation_is_frozen")
        connection.exec_driver_sql(
            "UPDATE guides SET operation_name = 'Lap chole' WHERE id = 1"
        )
    migrate(engine_with_named_guides)
    with Session(engine_with_named_guides) as session:
        assert session.get_one(Guide, 1).surgery_id == "keyhole-gallbladder-removal"


def test_linking_changes_nothing_else_in_older_guides(engine_with_named_guides: Engine):
    stored = _stored_guides(engine_with_named_guides)
    migrate(engine_with_named_guides, to="0007")
    linked = _stored_guides(engine_with_named_guides)
    linked["guides"] = [
        guide[:-1] for guide in linked["guides"]
    ]  # the link is the last column
    assert linked == stored


def test_old_list_of_procedures_is_dropped(engine_with_named_guides: Engine):
    migrate(engine_with_named_guides)
    assert "procedures" not in inspect(engine_with_named_guides).get_table_names()


def test_failed_migration_leaves_the_database_as_it_was(engine: Engine):
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE statements (id INTEGER)"
        )  # in the way of 0002
    with pytest.raises(Exception, match="already exists"):
        migrate(engine)
    assert inspect(engine).get_table_names() == ["statements"]


def test_older_guides_get_an_address(engine: Engine):
    migrate(engine, to="0002")
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "INSERT INTO guides (operation_name, created_at)"
            " VALUES ('Hernia', '2026-12-01'), ('Knee', '2026-12-02')"
        )
    migrate(engine)
    with Session(engine) as session:
        assert len({guide.public_id for guide in session.query(Guide)} - {None}) == 2


def test_migrating_twice_changes_nothing(engine: Engine):
    migrate(engine)
    migrate(engine)
    assert _differences_from_models(engine) == []
