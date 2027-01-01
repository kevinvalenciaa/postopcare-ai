"""What is left to do in a draft. Worked out again after every change, and never stored."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterator, Optional

from core.ai_check.problems import problems_found_by_ai
from core.checks import Findings, Problem
from core.checks.ranking import riskiest_first
from core.review.confirmations import TopicStep, steps_of
from core.review.decisions import (
    decision_on,
    is_left_out,
    kept_as,
    left_out_key,
    suggestion_key,
    with_the_unanswered,
)
from core.review.kept_checks import check_guide
from core.wording import same_words
from db.models import Choice, GuideVersion, ReviewDecision, Statement
from ingestion.source_importer import Packet, SuggestedLine, packet_for


@dataclass(frozen=True)
class Suggestion:
    """A line the sheet doesn't cover. Unanswered, it stays out of the guide."""

    key: str
    line: SuggestedLine
    added_as: Optional[Statement]
    skipped: Optional[ReviewDecision]


@dataclass(frozen=True)
class Review:
    draft: GuideVersion
    findings: Findings  # by the rules alone
    open_problems: tuple[Problem, ...]
    suggestions: tuple[Suggestion, ...]
    steps: tuple[TopicStep, ...]  # a drafted guide only: its topics, each with what is left to do
    decisions: tuple[ReviewDecision, ...]  # the ones that still settle something

    @property
    def is_settled(self) -> bool:
        return not self.open_problems and all(step.is_confirmed for step in self.steps)


def review_of(draft: GuideVersion, today: date) -> Review:
    packet = packet_for(draft.guide.surgery_id)
    findings = check_guide(draft, packet, today)
    suggestions = tuple(_suggestions(draft, packet)) if packet else ()
    problems = riskiest_first(
        [*findings.problems, *problems_found_by_ai(draft, findings.problems)]
    )
    kept = {problem.key for problem in problems if _is_kept(draft, problem)}
    skipped = {suggestion.key for suggestion in suggestions if suggestion.skipped}
    left_out = {left_out_key(each) for problem in problems for each in problem.left_out}
    open_problems = tuple(
        with_the_unanswered(problem, draft) for problem in problems if problem.key not in kept
    )
    steps = steps_of(draft, open_problems)
    confirmed = {step.confirmed.key for step in steps if step.confirmed}
    return Review(
        draft=draft,
        findings=findings,
        open_problems=open_problems,
        suggestions=suggestions,
        steps=steps,
        decisions=tuple(
            each for each in draft.decisions if each.key in kept | skipped | left_out | confirmed
        ),
    )


def _is_kept(draft: GuideVersion, problem: Problem) -> bool:
    if problem.left_out:
        return all(is_left_out(draft, passage) for passage in problem.left_out)
    decision, choice = decision_on(draft, problem.key), kept_as(problem)
    return decision is not None and choice is not None and decision.choice is choice


def _suggestions(draft: GuideVersion, packet: Packet) -> Iterator[Suggestion]:
    """The lines to offer, and the ones already added, in the packet's order."""
    offered = packet.lines_to_offer(line.text for line in draft.statements)
    for line in packet.suggested_lines:
        added_as = next((each for each in draft.statements if _is_from(each, line)), None)
        if added_as or line in offered:
            key = suggestion_key(line)
            decision = decision_on(draft, key)
            is_skipped = added_as is None and decision and decision.choice is Choice.skipped
            yield Suggestion(key, line, added_as, decision if is_skipped else None)


def _is_from(statement: Statement, line: SuggestedLine) -> bool:
    return (
        statement.quote is not None
        and same_words(statement.quote, line.passage.text)
        and same_words(statement.text, line.text)
    )
