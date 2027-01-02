"""A line that only names a symptom, such as "Black stools".

On the sheet it stood below a heading that nothing here knows, such as "Report" or "Side effects".
Among the things to do, it doesn't tell patients whether to call. So the reviewer is asked.
"""

from __future__ import annotations

import re
from typing import Iterator

from core.action_words import says_it_is_normal
from core.cases import is_a_command
from core.checks import unclear_help, warning_signs
from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide, Line
from core.checks.mixed_sides import what_is_mixed
from core.checks.sure_advice import is_surely_advice
from core.possible_help import names_a_helper
from core.symptoms import only_names_a_symptom
from core.wording import sentences
from db.models import ActionLevel

_NAMES_A_CASE = re.compile(r"\b(?:if|when)\b", re.IGNORECASE)
_WHAT_TO_EXPECT = re.compile(r"\bwhat to expect\b", re.IGNORECASE)


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for line in guide.lines:
        if _is_a_bare_symptom(line) and not _is_asked_about(line, guide):
            yield _question(line, guide)


def _is_a_bare_symptom(line: Line) -> bool:
    has_its_own_answer = line.level is not ActionLevel.none or says_it_is_normal(line.text)
    if has_its_own_answer or line.is_drug_label:  # a label names the risks of the drug
        return False
    return any(map(_is_one, _items_of(line.text)))


def _items_of(text: str) -> list[str]:
    """ "Fainting" in "Side effects: Fainting", and each row below "Side effects:"."""
    heading, *items = re.split(r":\s", text)
    if items and (_WHAT_TO_EXPECT.search(heading) or _says_what_to_do(heading)):
        return []
    return [row for item in items or [text] for row in item.split("\n")]


def _says_what_to_do(heading: str) -> bool:
    """ "Stop and rest if you:", unlike "Tell your nurse if you:"."""
    names_a_case = _NAMES_A_CASE.search(heading) is not None
    return names_a_case and is_a_command(heading) and not names_a_helper(heading)


def _is_one(item: str) -> bool:
    return only_names_a_symptom(item) and not any(map(is_surely_advice, sentences(item)))


def _is_asked_about(line: Line, guide: CheckedGuide) -> bool:
    """Whether another question already leads to the same line and the same answer."""
    return bool(
        warning_signs.asks_about(line, guide)
        or unclear_help.possible_reason_to_call(line)
        or what_is_mixed(line.text, line.level)
    )


def _question(line: Line, guide: CheckedGuide) -> Problem:
    return Problem(
        key=key_for(Kind.warning_level, "bare", words_key(line.text)),
        kind=Kind.warning_level,
        message="This line names a symptom, but it doesn’t say what the patient should do.",
        needs=(Need.action,),
        lines=(line.statement,),
        passages=guide.passages_about(line.text),
        words=(line.text,),
    )
