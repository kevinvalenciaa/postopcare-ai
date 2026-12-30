"""What the model sends back: numbers and labels, never text."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from db.models import ActionLevel, Topic


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SortedLine(_Strict):
    pieces: list[int]
    topic: Topic
    action_level: ActionLevel


class SortReply(_Strict):
    lines: list[SortedLine]
    left_out: list[int]
