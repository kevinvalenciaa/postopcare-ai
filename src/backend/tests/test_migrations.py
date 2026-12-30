from pathlib import Path
from typing import Iterator

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, inspect
from sqlalchemy.orm import Session

from db.models import Base, Guide, Handout, HandoutSection, Procedure, make_engine, migrate

TABLES_BEFORE_MIGRATIONS = [
    "procedures",
    "documents",
    "chunks",
    "handouts",
    "handout_sections",
    "citations",
]


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    engine = make_engine(f"sqlite:///{tmp_path}/app.db")
    yield engine
    engine.dispose()


@pytest.fixture
def engine_from_before_migrations(engine: Engine) -> Engine:
    """The tables as the app used to create them, holding one saved handout."""
    old_tables = [Base.metadata.tables[name] for name in TABLES_BEFORE_MIGRATIONS]
    Base.metadata.create_all(engine, tables=old_tables)
    with Session(engine) as session:
        procedure = Procedure(slug="hernia", name="Hernia repair", specialty="General Surgery")
        section = HandoutSection(section_name="overview", body_md="Rest today.")
        session.add(Handout(slug="abc", procedure=procedure, sections=[section]))
        session.commit()
    return engine


def _differences_from_models(engine: Engine) -> list:
    with engine.connect() as connection:
        return compare_metadata(MigrationContext.configure(connection), Base.metadata)


def test_empty_database_gets_every_table(engine: Engine):
    migrate(engine)
    assert _differences_from_models(engine) == []


def test_older_database_gets_the_new_tables(engine_from_before_migrations: Engine):
    migrate(engine_from_before_migrations)
    assert _differences_from_models(engine_from_before_migrations) == []


def test_older_database_keeps_its_rows(engine_from_before_migrations: Engine):
    migrate(engine_from_before_migrations)
    with Session(engine_from_before_migrations) as session:
        handout = session.query(Handout).one()
        assert (handout.slug, handout.procedure.slug) == ("abc", "hernia")
        assert [section.body_md for section in handout.sections] == ["Rest today."]


def test_failed_migration_leaves_the_database_as_it_was(engine: Engine):
    with engine.begin() as connection:
        connection.exec_driver_sql("CREATE TABLE statements (id INTEGER)")  # in the way of 0002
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
