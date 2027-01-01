"""What every guide endpoint needs."""

from __future__ import annotations

from datetime import date
from typing import Annotated, Iterator, Optional

from fastapi import Depends
from pydantic import BaseModel, ConfigDict, computed_field
from pydantic.alias_generators import to_camel
from sqlalchemy.orm import Session

from core.guide_days import is_timed_in_hours
from db.guides import begin_reading
from db.models import get_session


class CamelModel(BaseModel):
    """snake_case here, camelCase in the JSON."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class DatedLine(CamelModel):
    """A line, and the days after surgery it applies to."""

    text: str  # exactly as stored
    first_day: Optional[int]
    last_day: Optional[int]

    @computed_field
    @property
    def is_timed_in_hours(self) -> bool:
        """Its words are more exact than its days, so no screen shows the days."""
        return is_timed_in_hours(self.text)


def day_or_month(reviewed_on: Optional[date]) -> Optional[str]:
    """A source packet has the first of the month when the page gives only a month."""
    if reviewed_on is None:
        return None
    return f"{reviewed_on:%Y-%m}" if reviewed_on.day == 1 else reviewed_on.isoformat()


def _open_session() -> Iterator[Session]:
    with get_session() as session:
        yield session


def _open_reading_session() -> Iterator[Session]:
    with get_session() as session:
        begin_reading(session)
        yield session


DatabaseSession = Annotated[Session, Depends(_open_session)]
# For an answer that saves nothing. All of it comes from one state of the database.
ReadingSession = Annotated[Session, Depends(_open_reading_session)]
