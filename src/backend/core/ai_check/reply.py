"""What the model sends back about a guide: numbers, a kind of problem and exact words."""

from __future__ import annotations

from enum import StrEnum, auto
from typing import Optional

from pydantic import BaseModel, ConfigDict

from core.ai_check.shown import Heading


class FindingKind(StrEnum):
    other_meaning = auto()
    left_out = auto()
    wrong_heading = auto()
    contradiction = auto()
    vague = auto()


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReportedMistake(_Strict):
    kind: FindingKind
    words: str  # in the line
    other_line: Optional[int]  # a contradiction only
    other_words: Optional[str]  # in the other line, or else in the basis
    belongs_under: Optional[Heading]  # a wrong heading only


class CheckedLine(_Strict):
    line: int
    mistakes: list[ReportedMistake]


class CheckReply(_Strict):
    """Every line has to be in it, right or wrong. Asked for mistakes only, the model skips lines."""

    lines: list[CheckedLine]
