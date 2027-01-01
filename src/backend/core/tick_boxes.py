"""Read the boxes of a form: "Driving: ☐ Yes ☑ No" says no, and "☑ Driving ☐ Walking" is unclear.

A tick can mean "allowed" or "not allowed", so only a ticked answer says which one it is.
"""

from __future__ import annotations

import re
from typing import Iterator

from core.avoid_rule import is_avoid_line
from core.clear_questions import asks_if_it_is_ok, may_turn_answers
from core.headings import TIME_WORDS
from core.introductions import TICKS, WORD_CROSSES, WORD_TICKS

# "¨" is Word's empty box in a pasted sheet. Its ticks and crosses come as letters too.
_EMPTY_BOX = r"[☐□❏❑❒◻▢⬜¨\uf0a8\uf06f]\ufe0f?"
_EMPTY = rf"(?:{_EMPTY_BOX}|\[ \]|(?<!\S)\[\](?=\s*\w)|\( \))"
_TICKED_BOX = r"(?:[☑☒]\ufe0f?|\[[xX]\]|\([xX]\))"
_TICKED = rf"(?:{_TICKED_BOX}|[{TICKS}✗✘✕✖❌■◼⬛{WORD_TICKS}{WORD_CROSSES}]\ufe0f?)"
_BOX = rf"(?:{_EMPTY}|{_TICKED})"
_SPACE = r"[^\S\n\t]*+"  # two of these can stand side by side, so each keeps what it has
_NEXT_ROW = rf"{_SPACE}(?:\n{_SPACE})?"
_ANSWER = r"(?:yes|no|n/a|not\s+(?:yet|now)|(?:not\s+)?(?:ok|okay|allowed|permitted|safe))\b"
_IN_FRONT = rf"{_BOX}{_SPACE}{_ANSWER}"
_BEHIND = rf"{_ANSWER}{_SPACE}{_BOX}"
_REST = r"(?:[.,;(]|\s(?:until|till|for|before|after|unless|if|when|while)\b)[^\n]*"
_ANSWERS = re.compile(
    rf"^(?P<question>(?:(?!{_BOX})[^\n\t])*[\w)]){_SPACE}(?P<sign>[:?])?{_NEXT_ROW}"
    rf"(?P<answers>{_IN_FRONT}(?:{_SPACE}[,/|]?{_NEXT_ROW}{_IN_FRONT})+"
    rf"|{_BEHIND}(?:{_SPACE}[,/|]?{_NEXT_ROW}{_BEHIND})+)"
    rf"(?P<rest>{_REST})?{_SPACE}$",
    re.IGNORECASE | re.MULTILINE,
)
# In "Driving: Yes ☐ No ☑ N/A", the boxes belong to the words in front of them.
_ENDS_WITH_AN_ANSWER = re.compile(rf"(?:[:?]\s*{_ANSWER}|\b(?:yes|no|n/a))$", re.IGNORECASE)
_IS_A_HEADING = re.compile(
    rf".*:\s*|\W*(?:{TIME_WORDS}|(?:\w+\s+){{0,3}}(?:restriction|limit|limitation|precaution)s)\W*",
    re.IGNORECASE,
)
_ONE_ANSWER = re.compile(rf"{_IN_FRONT}|{_BEHIND}", re.IGNORECASE)
_SAYS_NO = re.compile(r"no", re.IGNORECASE)  # "No", "not yet"
_WORDS_OF_AN_ANSWER = re.compile(_ANSWER, re.IGNORECASE)
_A_TICKED_BOX = re.compile(_TICKED)
_AN_EMPTY_BOX = re.compile(_EMPTY)
_HAS_A_BOX = re.compile(_BOX)
_ENDS_A_SENTENCE = re.compile(r"[.!]\W*$")
_ITEM_WITH_A_BOX = re.compile(
    rf"\s*(?:(?:{_EMPTY}|{_TICKED_BOX})\s*\w.*|\w.*\w\s*(?:{_EMPTY}|{_TICKED_BOX}))\s*"
)
_EMPTY_BOX_IN_BETWEEN = re.compile(rf"\w.*{_EMPTY_BOX}.*\w")


def with_ticked_answers(sheet: str) -> str:
    """ "Driving: No" for "Driving: ☐ Yes ☑ No". The boxes stay if that could say anything else."""
    return _ANSWERS.sub(_ticked_answer, sheet)


def _ticked_answer(row: re.Match[str]) -> str:
    answers = _ONE_ANSWER.findall(row["answers"])
    ticked = [answer for answer in answers if _A_TICKED_BOX.search(answer)]
    belongs_to_the_last = bool(row["rest"]) and ticked != answers[-1:]
    has_the_boxes_behind = _ENDS_WITH_AN_ANSWER.search(row["question"])
    may_be_turned = any(map(may_turn_answers, _headings_above(row)))
    is_clear = asks_if_it_is_ok(row["question"]) and not may_be_turned
    if len(ticked) != 1 or belongs_to_the_last or has_the_boxes_behind or not is_clear:
        return row[0]
    answer = _WORDS_OF_AN_ANSWER.search(ticked[0])[0]
    line = f"{row['question']}{row['sign'] or ':'} {answer}{row['rest'] or ''}"
    loses_its_no = _SAYS_NO.match(answer) and not is_avoid_line(line)
    return row[0] if loses_its_no else line


def _headings_above(row: re.Match[str]) -> Iterator[str]:
    """ "Week 1:", and "Restrictions:" above it."""
    is_the_nearest = True
    for above in _rows_without_boxes(row.string[: row.start()]):
        is_a_heading = _IS_A_HEADING.fullmatch(above) is not None
        if _ENDS_A_SENTENCE.search(above) or not (is_the_nearest or is_a_heading):
            return
        yield above
        if not is_a_heading:
            return
        is_the_nearest = False


def _rows_without_boxes(text: str) -> Iterator[str]:
    """From the last row to the first one, without the questions of a form."""
    is_a_question = False
    for row in filter(str.strip, reversed(text.splitlines())):
        if is_an_answer_with_a_box(row):
            is_a_question = True
        elif is_a_question or _HAS_A_BOX.search(row):
            is_a_question = False
        else:
            yield row


def is_an_item_with_a_box(row: str) -> bool:
    """ "☐ Driving" and "Driving ☐"."""
    return _ITEM_WITH_A_BOX.fullmatch(row) is not None


def is_an_answer_with_a_box(row: str) -> bool:
    """ "☐ Yes", which needs the question above it."""
    return _ONE_ANSWER.match(row.strip()) is not None


def ticks_only_some(text: str) -> bool:
    """ "☑ Driving ☐ Walking", in one row or in two."""
    return bool(_AN_EMPTY_BOX.search(text) and _A_TICKED_BOX.search(text))


def leaves_its_boxes_open(text: str) -> bool:
    """Whether nobody can tell what its boxes allow, as in "☑ Driving ☐ Walking" or "☐ Yes ☐ No"."""
    return ticks_only_some(text) or any(map(_offers_a_choice, text.split("\n")))


def _offers_a_choice(row: str) -> bool:
    has_several = len(_AN_EMPTY_BOX.findall(row)) > 1 or len(_ONE_ANSWER.findall(row)) > 1
    return has_several or _EMPTY_BOX_IN_BETWEEN.search(row) is not None
