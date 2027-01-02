"""A line that mixes what is OK with what isn't, such as a table.

The patient page would file the whole line under one of the two.
"""

from __future__ import annotations

import re
from typing import Optional

from core.action_words import asks_for_help
from core.allowed_rows import allows_one_thing
from core.answers import (
    has_a_yes_and_a_no_in_front,
    has_two_answers,
    is_not_ok,
    points_back,
    rules_something_out,
    words_behind_a_ban,
)
from core.avoid_rule import is_avoid_line, is_clear_dont, read_line
from core.checks.symptom_lists import lists_only_symptoms
from core.columns import has_columns
from core.cut_donts import is_cut_in_two
from core.dont_lists import read_dont_list
from core.introductions import WORD_CROSSES, WORD_TICKS, crosses_out_something, has_a_null_sign
from core.known_steps import asks_for_something
from core.list_headings import heading_and_items, unclear_heading_of
from core.named_stages import is_only_a_time
from core.quantities import DASH, LONG_DASH
from core.rows_below import is_a_bare_activity
from core.sides import (
    has_a_tick_in_between,
    has_both_marks,
    is_a_lone_sign,
    is_below_both_headings,
    side_of_heading,
)
from core.tick_boxes import leaves_its_boxes_open
from core.unclear_times import leaves_the_time_open
from core.unread_answers import has_an_unread_answer
from core.wording import donts, sentences
from db.models import ActionLevel

_NEEDS_ITS_COLUMNS = (
    "Patients can’t read this table as it is. Write a line for each row that says what is OK "
    "or what isn’t."
)
_LOST_ITS_COLUMNS = (
    "This table lost its columns when it was pasted. Write out what is OK and what isn’t, "
    "or paste it again one column at a time."
)
_BOTH_MARKS = (
    "This line has both a ✓ and a ✗. Write out what is OK and what isn’t in lines of their own."
)
_UNCLEAR_TICK = (
    "It isn’t clear which words the ✓ in this line belongs to. Write out what is OK and what "
    "isn’t in lines of their own."
)
_OPEN_BOXES = (
    "It isn’t clear what the boxes in this line allow. Write out what is OK and what isn’t in "
    "lines of their own."
)
_NULL_SIGN = "“Ø” can mean “no”. Write out what is OK and what isn’t."
_NO_CLEAR_END = (
    "It isn’t clear where this list of don’ts ends. Write out what is OK and what isn’t "
    "in lines of their own."
)
_DO_OR_DONT = "It isn’t clear whether “{}” says what to do or what not to do."
_UNCLEAR_HEADING = f"{_DO_OR_DONT} Write out what is OK and what isn’t in lines of their own."
_CHOOSE_ITS_SIDE = (
    f"{_DO_OR_DONT} Choose below, or write out what is OK and what isn’t in lines of their own."
)
_LONE_SIGN = (
    "It isn’t clear whether each sign belongs to the words above it or below it. Write out what "
    "is OK and what isn’t in lines of their own."
)
_UNCLEAR_NO = (
    "It isn’t clear what the “No” in this line rules out. Write out what is OK and what isn’t "
    "in lines of their own."
)
_UNCLEAR_TIME = (
    "This line gives an activity and a time, but not whether it is OK until then or from then on. "
    "Write that out."
)
_UNREAD_ANSWER = "This line names an activity, but it isn’t clear whether it is OK. Write that out."
_UNCLEAR_CROSS = (
    "It isn’t clear what the ✗ in this line crosses out. Write out what is OK and what isn’t "
    "in lines of their own."
)
_CUT_IN_TWO = (
    "This line has a “don’t” that stops in the middle, as at the end of a page. Write out what "
    "not to do, and take out what doesn’t belong to it."
)
_UNREAD_MARK = (
    "Word draws a letter in this line as a ✓ or a ✗, and it isn’t clear what it marks. Write out "
    "what is OK and what isn’t in lines of their own."
)
_MAY_ADD_A_STEP = (
    "It isn’t clear whether all of this line says what not to do. Write what to do in a line of "
    "its own. Join a reason to its don’t with “because”. In a list of don’ts, write “or” before "
    "the last one."
)
_LONE_WORD_MARK = re.compile(rf"(?<!\S)[{WORD_TICKS}{WORD_CROSSES}](?!\S)")
_BREAK = rf"(?:;|{LONG_DASH}|(?<=\s){DASH}(?=\s))"
# "Call us if walking is not safe". With more words, another part can hide among them, as in
# "Call us if you feel sick and driving is not allowed" and "Call us if bleeding driving is not OK".
_REQUEST_IF_ONE_THING_IS_NOT_OK = re.compile(
    r"(?P<asks>(?:(?!\b(?:and|but|or|so|then|not?|never)\b|n['’]t\b)[^:;,?])*?)"
    r"\b(?:if|when|whenever)\s+(?:(?:your|the)\s+)?[\w'’-]+"
    r"\s+(?:is|are)(?:\s+not|n['’]t)\s+\w+(?:\s+yet)?\W*",
    re.IGNORECASE,
)
# "Driving is not safe – use a taxi", unlike "– it can hurt you"
_ANOTHER_PART = re.compile(
    rf"{_BREAK}\s*(?=[^\W\d])"
    r"(?!(?:it|this|that|these|those|they|you(?!\s+(?:can|may|should|must)\b)|your|we|our|the|an?"
    r"|there|because|since|as|due|so|until|till|unless|if|when|while|for|from|after|before|during"
    r"|in|at|on|by|with|without|not|nor?|or|and|but|even|only|also|especially|including|except)\b)",
    re.IGNORECASE,
)
_GOES_ON = re.compile(
    rf"(?:{_BREAK}|,|\band\b)\s*(?:(?:and|so|then|instead|please)\b,?\s*)*", re.IGNORECASE
)
_SIGNS_CAN_BE_CROSSED = {ActionLevel.call_911, ActionLevel.call_clinic}  # "Call 911 for: ✗ Fever"


def message_with_a_choice(unclear_list: str) -> str:
    """For a list that the clinician can settle with a button."""
    return _CHOOSE_ITS_SIDE.format(unclear_heading_of(unclear_list))


def is_a_table(text: str) -> bool:
    """Whether a line holds a table, with or without its columns."""
    return has_columns(text) or _lost_its_columns(text)


def _lost_its_columns(text: str) -> bool:
    return has_two_answers(text) or is_below_both_headings(text)


def _is_a_sign(row: str) -> bool:
    return is_a_lone_sign(row) or side_of_heading(row) is not None


def _has_an_unclear_no(text: str) -> bool:
    """ "Pets in bed: No", unlike the reason in "Do not drink alcohol. It’s not safe."."""
    in_order = sentences(text)
    return any(
        rules_something_out(sentence)
        and not _says_when_to_get_help(sentence)
        and not (is_avoid_line(before) and points_back(sentence))
        for before, sentence in zip(["", *in_order], in_order)
    )


def _is_sure(text: str, level: ActionLevel) -> bool:
    """Whether its side is clear. Below "Call us", "Cannot pee" is a symptom and no don't."""
    if level is ActionLevel.none:
        return read_line(text).is_sure
    readings = map(read_line, filter(donts, sentences(text)))
    return all(reading.is_sure or not reading.is_avoid for reading in readings)


def _says_when_to_get_help(sentence: str) -> bool:
    """ "Call us if walking is not safe", unlike "Call us if you feel sick, pets in bed: No"."""
    request = _REQUEST_IF_ONE_THING_IS_NOT_OK.fullmatch(sentence)
    return request is not None and asks_for_help(request["asks"])


def _goes_on_behind_a_no(sentence: str) -> bool:
    """ "Driving is not safe – use a taxi", unlike "Driving is not safe – no biking"."""
    if any(map(asks_for_something, _GOES_ON.split(words_behind_a_ban(sentence))[1:])):
        return True
    parts = [part.strip() for part in _ANOTHER_PART.split(sentence)]
    return any(
        (_has_an_unclear_no(part) or is_not_ok(part) and is_avoid_line(part))
        and any(map(_may_be_a_step, parts[place:]))
        for place, part in enumerate(parts, start=1)
    )


def _may_be_a_step(part: str) -> bool:
    return not (is_clear_dont(part) or is_only_a_time(part))


def _names_more_behind_an_ok(text: str) -> bool:
    """ "You may shower after 2 days. Golf", which doesn't say whether golf is OK too."""
    in_order = sentences(text)
    return any(
        allows_one_thing(before) and is_a_bare_activity(after)
        for before, after in zip(in_order, in_order[1:])
    )


def only_lacks_lines_of_its_own(text: str) -> bool:
    """ "Do not drive. Chew gum", where each part is clear as soon as it stands alone."""
    return what_is_mixed(text, ActionLevel.none) == _MAY_ADD_A_STEP


def what_is_mixed(text: str, level: ActionLevel) -> Optional[str]:
    if has_columns(text):
        return _NEEDS_ITS_COLUMNS
    if _lost_its_columns(text):
        return _LOST_ITS_COLUMNS
    if has_both_marks(text):
        return _BOTH_MARKS
    if leaves_its_boxes_open(text):
        return _OPEN_BOXES
    if has_a_tick_in_between(text):
        return _UNCLEAR_TICK
    if has_a_null_sign(text):
        return _NULL_SIGN
    if _LONE_WORD_MARK.search(text):
        return _UNREAD_MARK
    if is_cut_in_two(text):
        return _CUT_IN_TWO
    if any(map(_goes_on_behind_a_no, sentences(text))):
        return _UNCLEAR_NO
    is_sure = _is_sure(text, level)
    if is_sure and is_avoid_line(text):
        return None
    if any(map(_is_a_sign, text.split("\n")[1:])):
        return _LONE_SIGN
    if read_dont_list(text):
        return _NO_CLEAR_END
    heading = unclear_heading_of(text)
    if heading and not lists_only_symptoms(*heading_and_items(text)):
        return _UNCLEAR_HEADING.format(heading)
    if _has_an_unclear_no(text) or has_a_yes_and_a_no_in_front(text):
        return _UNCLEAR_NO
    if any(map(leaves_the_time_open, sentences(text))):
        return _UNCLEAR_TIME
    if any(map(has_an_unread_answer, sentences(text))) or _names_more_behind_an_ok(text):
        return _UNREAD_ANSWER
    has_unclear_cross = any(map(crosses_out_something, sentences(text)))
    if has_unclear_cross and level not in _SIGNS_CAN_BE_CROSSED:
        return _UNCLEAR_CROSS
    return None if is_sure else _MAY_ADD_A_STEP
