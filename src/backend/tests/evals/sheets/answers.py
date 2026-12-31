"""Ask the model about a sheet, and keep what it answered, so that it can be counted again."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Callable

from core.llm_client import ModelReply
from core.sheets.pieces import split_into_pieces
from core.sheets.recognizer import ask_what_it_is
from core.sheets.sorter import ask_to_sort
from tests.evals.sheets.cases import Sheet

_KEPT = Path(__file__).parent / "kept"


@dataclass(frozen=True)
class TimedReply:
    reply: ModelReply
    seconds: float


@dataclass(frozen=True)
class Answers:
    """What one paste asks for: is it a recovery sheet, and which pieces make up each line?"""

    recognized: TimedReply
    sorted: TimedReply


@dataclass(frozen=True)
class KeptAnswers:
    day: date
    pastes: list[Answers]


def ask_about(sheet: Sheet) -> Answers:
    pieces = split_into_pieces(sheet.text)
    return Answers(
        recognized=_timed(lambda: ask_what_it_is(sheet.text)),
        sorted=_timed(lambda: ask_to_sort(pieces)),
    )


def _timed(ask: Callable[[], ModelReply]) -> TimedReply:
    started = time.monotonic()
    reply = ask()
    return TimedReply(reply, round(time.monotonic() - started, 1))


def keep(sheet: Sheet, day: date, pastes: list[Answers]) -> None:
    kept = {"date": day.isoformat(), "pastes": [asdict(paste) for paste in pastes]}
    text = json.dumps(kept, ensure_ascii=False, indent=1)
    _path_for(sheet).write_text(text + "\n", encoding="utf-8")


def kept_for(sheet: Sheet) -> KeptAnswers:
    kept = json.loads(_path_for(sheet).read_text(encoding="utf-8"))
    pastes = [
        Answers(recognized=_reply(paste["recognized"]), sorted=_reply(paste["sorted"]))
        for paste in kept["pastes"]
    ]
    return KeptAnswers(date.fromisoformat(kept["date"]), pastes)


def _path_for(sheet: Sheet) -> Path:
    return _KEPT / f"{sheet.name}.json"


def _reply(kept: dict) -> TimedReply:
    return TimedReply(ModelReply(**kept["reply"]), kept["seconds"])
