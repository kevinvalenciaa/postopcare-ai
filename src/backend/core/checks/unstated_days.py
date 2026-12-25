"""A line may only be tied to days that its own words give.

The patient page turns a line's days into dates, so nobody approved a date that isn't in the words.
"""

from __future__ import annotations

from typing import Iterator

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.quantities import Measure


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for line in guide.lines:
        days = _days_shown(line)
        if days and not _gives_a_time(line):
            yield Problem(
                key=key_for(Kind.unstated_days, words_key(line.text), words_key(days)),
                kind=Kind.unstated_days,
                message=f"This line is shown {days}, but its words give no time.",
                needs=(Need.days_after_surgery,),
                lines=(line.statement,),
                passages=guide.passages_about(line.text),
            )


def _gives_a_time(line: Line) -> bool:
    """A blank may be where the time goes, and it is already reported."""
    return line.has_blank or any(q.measure is Measure.time for q in line.quantities)


def _days_shown(line: Line) -> str:
    """Empty if the line is shown from the day of surgery on, with no end."""
    first, last = line.statement.first_day or 0, line.statement.last_day
    if last is not None:
        return f"from day {first} to day {last}"
    return f"from day {first}" if first > 0 else ""
