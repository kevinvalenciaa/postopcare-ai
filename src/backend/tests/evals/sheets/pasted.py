"""The draft guide that the app makes of an answer, up to the AI check, which has its own test."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from tempfile import TemporaryDirectory
from typing import Iterator

from sqlalchemy.orm import Session

from core.checks import Problem
from core.llm_client import ModelReply
from core.review.state import review_of
from core.sheets.pieces import split_into_pieces
from core.sheets.sorter import sorted_by
from db.guides import Phones
from db.models import Statement, make_engine, migrate
from ingestion.sheet_importer import ClinicSheet, add_pasted_sheet
from tests.evals.sheets.cases import Sheet

_PHONES = Phones("402-555-0136", "402-555-0137")


@dataclass(frozen=True)
class Draft:
    lines: tuple[Statement, ...]
    problems: tuple[Problem, ...]  # that the review page opens with


@contextmanager
def empty_database() -> Iterator[Session]:
    with TemporaryDirectory() as folder:
        engine = make_engine(f"sqlite:///{folder}/guides.db")
        migrate(engine)
        with Session(engine) as session:
            yield session
        engine.dispose()


def draft_of(session: Session, sheet: Sheet, reply: ModelReply) -> Draft:
    result = sorted_by(reply, split_into_pieces(sheet.text))
    guide = add_pasted_sheet(session, ClinicSheet(sheet.surgery, _PHONES, sheet.text), result)
    [version] = guide.versions
    return Draft(tuple(version.statements), tuple(review_of(version, date.today()).open_problems))
