"""Say what the app made of each pasted text, and where that differs from the right answers."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from typing import Any, Iterator

from core.ai_check.shown import seen_key
from core.sheets.recognizer import kind_in
from tests.evals.prices import dollars_for, in_all
from tests.evals.sheets.answers import KeptAnswers, TimedReply
from tests.evals.sheets.cases import Sheet, is_a_recovery_sheet
from tests.evals.sheets.pasted import Draft
from tests.evals.sheets.score import SERIOUS, Difference, Score

_ROW = "{:<28} {:>7} {:>6} {:>7} {:>8} {:>6} {:>6} {:>8} {:>8}"
_COLUMNS = ("sheet", "advice", "help", "don'ts", "serious", "other", "same", "seconds", "$")


@dataclass(frozen=True)
class Pasted:
    """One text, with what each paste of it gave."""

    sheet: Sheet
    answers: KeptAnswers
    drafts: list[Draft]
    scores: list[Score]

    @property
    def is_sorted_the_same(self) -> bool:
        """The same words under the same heading in each paste, whatever topic they are filed in."""
        first, *others = [set(map(seen_key, draft.lines)) for draft in self.drafts]
        return all(other == first for other in others)

    @property
    def differences(self) -> dict[Difference, list[int]]:
        """Each with the pastes it was in, counted from 1."""
        found: dict[Difference, list[int]] = defaultdict(list)
        for paste, score in enumerate(self.scores, start=1):
            for difference in score.differences:
                found[difference].append(paste)
        return found


def report_on(pasted: list[Pasted]) -> str:
    return "\n".join([*_table(pasted), *_all_differences(pasted)])


def record_of(pasted: Pasted) -> dict[str, Any]:
    """What results/ keeps of a text. Every count can be looked up there."""
    return {
        "name": pasted.sheet.name,
        "surgery": pasted.sheet.surgery,
        "is_a_recovery_sheet": is_a_recovery_sheet(pasted.sheet),
        "recognized_as": [kind_in(paste.recognized.reply) for paste in pasted.answers.pastes],
        "advice": [asdict(score.advice) for score in pasted.scores],
        "reasons_to_get_help": [asdict(score.reasons_to_get_help) for score in pasted.scores],
        "donts": [asdict(score.donts) for score in pasted.scores],
        "is_sorted_the_same": pasted.is_sorted_the_same,
        "differences": [
            {
                "mistake": difference.mistake,
                "is_serious": difference.mistake in SERIOUS,
                "advice": difference.advice,
                "line": difference.line,
                "stands_under": difference.stands_under,
                "has_a_problem": difference.has_a_problem,
                "pastes": pastes,
            }
            for difference, pastes in pasted.differences.items()
        ],
        "recognizing": [_cost_of(paste.recognized) for paste in pasted.answers.pastes],
        "sorting": [_cost_of(paste.sorted) for paste in pasted.answers.pastes],
    }


def _cost_of(timed: TimedReply) -> dict[str, Any]:
    return {
        "seconds": timed.seconds,
        "dollars": dollars_for(timed.reply.model, [timed.reply]),
    }


def _table(pasted: list[Pasted]) -> Iterator[str]:
    yield _ROW.format(*_COLUMNS)
    for each in pasted:
        differences = [d for score in each.scores for d in score.differences]
        serious = sum(difference.mistake in SERIOUS for difference in differences)
        sorting = [_cost_of(paste.sorted) for paste in each.answers.pastes]
        yield _ROW.format(
            each.sheet.name,
            each.scores[0].advice.pieces,
            each.scores[0].reasons_to_get_help.pieces,
            each.scores[0].donts.pieces,
            serious,
            len(differences) - serious,
            "yes" if each.is_sorted_the_same else "no",
            f"{max(cost['seconds'] for cost in sorting):.1f}",
            in_all([cost["dollars"] for cost in sorting]),
        )


def _all_differences(pasted: list[Pasted]) -> Iterator[str]:
    yield "\nWhat differs from the right answers, with the pastes it was in"
    for each in pasted:
        for difference, pastes in each.differences.items():
            numbers = ", ".join(map(str, pastes))
            yield f"- {each.sheet.name}, {difference.mistake} ({numbers}): {difference.advice}"
