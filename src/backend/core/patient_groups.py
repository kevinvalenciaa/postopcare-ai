"""The heading that patients see a line under."""

from __future__ import annotations

from enum import StrEnum, auto

from core.avoid_rule import is_avoid_line
from db.models import ActionLevel, Statement, Topic


class LineGroup(StrEnum):
    call_911 = auto()
    call_clinic = auto()
    normal = auto()
    do = auto()
    avoid = auto()
    medicines = auto()


def group_of(statement: Statement) -> LineGroup:
    if statement.action_level is not ActionLevel.none:
        return LineGroup(statement.action_level)
    if statement.topic is Topic.medicines:
        return LineGroup.medicines
    return LineGroup.avoid if is_avoid_line(statement.text) else LineGroup.do
