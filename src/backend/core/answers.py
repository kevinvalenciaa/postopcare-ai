"""Read a short answer: "Driving a car: No", "Can I drive? Not until your visit." and "Yes"."""

from __future__ import annotations

import re

from core.headings import ACTIVITIES, TIME_WORDS

_NO = r"(?:no|never|avoid|not(?:\s+(?:yet|now|allowed|ok|okay|safe|permitted|recommended))?)"
_WAIT = (
    r"(?:wait|skip|hold\s+off)"  # "Wait 2 weeks" on its own is clearer than "Avoid: Wait 2 weeks"
)
_YES = r"(?:yes|ok|okay|sure|fine|allowed|permitted|safe|go\s+ahead)"
_BETWEEN = r"(?:\s*[:?=]\s*|\s+[-–—]\s+|\s*\()"
_ASKS = r"(?:(?:can|may|should)\s+(?:i|we)\s+)?"
_VERBS = (
    r"(?:drive|lift|carry|bathe|swim|soak|climb|kneel|squat|bend|twist|run|jog|bike|golf|smoke|vape"
    r"|fly|shower|exercise|travel|work|garden|mow|vacuum|have\s+sex|drink\s+alcohol"
    r"|(?:go|return)\s+(?:back\s+)?to|(?:take|have)\s+(?:an?\s+)?(?:\w+\s+)?(?:bath|shower)"
    r"|(?:sit|soak|get|go)\s+in(?:to)?)"
)
_ITEM = (
    rf"(?:(?:{_VERBS}|(?:(?:heavy|hard|hot|contact|tub|your|the)\s+)*{ACTIVITIES})\b[^:;.?!=(\n]*?"
    rf"|(?:[\w'-]+\s+){{1,3}}{ACTIVITIES})"
)
_UNTIL = r"\s+(?:for|until|before|during|while|x|\d)\b[^:;.?!\n]*"
_ANSWERED_NO = re.compile(
    rf"(?P<before>(?:^|(?<=:\s))){_ASKS}(?P<item>{_ITEM}){_BETWEEN}"
    rf"(?:{_NO}(?:,?\s+not)?(?P<rest>{_UNTIL})?|{_WAIT})(?=\W*$)",
    re.IGNORECASE,
)
_NAMES_A_GROUP = rf"(?:activit(?:y|ies)|exercises?|diet|foods?|movements?|{TIME_WORDS})"
_ANSWER_ROW = re.compile(
    rf"(?!{_NAMES_A_GROUP}\s*:)(?P<label>[^:?=(]*\w\W*?){_BETWEEN}(?:{_NO}|{_WAIT}|{_YES})\W*",
    re.IGNORECASE,
)
_ENDS_WITH_A_NO = re.compile(
    rf"(?P<label>[^:?=(\n]*\w)(?:{_BETWEEN}(?i:no|never|not\s+yet|wait)|\s+(?:No|NO))[).]?"
)
_LOST_ITS_COLUMNS = re.compile(r".*\w\s+(?:yes|no|ok)\s+(?:yes|no|ok)\W*", re.IGNORECASE)
# "Drain: No" and "Allergies: No" forbid nothing.
_ASKED_ON_A_FORM = frozenset(
    """
    allergies allergy any appointment brace cast catheter crutches diabetes diabetic drain drains
    dressing follow-up followup for interpreter known latex limit limits need needed pregnant
    problems refill refills required restriction restrictions smoker sling splint staples stitches
    tests walker weight you your
    """.split()
)
_YES_ALONE = re.compile(r"yes\W*", re.IGNORECASE)


def read_answer(sentence: str) -> str:
    """ "Driving a car: No" and "Can I drive? Not until your visit." as "no ..."."""
    return _ANSWERED_NO.sub(r"\g<before>no \g<item>\g<rest>", sentence)


def is_an_answer(row: str) -> bool:
    """Whether a row holds its own answer, unlike "Activity: No" above a list."""
    return _ANSWER_ROW.fullmatch(row) is not None


def is_only_a_yes(row: str) -> bool:
    return _YES_ALONE.fullmatch(row) is not None


def rules_something_out(text: str) -> bool:
    """ "Pets in bed: No", unlike "Drain: No"."""
    answers = filter(None, map(_ENDS_WITH_A_NO.fullmatch, text.split("\n")))
    return any(not _is_asked_on_a_form(answer["label"]) for answer in answers)


def _is_asked_on_a_form(label: str) -> bool:
    return _ASKED_ON_A_FORM.issuperset(re.findall(r"[a-z]+(?:-[a-z]+)*", label.lower()))


def has_two_answers(text: str) -> bool:
    """ "Driving No Yes", from a table with a column for each time."""
    return any(map(_LOST_ITS_COLUMNS.fullmatch, text.split("\n")))
