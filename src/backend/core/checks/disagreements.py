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
    first = [_as_shown(passage, disagreement, problem) for passage in disagreement.passages]
    others = [passage for passage in problem.passages if passage not in first]
    return replace(problem, disagreement=disagreement.question, passages=(*first, *others))


def _disagreement_about(problem: Problem, packet: Packet) -> Optional[Disagreement]:
    return next((each for each in packet.disagreements if _is_about(problem, each)), None)


def _is_about(problem: Problem, disagreement: Disagreement) -> bool:
    """The topic isn't enough. Baths are filed under showering, but sources that disagree about the
    first shower say nothing about the first bath.
    """
    topics = {line.topic for line in problem.lines} or {problem.missing}
    return disagreement.topic in topics and any(
        _shown(passage, problem) or _is_left_out(passage, problem)
        for passage in disagreement.passages
    )


def _is_left_out(passage: Passage, problem: Problem) -> bool:
    return any(
        part.source.url == passage.source.url and part.text in passage.text
        for left_out in problem.left_out
        for part in left_out.passages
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


def _as_shown(passage: Passage, disagreement: Disagreement, problem: Problem) -> SourcePassage:
    about = subjects_of_topic(disagreement.topic)
    return _shown(passage, problem) or source_passage(passage, about)
