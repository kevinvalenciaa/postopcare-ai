"""SQLAlchemy ORM schema.

Tables: guides, guide_versions, statements, sources, statement_edits, review_decisions, approvers,
and for the public demo demo_days and live_guides.

The tables are created by the migrations in db/migrations, which also hold the
rules on guide versions. SQLite is the only supported database: those rules are
SQLite triggers.
"""

from __future__ import annotations

import os
from datetime import date, datetime, timezone
from enum import StrEnum, auto
from functools import lru_cache
from pathlib import Path
from typing import Optional

from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    Engine,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

from db.locks import keep_trying_while_locked
from db.random_ids import random_id

load_dotenv()

DEFAULT_DATABASE_URL = "sqlite:///./postopcare.db"
# For the write lock, which only one connection can hold. The review page gives up after 25 seconds.
LOCK_TIMEOUT_SECONDS = 15
# One for each of the 40 threads that the API works in. Each keeps two files open, and two more are
# shared: a Mac allows a process 256 files, and every visitor who waits for an answer needs one too.
MOST_CONNECTIONS = 40
ALEMBIC_INI = Path(__file__).parent.parent / "alembic.ini"


class Base(DeclarativeBase):
    pass


class VersionState(StrEnum):
    draft = auto()
    demo = auto()
    approved = auto()
    withdrawn = auto()


class ActionLevel(StrEnum):
    call_911 = auto()
    call_clinic = auto()
    normal = auto()
    none = auto()


class Origin(StrEnum):
    clinic = auto()
    source = auto()
    clinician = auto()
    fixed_list = auto()


class Topic(StrEnum):
    pain = auto()
    medicines = auto()
    nausea = auto()
    bleeding = auto()
    infection = auto()
    clot_signs = auto()
    food = auto()
    activity = auto()
    lifting = auto()
    # Washing and keeping the cuts dry, so two lines about getting them wet can be compared.
    showering = auto()
    # Dressings and stitches.
    wound_care = auto()
    driving = auto()
    work = auto()
    follow_up = auto()
    other = auto()


class Option(StrEnum):
    """What a patient can have that switches some statements on."""

    drain = auto()
    stitches = auto()  # ones that have to be taken out, not ones that dissolve
    blood_thinner = auto()
    opioid = auto()
    acetaminophen = auto()


class Choice(StrEnum):
    """What a reviewer decided without changing a line."""

    not_needed = auto()  # something the guide lacks
    both_right = auto()  # two amounts that seem to contradict each other
    own_rule = auto()  # a line without a published source
    as_it_is = auto()  # any other problem
    skipped = auto()  # a suggested line
    left_out = auto()  # something that the pages forbid or give a time
    confirmed = auto()  # the drafted lines on one topic, each read beside its passage


def _growing_list(values: type[StrEnum]) -> Enum:
    """A list checked here and not in the database.

    SQLite can only change a constraint by rebuilding the table and its triggers.
    The fixed length lets a longer name join the list without a migration.
    """
    return Enum(values, native_enum=False, length=40, validate_strings=True)


def utc_now() -> datetime:
    """UTC without a timezone, because SQLite drops it."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Approver(Base):
    """A clinician who may approve guides. Nothing in the app adds one yet."""

    __tablename__ = "approvers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class Guide(Base):
    __tablename__ = "guides"
    id: Mapped[int] = mapped_column(primary_key=True)
    # Used in web addresses. Never empty, but SQLite can't add a column that says so.
    public_id: Mapped[str] = mapped_column(
        String(16), nullable=True, unique=True, index=True, default=random_id
    )
    operation_name: Mapped[str] = mapped_column(String(200))  # in the clinic's own words
    # From core/surgeries/surgeries.json. Empty: not on that list, or the name could mean several.
    surgery_id: Mapped[Optional[str]] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    versions: Mapped[list["GuideVersion"]] = relationship(
        back_populates="guide", order_by="GuideVersion.number"
    )


class GuideVersion(Base):
    """One edition of a guide. Change its state only through db.guides."""

    __tablename__ = "guide_versions"
    __table_args__ = (UniqueConstraint("guide_id", "number"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    guide_id: Mapped[int] = mapped_column(ForeignKey("guides.id"))
    number: Mapped[int] = mapped_column(Integer)  # 1, 2, 3... within the guide
    state: Mapped[VersionState] = mapped_column(
        Enum(VersionState, native_enum=False), default=VersionState.draft
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    model_version: Mapped[Optional[str]] = mapped_column(String(80))  # empty if no AI was used
    prompt_version: Mapped[Optional[str]] = mapped_column(String(80))
    # Set if the lines were drafted from published pages: core.drafting.record.Drafting as a dict.
    # Empty: they come from a clinic's sheet.
    drafting: Mapped[Optional[dict]] = mapped_column(JSON(none_as_null=True))
    # core.ai_check.record.AiCheck as a dict. Empty: nobody has asked for one.
    ai_check: Mapped[Optional[dict]] = mapped_column(JSON(none_as_null=True))
    daytime_phone: Mapped[Optional[str]] = mapped_column(String(40))
    after_hours_phone: Mapped[Optional[str]] = mapped_column(String(40))

    # Set when the version leaves draft.
    patient_slug: Mapped[Optional[str]] = mapped_column(String(16), unique=True)
    approver_id: Mapped[Optional[int]] = mapped_column(ForeignKey("approvers.id"))  # empty: demo
    signed_by_name: Mapped[Optional[str]] = mapped_column(String(200))
    signed_by_role: Mapped[Optional[str]] = mapped_column(String(200))
    signed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    signed_on: Mapped[Optional[date]] = mapped_column(Date)  # the day where the reviewer was

    withdrawn_by: Mapped[Optional[str]] = mapped_column(String(200))
    withdrawn_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    guide: Mapped["Guide"] = relationship(back_populates="versions")
    sources: Mapped[list["Source"]] = relationship(
        back_populates="version", cascade="all, delete-orphan", order_by="Source.id"
    )
    statements: Mapped[list["Statement"]] = relationship(
        back_populates="version",
        cascade="all, delete-orphan",
        order_by="(Statement.position, Statement.id)",
    )
    edits: Mapped[list["StatementEdit"]] = relationship(
        back_populates="version", cascade="all, delete-orphan", order_by="StatementEdit.id"
    )
    decisions: Mapped[list["ReviewDecision"]] = relationship(
        back_populates="version", cascade="all, delete-orphan", order_by="ReviewDecision.id"
    )

    @property
    def signing_date(self) -> date:
        """The UTC day for a version signed before signed_on was kept."""
        return self.signed_on or self.signed_at.date()


class Source(Base):
    """A version's own copy of a source, so later changes to the source can't reach it."""

    __tablename__ = "sources"
    __table_args__ = (UniqueConstraint("id", "version_id"),)  # for the foreign key in statements
    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("guide_versions.id"), index=True)
    publisher: Mapped[str] = mapped_column(String(200))
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[Optional[str]] = mapped_column(Text)  # empty for the clinic's own sheet
    licence: Mapped[str] = mapped_column(String(80))
    credit: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)  # the whole page, not a snippet
    fetched_on: Mapped[date] = mapped_column(Date)
    last_reviewed_on: Mapped[Optional[date]] = mapped_column(Date)
    review_due_on: Mapped[Optional[date]] = mapped_column(Date)
    # What is in no line: a sheet's titles and page numbers, or the pieces a draft doesn't use.
    left_out: Mapped[Optional[list[str]]] = mapped_column(JSON(none_as_null=True))
    version: Mapped["GuideVersion"] = relationship(back_populates="sources")


class Statement(Base):
    """One line the patient reads. A suggested line belongs here only once it is added."""

    __tablename__ = "statements"
    __table_args__ = (
        # Both columns, so a statement can't quote a source from another version.
        ForeignKeyConstraint(["source_id", "version_id"], ["sources.id", "sources.version_id"]),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("guide_versions.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    topic: Mapped[Topic] = mapped_column(_growing_list(Topic))
    text: Mapped[str] = mapped_column(Text)
    action_level: Mapped[ActionLevel] = mapped_column(
        Enum(ActionLevel, native_enum=False), default=ActionLevel.none
    )
    first_day: Mapped[Optional[int]] = mapped_column(Integer)  # 0 is the day of surgery
    last_day: Mapped[Optional[int]] = mapped_column(Integer)  # empty means no end
    origin: Mapped[Origin] = mapped_column(Enum(Origin, native_enum=False))
    source_id: Mapped[Optional[int]] = mapped_column(Integer)
    quote: Mapped[Optional[str]] = mapped_column(Text)  # word for word from the source
    numbers: Mapped[list[dict]] = mapped_column(JSON, default=list)  # [{"value": 10, "unit": "lb"}]
    option: Mapped[Optional[Option]] = mapped_column(_growing_list(Option))  # empty: always shown
    version: Mapped["GuideVersion"] = relationship(back_populates="statements")
    source: Mapped[Optional["Source"]] = relationship(
        primaryjoin="Statement.source_id == Source.id", foreign_keys=[source_id]
    )


class StatementEdit(Base):
    """What the reviewer did to one statement, as its fields before the review and now.

    A statement has one of these, however often it is changed. An added one also keeps the fields
    it was added with. Change it only through core.review.changes.
    """

    __tablename__ = "statement_edits"
    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("guide_versions.id"), index=True)
    before: Mapped[Optional[dict]] = mapped_column(JSON(none_as_null=True))  # empty: line added
    after: Mapped[Optional[dict]] = mapped_column(JSON(none_as_null=True))  # empty: line deleted
    added_as: Mapped[Optional[dict]] = mapped_column(JSON(none_as_null=True))  # added lines only
    edited_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    statement_id: Mapped[Optional[int]] = mapped_column(ForeignKey("statements.id"))
    version: Mapped["GuideVersion"] = relationship(back_populates="edits")
    statement: Mapped[Optional["Statement"]] = relationship()  # empty: line deleted


class ReviewDecision(Base):
    """A problem kept as it is, a suggested line skipped, or a topic's drafted lines confirmed."""

    __tablename__ = "review_decisions"
    __table_args__ = (UniqueConstraint("version_id", "key"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("guide_versions.id"), index=True)
    key: Mapped[str] = mapped_column(Text)  # the problem's, the suggested line's or the topic's
    choice: Mapped[Choice] = mapped_column(_growing_list(Choice))
    about: Mapped[str] = mapped_column(Text)  # the problem's message, or the line's text
    # Confirmed topics only: core.drafting.record.line_key of each line that was read.
    confirmed_lines: Mapped[Optional[list[str]]] = mapped_column(JSON(none_as_null=True))
    decided_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    version: Mapped["GuideVersion"] = relationship(back_populates="decisions")


class LiveGuideState(StrEnum):
    counted = auto()
    may_go_on = auto()  # the model took the sheet for something else, and the visitor may answer
    went_on = auto()


class DemoDay(Base):
    """One day of the public demo. Its salt changes the hash of every visitor from day to day."""

    __tablename__ = "demo_days"
    day: Mapped[date] = mapped_column(Date, primary_key=True)  # in UTC
    salt: Mapped[str] = mapped_column(String(32))
    live_guides: Mapped[list["LiveGuide"]] = relationship(order_by="LiveGuide.id")


class LiveGuide(Base):
    """A new guide with its AI check, or one more check. It says who asked, but not which guide."""

    __tablename__ = "live_guides"
    id: Mapped[int] = mapped_column(primary_key=True)
    day: Mapped[date] = mapped_column(ForeignKey("demo_days.day", ondelete="CASCADE"), index=True)
    visitor: Mapped[str] = mapped_column(String(64))  # a hash of the address with the day's salt
    state: Mapped[LiveGuideState] = mapped_column(_growing_list(LiveGuideState))


def make_engine(database_url: str) -> Engine:
    # An error would otherwise quote the row it failed on, and put a pasted sheet in the log.
    engine = create_engine(
        database_url,
        hide_parameters=True,
        connect_args={"timeout": LOCK_TIMEOUT_SECONDS},
        pool_size=MOST_CONNECTIONS,
        max_overflow=0,
    )
    event.listen(engine, "connect", _enforce_rules)
    return engine


def _enforce_rules(connection, _record) -> None:
    """Turn on two protections that SQLite leaves off for each new connection."""
    connection.execute("PRAGMA foreign_keys = ON")
    # Without this, INSERT OR REPLACE deletes a published row without firing its delete trigger.
    connection.execute("PRAGMA recursive_triggers = ON")


@lru_cache
def get_engine() -> Engine:
    """The app's database. Opened on first use, so importing this module is harmless."""
    return make_engine(os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL))


def migrate(engine: Engine, to: str = "head") -> None:
    """Bring a database up to date: an empty one, or one made before migrations."""
    _let_readers_in_while_someone_saves(engine)
    config = Config(ALEMBIC_INI)
    config.attributes["engine"] = engine
    command.upgrade(config, to)


def _let_readers_in_while_someone_saves(engine: Engine) -> None:
    """The file keeps this setting. The newest changes are then in a second file, "….db-wal"."""
    with engine.connect() as connection:
        keep_trying_while_locked(
            lambda: connection.exec_driver_sql("PRAGMA journal_mode = WAL"), LOCK_TIMEOUT_SECONDS
        )


def init_db() -> None:
    """Create or update all tables. Idempotent."""
    migrate(get_engine())


def get_session() -> Session:
    """Caller is responsible for closing or using as a context manager."""
    return Session(get_engine(), autoflush=False)


if __name__ == "__main__":
    init_db()
    print(f"DB initialized at {get_engine().url}")
    print("Tables:", list(Base.metadata.tables.keys()))
