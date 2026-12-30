"""Tell the reviewer when published sources answer a question differently, and show those first."""

from __future__ import annotations

from dataclasses import replace
from typing import Optional

from core.checks.findings import Problem, SourcePassage
from core.checks.guide import source_passage
from core.checks.subjects import subjects_of_topic
from ingestion.source_importer import Disagreement, Packet, Passage


def with_disagreement(problem: Problem, packet: Optional[Packet]) -> Problem:
    disagreement = _disagreement_about(problem, packet) if packet else None
    if disagreement is None:
        return problem
    first = [
        _as_shown(passage, disagreement, problem) for passage in disagreement.passages
    ]
    others = [passage for passage in problem.passages if passage not in first]
    return replace(
        problem, disagreement=disagreement.question, passages=(*first, *others)
    )


def _disagreement_about(problem: Problem, packet: Packet) -> Optional[Disagreement]:
    return next(
        (each for each in packet.disagreements if _is_about(problem, each)), None
    )


def _is_about(problem: Problem, disagreement: Disagreement) -> bool:
    if not problem.lines:
        return problem.missing == disagreement.topic
    # The topic of a line isn't enough. Baths are filed under showering, but sources that disagree
    # about the first shower say nothing about the first bath.
    is_on_topic = disagreement.topic in {line.topic for line in problem.lines}
    return is_on_topic and any(
        _shown(passage, problem) for passage in disagreement.passages
    )


def _shown(passage: Passage, problem: Problem) -> Optional[SourcePassage]:
    """The passage among those that the problem already has."""
    return next(
        (
            shown
            for shown in problem.passages
            if (shown.source.url, shown.text) == (passage.source.url, passage.text)
        ),
        None,
    )


def _as_shown(
    passage: Passage, disagreement: Disagreement, problem: Problem
) -> SourcePassage:
    return _shown(passage, problem) or source_passage(
        passage, subjects_of_topic(disagreement.topic)
    )
