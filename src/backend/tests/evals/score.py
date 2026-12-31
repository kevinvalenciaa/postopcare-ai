"""Count which mistakes the rules and the AI check find, and which good lines they flag."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from functools import partial
from itertools import filterfalse

from core.ai_check.problems import problems_found_by_ai
from core.ai_check.record import AiCheck
from core.checks import Kind, Problem
from core.checks.rules import check_guide
from db.models import Statement
from tests.evals.cases import Case, Fault, Sort

_ABOUT_THE_BASIS = {
    Kind.changed_number,
    Kind.dropped_dont,
    Kind.lost_words,
    Kind.medicine,
    Kind.mixed_sides,
    Kind.source_rights,
    Kind.warning_level,
    Kind.other_meaning,
    Kind.left_out_part,
    Kind.wrong_heading,
}
_ABOUT_A_MEASURE = {Kind.vague, Kind.counts_from_today}
# A line that lost its limit both differs from its basis and is vague, so either one shows it.
_FITS = {
    Sort.differs: _ABOUT_THE_BASIS | _ABOUT_A_MEASURE,
    Sort.vague: _ABOUT_THE_BASIS | _ABOUT_A_MEASURE,
    Sort.contradiction: {Kind.contradiction},
}
_CLAIMS_A_MISTAKE = _ABOUT_THE_BASIS | _ABOUT_A_MEASURE | {Kind.contradiction}


@dataclass(frozen=True)
class Score:
    planted: tuple[Fault, ...]
    by_rules: tuple[Fault, ...]
    by_ai: tuple[Fault, ...]
    right_findings_by_ai: tuple[Problem, ...]
    false_alarms: tuple[Problem, ...]  # that flag no line with a mistake

    @property
    def missed(self) -> list[Fault]:
        return [each for each in self.planted if each not in (*self.by_rules, *self.by_ai)]

    @property
    def caught(self) -> int:
        return len(self.planted) - len(self.missed)

    @property
    def false_alarms_by_ai(self) -> list[Problem]:
        return [problem for problem in self.false_alarms if problem.ai_finding]

    @property
    def false_alarms_by_rules(self) -> list[Problem]:
        return [problem for problem in self.false_alarms if not problem.ai_finding]


def score(case: Case, check: AiCheck | None) -> Score:
    version = case.version
    version.ai_check = check.to_store() if check else None
    rules = [
        problem
        for problem in check_guide(version, None, date.today()).problems
        if problem.kind in _CLAIMS_A_MISTAKE
    ]
    ai = problems_found_by_ai(version, rules)
    faulty = [line for fault in case.faults for line in fault.lines]
    is_right = partial(_touches, faulty)
    return Score(
        planted=case.faults,
        by_rules=tuple(fault for fault in case.faults if _is_caught(fault, rules)),
        by_ai=tuple(fault for fault in case.faults if _is_caught(fault, ai)),
        right_findings_by_ai=tuple(filter(is_right, ai)),
        false_alarms=tuple(filterfalse(is_right, [*rules, *ai])),
    )


def _touches(lines: list[Statement], problem: Problem) -> bool:
    return not _only_asks_for_a_call(problem) and any(line in lines for line in problem.lines)


def _is_caught(fault: Fault, problems: list[Problem]) -> bool:
    return any(_catches(problem, fault) for problem in problems)


def _catches(problem: Problem, fault: Fault) -> bool:
    return (
        not _only_asks_for_a_call(problem)
        and problem.kind in _FITS[fault.sort]
        and all(line in problem.lines for line in fault.lines)
    )


def _only_asks_for_a_call(problem: Problem) -> bool:
    """Whether it asks if rows of the sheet belong to the "Call us" above them.

    One question can name many lines, so it says nothing about another mistake in one of them.
    No guide here has such a row that is a reason to call, so each question is a false alarm.
    """
    return problem.kind is Kind.warning_level and problem.sheet_rows is not None
