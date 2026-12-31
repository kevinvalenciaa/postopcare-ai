"""What a reviewer settles without changing a line: a problem kept, or a suggested line skipped.

A decision holds as long as the draft still has a problem with its key. The drafted lines that a
reviewer confirmed are in core/review/confirmations.py.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Optional

from core.checks import Kind, Problem
from core.checks.findings import LeftOut, words_key
from core.checks.missing_topics import PHONE_NUMBERS
from db.guides import wording_is_allowed
from db.models import Choice, GuideVersion, ReviewDecision, utc_now
from ingestion.source_importer import SuggestedLine

_SETTLED_BY_A_CHANGE_ONLY = {Kind.blank, Kind.mixed_sides, Kind.quote, Kind.source_rights}
_CHOICES = {
    Kind.contradiction: Choice.both_right,
    Kind.no_source: Choice.own_rule,
}


def kept_as(problem: Problem) -> Optional[Choice]:
    """What keeping a problem means. None if only a change can settle it."""
    if problem.kind in _SETTLED_BY_A_CHANGE_ONLY or problem.missing == PHONE_NUMBERS:
        return None
    if problem.left_out:
        return None  # each passage has an answer of its own
    if not all(map(wording_is_allowed, problem.lines)):
        return None
    if problem.missing:
        return Choice.not_needed
    return _CHOICES.get(problem.kind, Choice.as_it_is)


def suggestion_key(line: SuggestedLine) -> str:
    return f"suggestion:{words_key(line.text)}"


def left_out_key(passage: LeftOut) -> str:
    return f"left_out:{words_key(passage.text)}"


def is_left_out(draft: GuideVersion, passage: LeftOut) -> bool:
    return decision_on(draft, left_out_key(passage)) is not None


def with_the_unanswered(problem: Problem, draft: GuideVersion) -> Problem:
    """Without the passages that the reviewer left out on purpose."""
    unanswered = (each for each in problem.left_out if not is_left_out(draft, each))
    return replace(problem, left_out=tuple(unanswered))


def keep(draft: GuideVersion, problem: Problem) -> None:
    _decide(draft, problem.key, kept_as(problem), about=problem.message)


def skip(draft: GuideVersion, line: SuggestedLine) -> None:
    _decide(draft, suggestion_key(line), Choice.skipped, about=line.text)


def leave_out(draft: GuideVersion, passage: LeftOut) -> None:
    _decide(draft, left_out_key(passage), Choice.left_out, about=passage.text)


def withdraw_decision(draft: GuideVersion, key: str) -> None:
    decision = decision_on(draft, key)
    if decision:
        draft.decisions.remove(decision)


def decision_on(draft: GuideVersion, key: str) -> Optional[ReviewDecision]:
    return next((each for each in draft.decisions if each.key == key), None)


def _decide(draft: GuideVersion, key: str, choice: Choice, about: str) -> None:
    """The last choice counts. Each key has one row, for the same problem can ask for another."""
    decision = decision_on(draft, key)
    if decision is None:
        decision = ReviewDecision(key=key)
        draft.decisions.append(decision)
    decision.choice, decision.about = choice, about
    decision.decided_at = utc_now()
