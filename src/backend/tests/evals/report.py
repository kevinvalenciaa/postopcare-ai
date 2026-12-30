"""Say what a check found in guides with known mistakes, guide by guide and in all."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Iterator, Optional

from core.checks import Problem
from db.models import Statement
from tests.evals.cases import Case
from tests.evals.score import Score

_ROW = "{:<30} {:>8} {:>8} {:>8} {:>12} {:>12} {:>8} {:>8}"
_COLUMNS = ("guide", "mistakes", "by rules", "in all", "false: rules", "false: AI", "seconds", "$")


@dataclass(frozen=True)
class Checked:
    case: Case
    score: Score
    seconds: float
    dollars: Optional[float]


def report_on(guides: list[Checked]) -> str:
    return "\n".join([*_table(guides), *_misses(guides), *_false_alarms(guides)])


def record_of(guide: Checked) -> dict[str, Any]:
    """What results/ keeps of a guide. Every count can be looked up there."""
    score = guide.score
    return {
        "id": guide.case.id,
        "surgery": guide.case.version.guide.operation_name,
        "mistakes": len(score.planted),
        "caught_by_rules": len(score.by_rules),
        "caught": score.caught,
        "missed": [
            {"sort": fault.sort, "lines": _each_text(fault.lines), "why": fault.why}
            for fault in score.missed
        ],
        "right_findings_by_ai": list(map(_record_of_problem, score.right_findings_by_ai)),
        "false_alarms": list(map(_record_of_problem, score.false_alarms)),
        "seconds": round(guide.seconds, 1),
        "dollars": guide.dollars,
    }


def _record_of_problem(problem: Problem) -> dict[str, Any]:
    return {
        "found_by": _finder(problem),
        "says": problem.message,
        "lines": _each_text(problem.lines),
    }


def _table(guides: list[Checked]) -> Iterator[str]:
    yield _ROW.format(*_COLUMNS)
    for guide in guides:
        yield _row(guide.case.id, [guide], guide.seconds)
    yield _row("all (seconds: the slowest)", guides, max(guide.seconds for guide in guides))


def _row(name: str, guides: list[Checked], seconds: float) -> str:
    scores = [guide.score for guide in guides]
    costs = [guide.dollars for guide in guides]
    return _ROW.format(
        name,
        sum(len(score.planted) for score in scores),
        sum(len(score.by_rules) for score in scores),
        sum(score.caught for score in scores),
        sum(len(score.false_alarms_by_rules) for score in scores),
        sum(len(score.false_alarms_by_ai) for score in scores),
        f"{seconds:.1f}",
        "?" if None in costs else f"{sum(costs):.4f}",
    )


def _misses(guides: list[Checked]) -> Iterator[str]:
    yield "\nMissed by both"
    for guide in guides:
        for fault in guide.score.missed:
            yield f"- {guide.case.id}, {fault.sort}: {_texts(fault.lines)}\n  {fault.why}"


def _false_alarms(guides: list[Checked]) -> Iterator[str]:
    yield "\nFalse alarms"
    for guide in guides:
        for problem in guide.score.false_alarms:
            yield f"- {guide.case.id}, {_finder(problem)}: {problem.message}"
            yield f"  {_texts(problem.lines)}"


def _finder(problem: Problem) -> str:
    return "AI" if problem.ai_finding else "rule"


def _texts(lines: Iterable[Statement]) -> str:
    return " / ".join(_each_text(lines))


def _each_text(lines: Iterable[Statement]) -> list[str]:
    return [" ".join(line.text.split()) for line in lines]
