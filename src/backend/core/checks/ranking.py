"""The order a clinician sees problems in: when to get help, medicines, limits, then the rest."""

from __future__ import annotations

from enum import IntEnum
from typing import Iterable

from core.checks.findings import Kind, Problem
from core.checks.missing_topics import PHONE_NUMBERS
from core.checks.warning_signs import TOPICS_WITH_SIGNS
from db.models import ActionLevel, Statement, Topic


class _Risk(IntEnum):
    getting_help = 0
    medicines = 1
    limits = 2
    the_rest = 3


_LIMITS = {Topic.lifting, Topic.driving, Topic.showering, Topic.activity, Topic.work}
_WARNINGS = {ActionLevel.call_911, ActionLevel.call_clinic}
_KINDS = list(Kind)


def riskiest_first(problems: Iterable[Problem]) -> tuple[Problem, ...]:
    return tuple(sorted(problems, key=_rank))


def _rank(problem: Problem) -> tuple[int, int, int, str]:
    """Ends with the key, so the order never depends on which rule ran first."""
    first_line = min((line.position for line in problem.lines), default=-1)
    return _risk(problem), first_line, _KINDS.index(problem.kind), problem.key


def _risk(problem: Problem) -> _Risk:
    is_about_a_phone = problem.missing == PHONE_NUMBERS or problem.kind is Kind.other_number
    is_a_missing_sign = problem.missing_level in _WARNINGS or problem.missing in TOPICS_WITH_SIGNS
    if is_about_a_phone or is_a_missing_sign:
        return _Risk.getting_help
    if problem.missing:
        may_be_a_limit = problem.sheet_rows or problem.missing in _LIMITS
        return _Risk.limits if may_be_a_limit else _Risk.the_rest
    least = _Risk.limits if problem.sheet_rows else _Risk.the_rest
    return min(least, *(_risk_of(line) for line in problem.lines))


def _risk_of(line: Statement) -> _Risk:
    if line.action_level in _WARNINGS:
        return _Risk.getting_help
    if line.topic in (Topic.medicines, Topic.pain):
        return _Risk.medicines
    return _Risk.limits if line.topic in _LIMITS else _Risk.the_rest
