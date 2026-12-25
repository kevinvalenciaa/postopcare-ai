"""What every guide endpoint needs."""

from __future__ import annotations

from typing import Annotated, Iterator

from fastapi import Depends
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel
from sqlalchemy.orm import Session

from db.models import get_session


class CamelModel(BaseModel):
    """snake_case here, camelCase in the JSON."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


def _open_session() -> Iterator[Session]:
    with get_session() as session:
        yield session


DatabaseSession = Annotated[Session, Depends(_open_session)]
