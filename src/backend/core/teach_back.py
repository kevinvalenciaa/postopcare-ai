"""What a guide answers to the questions that staff ask before a patient leaves."""

from __future__ import annotations

from typing import Iterable

from core.patient_groups import LineGroup, group_of
from core.wording import donts
from db.models import Statement

_DAYS_IN_WEEK = 7


def reasons_to_call_us(lines: Iterable[Statement]) -> list[Statement]:
    return [line for line in lines if group_of(line) is LineGroup.call_clinic]


def reasons_to_call_911(lines: Iterable[Statement]) -> list[Statement]:
    return [line for line in lines if group_of(line) is LineGroup.call_911]


def ruled_out_this_week(lines: Iterable[Statement]) -> list[Statement]:
    return [line for line in lines if _rules_something_out_this_week(line)]


def _rules_something_out_this_week(line: Statement) -> bool:
    first_day = line.first_day or 0
    match group_of(line):
        case LineGroup.avoid:
            return first_day < _DAYS_IN_WEEK
        case LineGroup.do | LineGroup.medicines:
            # "Take it as prescribed. Don't drive on it", or something that has to wait.
            return bool(donts(line.text)) or first_day > 0
        case _:
            return False
