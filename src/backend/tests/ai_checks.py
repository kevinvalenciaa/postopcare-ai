"""What the fake model finds when it checks a guide: a few mistakes that no rule sees."""

from __future__ import annotations

import json
import re
from typing import Any, Iterator, Optional

VAGUE = "Don’t overdo it at home."
CONTRADICTING = ("Keep the bandage on until your visit.", "Change the bandage each morning.")
HALF_A_DONT = "Do: not put cream near the wound."  # with a phone line between "Do" and "not"
MAKES_IT_FAIL = "A sheet that no model can check."

_SHOWN_LINE = re.compile(
    r"^\[(?P<number>\d+)\] under “[^”]+”: (?P<text>.*?)\nBasis: ", re.MULTILINE | re.DOTALL
)


def mistake(
    kind: str,
    words: str,
    other_words: Optional[str] = None,
    other_line: Optional[int] = None,
    belongs_under: Optional[str] = None,
) -> dict[str, Any]:
    return {
        "kind": kind,
        "words": words,
        "other_line": other_line,
        "other_words": other_words,
        "belongs_under": belongs_under,
    }


def reply_with(mistakes: dict[int, list[dict[str, Any]]], line_count: int) -> str:
    """An answer about every line, with these mistakes by the number of their line."""
    return reply_about_some_lines({**dict.fromkeys(range(1, line_count + 1), []), **mistakes})


def reply_about_some_lines(mistakes: dict[int, list[dict[str, Any]]]) -> str:
    return json.dumps(
        {"lines": [{"line": number, "mistakes": found} for number, found in mistakes.items()]}
    )


def lines_in(sent: str) -> dict[int, str]:
    return {int(line["number"]): line["text"] for line in _SHOWN_LINE.finditer(sent)}


def answer_about(sent: str) -> str:
    lines = lines_in(sent)
    mistakes = {number: list(_mistakes_in(text, lines)) for number, text in lines.items()}
    return reply_with(mistakes, len(lines))


def _mistakes_in(text: str, lines: dict[int, str]) -> Iterator[dict[str, Any]]:
    if text == VAGUE:
        yield mistake("vague", "Don’t overdo it")
    if text == HALF_A_DONT:
        yield mistake("left_out", "Do: not put cream", "not put cream near the wound")
    first, second = CONTRADICTING
    if text == first:
        for number in (number for number, other in lines.items() if other == second):
            yield mistake("contradiction", "until your visit", "each morning", number)
