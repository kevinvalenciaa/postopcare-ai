"""Six drafts whose lines were compared with their passages one by one, and what the others cost.

    python -m tests.evals.drafts    prints each line, its passage and what is wrong with it

The drafts and their marks are in sets/real_guides.json: a line that differs from its passage is a
mistake there. drafts.json says which drafts were compared, and has the tokens and seconds of each.
No command can repeat the comparing. This one shows what was compared, without a key.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional

from core.llm_client import ModelReply
from db.models import Origin, Statement
from tests.evals.cases import Case, Fault, Sort, read_cases
from tests.evals.prices import dollars_for

_ANSWERS = Path(__file__).parent / "drafts.json"


@dataclass(frozen=True)
class Answer:
    """What one draft took, before its AI check."""

    guide: str
    seconds: float
    dollars: Optional[float]


@dataclass(frozen=True)
class Drafted:
    date: str
    model: str
    prompt: str
    compared: tuple[Case, ...]
    answers: tuple[Answer, ...]


@dataclass(frozen=True)
class ComparedLine:
    guide: str
    line: Statement
    mistake: Optional[Fault]


def read_drafted() -> Drafted:
    raw = json.loads(_ANSWERS.read_text(encoding="utf-8"))
    guides = {case.id: case for case in read_cases("real_guides")}
    return Drafted(
        date=raw["date"],
        model=raw["model"],
        prompt=raw["prompt"],
        compared=tuple(guides[id] for id in raw["compared_line_by_line"]),
        answers=tuple(_answer(answer, raw["model"]) for answer in raw["answers"]),
    )


def _answer(raw: dict, model: str) -> Answer:
    reply = ModelReply("", model, raw["tokens_in"], raw["tokens_out"])
    return Answer(raw["guide"], raw["seconds"], dollars_for(model, [reply]))


def compared_lines(drafted: Drafted) -> Iterator[ComparedLine]:
    """Without the lines that come from the app's own list, which have no passage."""
    for case in drafted.compared:
        mistakes = {id(fault.lines[0]): fault for fault in case.faults if fault.sort is Sort.differs}
        for line in case.version.statements:
            if line.origin is Origin.source:
                yield ComparedLine(case.id, line, mistakes.get(id(line)))


def main() -> None:
    lines = list(compared_lines(read_drafted()))
    for each in lines:
        print(f"{each.guide}\n  Line:    {each.line.text}\n  Passage: {each.line.quote}")
        if each.mistake:
            print(f"  WRONG:   {each.mistake.why}")
    wrong = sum(each.mistake is not None for each in lines)
    print(f"\n{wrong} of {len(lines)} lines differ from their passage.")


if __name__ == "__main__":
    main()
