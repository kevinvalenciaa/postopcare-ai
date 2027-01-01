"""Tell a line that only says what not to do from every other line.

Nothing stored says which one a line is, so this reads the wording. What counts as a "don't" is
decided in core/wording.py, for this and for the checks before approval. A line that also gives an
order is not an "avoid" line: "Don't drive" is still clear under Do, but "Take your medicine" under
Avoid would tell the patient the opposite. Where a part behind a "don't" can be both, the line stays
under Avoid, and the clinician is asked about it (core/checks/mixed_sides.py).
"""

from __future__ import annotations

import re

from core.dont_lists import read_dont_list
from core.headings import TIME_WORDS, is_heading
from core.introductions import CROSSES, NOT_A_LAST_MARK, TICKS
from core.reasons import only_says_why
from core.short_forms import ENDS_NO_SHORT_FORM
from core.sides import is_a_lone_sign
from core.whole_donts import is_only_a_dont, only_keeps_away
from core.whole_donts import may_add_a_step as may_go_on_to_a_step
from core.wording import instructions

# Even before a small letter, as in "No driving. take your medicine". "3." numbers a line.
_SENTENCE_END = re.compile(
    rf"(?<=[.!]){ENDS_NO_SHORT_FORM}(?<!^\d\.)(?<!^\d\d\.)\s+{NOT_A_LAST_MARK}",
    re.IGNORECASE | re.MULTILINE,
)
_MARK = re.compile(rf"[{TICKS}{CROSSES}]")
# "In the weeks after surgery:" above a list
_TIME_ABOVE = re.compile(rf"^\W*(?:(?:in|for|during)\s+)?{TIME_WORDS}:\s*\n", re.IGNORECASE)
# "Do not run, swim instead"
_DOES_THIS_INSTEAD = re.compile(r"(?:,|\(|\band\b)[^.!?;:\n]*\binstead\b(?!\s+of\b)", re.IGNORECASE)
# "This means no swimming"
_MEANS = re.compile(r"(?:this|that)\s+means\s+", re.IGNORECASE)


def is_avoid_line(text: str) -> bool:
    """True when every sentence that asks something of the patient is a "don't"."""
    if _DOES_THIS_INSTEAD.search(text):
        return False
    dont_list = read_dont_list(text)
    if dont_list and dont_list.is_clear:
        return all(map(_only_says_donts, dont_list.single_donts))
    if _only_says_donts(text):
        return True
    return dont_list is None and not _has_a_sign(text) and _says_donts_and_why(text)


def may_add_a_step(text: str) -> bool:
    """For an "avoid" line: whether a part of it could also be something to do."""
    dont_list = read_dont_list(text)
    rows = dont_list.single_donts if dont_list and dont_list.is_clear else [text]
    advice = [_MEANS.sub("", part) for row in rows for part in _advice_in(row)]
    return any(map(may_go_on_to_a_step, advice))


def _only_says_donts(text: str) -> bool:
    advice = _advice_in(text)
    return bool(advice) and all(map(is_only_a_dont, advice))


def _says_donts_and_why(text: str) -> bool:
    """ "Don't remove the bandage. We will change it." and "Stay out of the sun."."""
    asked = [part for part in _advice_in(text) if not only_says_why(part)]
    donts = [_MEANS.sub("", part) for part in asked]
    return bool(donts) and all(is_only_a_dont(dont) or only_keeps_away(dont) for dont in donts)


def _advice_in(text: str) -> list[str]:
    sentences = _SENTENCE_END.split(_TIME_ABOVE.sub("", text))
    parts = [part for sentence in sentences for part in instructions(sentence)]
    return [part for part in parts if not is_heading(part)]


def _has_a_sign(text: str) -> bool:
    """A "✗" near "Stay out of the sun" could cross it out, or stand for it."""
    return _MARK.search(text) is not None or any(map(is_a_lone_sign, text.split("\n")))
