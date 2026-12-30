"""What the model sends back about a surgery's pages: numbers, labels and wordings, no quotes."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict

from db.models import ActionLevel, Topic


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProposedLine(_Strict):
    pieces: list[int]
    topic: Topic
    action_level: ActionLevel
    wording: Optional[str]  # null: the pieces word for word


class DraftReply(_Strict):
    lines: list[ProposedLine]
