"""Read the ticked answers of a form: "Driving: ☐ Yes ☑ No" says no.

Below "Restrictions" or "Check Yes if it is too soon.", a "Yes" bans something. No list has every
way to say so. So an answer is only read if all that is above it is known to leave it as it is.
Every other answer keeps its boxes, and the clinician is asked.
"""

from __future__ import annotations

import re
from enum import Enum, auto
from typing import Iterator

from core.answers import is_an_answer
from core.avoid_rule import is_avoid_line
from core.clear_questions import asks_if_it_is_ok, may_turn_answers, names_limits
from core.headings import TIME_WORDS
from core.introductions import introduces_donts
from core.limiting_headings import names_a_limit, reads_as_a_heading
from core.often_banned import ACTIVITY
from core.sheets.blocks import read_row
from core.sheets.page_rows import is_a_page_number, names_the_clinic
from core.sheets.wording import ends_sentence, opens_a_list, sends_for_help
from core.tick_boxes import (
    ANSWER,
    ANSWERS,
    BOX,
    NEXT_ROW,
    ONE_ANSWER,
    SPACE,
    is_an_answer_with_a_box,
    is_ticked,
    offers_a_choice,
    with_plain_boxes,
)
from core.warning_headings import names_warnings

_REST = r"(?:[.,;(]|\s(?:until|till|for|before|after|unless|if|when|while)\b)[^\n]*"
_FORM_ROW = re.compile(
    rf"^(?P<question>(?:(?!{BOX})[^\n\t])*[\w)]){SPACE}(?P<sign>[:?])?{NEXT_ROW}"
    rf"(?P<answers>{ANSWERS})(?P<rest>{_REST})?{SPACE}$",
    re.IGNORECASE | re.MULTILINE,
)
# In "Driving: Yes ☐ No ☑ N/A", the boxes belong to the words in front of them.
_ENDS_WITH_AN_ANSWER = re.compile(rf"(?:[:?]\s*{ANSWER}|\b(?:yes|no|n/a))$", re.IGNORECASE)
_SAYS_NO = re.compile(r"no", re.IGNORECASE)  # "No", "not yet"
_WORDS_OF_AN_ANSWER = re.compile(ANSWER, re.IGNORECASE)
_A_BOX = re.compile(BOX)
_AN_ACTIVITY = re.compile(rf"\b{ACTIVITY}\b", re.IGNORECASE)
_ONLY_A_TIME = re.compile(rf"\W*{TIME_WORDS}\W*", re.IGNORECASE)
_EXPLAINS_THE_BOXES = re.compile(  # "Yes means avoid", "Do nothing that is ticked", "X = avoid"
    r"\byes\b|\b(?:tick|check|cross)(?:s|es|ed|\s*marks?|\s*box(?:es)?)\b"
    r"|\b(?:tick|an?\s+check|marked|circled?)\b"
    rf"|\bbox(?:es)?\b|(?:\bx|{BOX})\W*(?:=|means?\b)",
    re.IGNORECASE,
)


class _Doubt(Enum):
    """What the rows above an answer leave open about it."""

    none = auto()
    until_a_heading = auto()  # "Do not take baths." is over below "Activities:"
    until_its_own_text = auto()  # "Too soon" may be the title of the "Activities:" below it
    always = auto()  # "Restrictions" can be the title of the whole sheet


def with_ticked_answers(sheet: str) -> str:
    """ "Driving: No" for "Driving: ☐ Yes ☑ No". The boxes stay if that could say anything else."""
    sheet = with_plain_boxes(sheet)
    if any(map(_explains_the_boxes, _FORM_ROW.sub("", sheet).splitlines())):
        return sheet
    return "".join(_with_answers_read(sheet))


def _explains_the_boxes(row: str) -> bool:
    answers_itself = is_an_answer(row) and "=" not in row
    explains = _EXPLAINS_THE_BOXES.search(row) is not None
    return explains and not (answers_itself or _is_one_more_answer(row)) and may_turn_answers(row)


def _with_answers_read(sheet: str) -> Iterator[str]:
    doubt, end = _Doubt.none, 0
    for row in _FORM_ROW.finditer(sheet):
        rows_above = sheet[end : row.start()]
        for above in rows_above.splitlines():
            doubt = _doubt_below(above, doubt)
        yield rows_above
        yield row[0] if doubt is not _Doubt.none else _with_its_answer(row)
        if names_limits(row["question"]):
            doubt = _Doubt.always
        end = row.end()
    yield sheet[end:]


def _with_its_answer(row: re.Match[str]) -> str:
    answers = ONE_ANSWER.findall(row["answers"])
    ticked = list(filter(is_ticked, answers))
    belongs_to_the_last = bool(row["rest"]) and ticked != answers[-1:]
    has_the_boxes_behind = _ENDS_WITH_AN_ANSWER.search(row["question"])
    is_clear = asks_if_it_is_ok(row["question"])
    if len(ticked) != 1 or belongs_to_the_last or has_the_boxes_behind or not is_clear:
        return row[0]
    answer = _WORDS_OF_AN_ANSWER.search(ticked[0])[0]
    line = f"{row['question']}{row['sign'] or ':'} {answer}{row['rest'] or ''}"
    loses_its_no = _SAYS_NO.match(answer) and not is_avoid_line(line)
    subject = row["question"].rpartition(": ")[2]
    may_head_a_list = _may_head_a_list(f"{subject}: {answer}", row["rest"] or "")
    return row[0] if loses_its_no or may_head_a_list else line


def _may_head_a_list(answer: str, rest: str) -> bool:
    """ "Exercise: No" and "Driving: Yes, after 2 weeks", which the rows below could belong to."""
    whole = f"{answer}{rest}"
    limits_what_is_below = reads_as_a_heading(whole) and names_a_limit(whole)
    return not is_an_answer(answer) or opens_a_list(whole) or limits_what_is_below


def _doubt_below(row: str, doubt: _Doubt) -> _Doubt:
    """What is open below a row, if the rows above it left `doubt` open."""
    text = _A_BOX.sub(" ", read_row(row).text).strip()
    if doubt is _Doubt.always or not text or _is_one_more_answer(row):
        return doubt
    is_text = _is_text(row)
    if may_turn_answers(text) and (names_limits(text) or not _is_of_the_page(text)):
        return _doubt_from(text, is_text)
    if is_text:
        return _Doubt.until_a_heading if doubt is _Doubt.until_its_own_text else doubt
    is_a_new_heading = not (_is_of_the_page(text) or _ONLY_A_TIME.fullmatch(text))
    return _Doubt.none if doubt is _Doubt.until_a_heading and is_a_new_heading else doubt


def _doubt_from(text: str, is_text: bool) -> _Doubt:
    is_about_help = sends_for_help(text) or names_warnings(text)
    if names_limits(text) and not is_about_help:
        return _Doubt.always
    return _Doubt.until_a_heading if is_text else _Doubt.until_its_own_text


def _is_one_more_answer(row: str) -> bool:
    return is_an_answer_with_a_box(row) or offers_a_choice(row)


def _is_text(row: str) -> bool:
    """ "• Shower daily", "Rest at home." and "No smoking", unlike "Too soon" and "Say no to"."""
    names_what_it_bans = _AN_ACTIVITY.search(row) is not None and not introduces_donts(row)
    is_a_sentence = ends_sentence(row) and not row.rstrip().endswith("?")
    return read_row(row).is_item or is_a_sentence or (names_what_it_bans and is_avoid_line(row))


def _is_of_the_page(row: str) -> bool:
    """ "Page 1 of 2" and "Rivertown Orthopedics"."""
    return is_a_page_number([row], 0) or names_the_clinic(row)
