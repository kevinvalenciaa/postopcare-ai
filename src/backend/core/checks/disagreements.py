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
    topics = {problem.missing, *(line.topic for line in problem.lines)}
    return next((each for each in packet.disagreements if each.topic in topics), None)


def _as_shown(passage: Passage, disagreement: Disagreement, problem: Problem) -> SourcePassage:
    for shown in problem.passages:
        if (shown.source.url, shown.text) == (passage.source.url, passage.text):
            return shown
    return source_passage(passage, subjects_of_topic(disagreement.topic))
