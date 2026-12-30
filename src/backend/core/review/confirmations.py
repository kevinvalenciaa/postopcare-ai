"""Confirm a drafted guide's lines, one topic at a time.

A pasted sheet is the clinic's own text, but nobody has ever read a draft. So a person has to say of
every topic that its lines say what their passages say. What the reviewer wrote needs no
confirmation, and a line that comes back or changes topic needs a new one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from core.checks import Problem
from core.checks.missing_topics import PHONE_NUMBERS
from core.drafting.record import drafting_of, line_key
from core.review.decisions import decision_on
from db.models import (
    Choice,
    GuideVersion,
    Origin,
    ReviewDecision,
    Statement,
    Topic,
    utc_now,
)


@dataclass(frozen=True)
class TopicStep:
    """All that a reviewer has to do on one topic, so that nobody goes through it twice."""

    topic: Topic
    problems: tuple[Problem, ...]  # the open ones
    lines: tuple[Statement, ...]  # the ones to confirm
    confirmed: Optional[ReviewDecision]

    @property
    def is_confirmed(self) -> bool:
        return self.confirmed is not None or not self.lines

    @property
    def statement(self) -> str:
        """What the reviewer confirms."""
        sourced = sum(line.origin is Origin.source for line in self.lines)
        parts = [
            f"{_these(sourced)} what {'its source says' if sourced == 1 else 'their sources say'}"
            if sourced
            else "",
            _fits_our_patients(len(self.lines) - sourced, is_first=not sourced),
        ]
        return ", and ".join(filter(None, parts))


def _these(count: int) -> str:
    return "This line says" if count == 1 else f"These {count} lines say"


def _fits_our_patients(count: int, is_first: bool) -> str:
    """For the app's own lines, which have no source."""
    if not count:
        return ""
    if is_first:
        lines = "This line is" if count == 1 else f"These {count} lines are"
    else:
        lines = (
            "the line without one is" if count == 1 else f"the {count} without one are"
        )
    return f"{lines} right for our patients"


def steps_of(
    draft: GuideVersion, open_problems: tuple[Problem, ...]
) -> tuple[TopicStep, ...]:
    """The topics of a drafted guide that have something to settle or confirm."""
    drafting = drafting_of(draft)
    if drafting is None:
        return ()
    unread = [
        line
        for line in draft.statements
        if line.origin in (Origin.source, Origin.fixed_list)
        and line_key(line.text) in drafting.line_keys
    ]
    steps = (
        _step(
            draft,
            topic,
            tuple(problem for problem in open_problems if topic_of(problem) is topic),
            tuple(line for line in unread if line.topic is topic),
        )
        for topic in Topic
    )
    return tuple(step for step in steps if step.problems or step.lines)


def _step(
    draft: GuideVersion,
    topic: Topic,
    problems: tuple[Problem, ...],
    lines: tuple[Statement, ...],
) -> TopicStep:
    decision = decision_on(draft, _key(topic))
    read = set(decision.confirmed_lines or ()) if decision else set()
    is_confirmed = bool(lines) and _keys(lines) <= read
    return TopicStep(topic, problems, lines, decision if is_confirmed else None)


def topic_of(problem: Problem) -> Optional[Topic]:
    """None for the phone numbers, which are in no topic."""
    if problem.missing:
        return None if problem.missing == PHONE_NUMBERS else Topic(problem.missing)
    return problem.lines[0].topic


def confirm(draft: GuideVersion, step: TopicStep) -> None:
    decision = decision_on(draft, _key(step.topic))
    if decision is None:
        decision = ReviewDecision(key=_key(step.topic), choice=Choice.confirmed)
        draft.decisions.append(decision)
    decision.about = step.statement
    decision.confirmed_lines = sorted(_keys(step.lines))
    decision.decided_at = utc_now()


def _key(topic: Topic) -> str:
    return f"confirmed:{topic}"


def _keys(lines: tuple[Statement, ...]) -> set[str]:
    return {line_key(line.text) for line in lines}
