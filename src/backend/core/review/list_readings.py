"""The two ways to read a list whose heading doesn't say whether to do what is below it.

The clinician says which one is right. The heading and the items keep their words, and patients read
"These are OK:" or "Avoid these:" between the two.
"""

from __future__ import annotations

import re
from typing import NamedTuple, Sequence

from core.action_words import action_level_of
from core.avoid_rule import is_avoid_line
from core.checks.mixed_sides import what_is_mixed
from core.harmless_words import has_only_harmless_words, without_harmless_phrases
from core.list_headings import (
    heading_and_items,
    is_surely_good,
    leans_to_donts,
    says_no,
    starts_at_once,
    unclear_heading_of,
)
from core.review.bare_items import rows_without_marks
from core.review.plain_items import limits_a_dont, only_names_something
from core.sides import Side
from core.wording import straight_quotes
from db.models import ActionLevel, Statement


class Reading(NamedTuple):
    side: Side
    text: str  # what patients will read


_OPENINGS = {Side.do: "These are OK:", Side.dont: "Avoid these:"}
# "After your surgeon's okay" allows the items, but only later, and "Limit" allows some.
_ALLOWS_PARTLY = re.compile(
    r"\b(?:after|once|when|then|until|till|before|unless|except|from|starting|instead|in\s+place"
    r"|no\s+longer|ok|okay|clear(?:s|ed|ance)?|agree[sd]?|approv\w+|says?|heal(?:s|ed)?|later)\b"
    r"|^\W*limit\b",
    re.IGNORECASE,
)


def readings_of(line: Statement) -> tuple[Reading, ...]:
    """What the list can mean. Empty if one of the two might turn something in it around."""
    if line.action_level is not ActionLevel.none or unclear_heading_of(line.text) is None:
        return ()
    heading, rows = heading_and_items(line.text)
    subject = straight_quotes(heading)
    if not _only_names_a_subject(subject):
        return ()
    readings = _readings(f"{heading.rstrip(' :')}: ", rows, items=rows)
    is_about_donts = leans_to_donts(subject)
    return tuple(each for each in readings if each.side is Side.dont or not is_about_donts)


def readings_of_bare_items(text: str, items: Sequence[str]) -> tuple[Reading, ...]:
    """The same for a line without a heading, such as "Chew gum, fish oil"."""
    return _readings("", rows_without_marks(text), items)


def _readings(subject: str, rows: Sequence[str], items: Sequence[str]) -> tuple[Reading, ...]:
    items = tuple(map(straight_quotes, items))
    dos, donts = (
        Reading(side, "\n".join([f"{subject}{opening}", *rows]))
        for side, opening in _OPENINGS.items()
    )
    is_plain = all(map(only_names_something, items))
    if not (is_plain and _reads_right(dos) and _reads_right(donts)):
        return ()
    can_be_ok = not any(map(limits_a_dont, items))
    can_be_donts = not any(map(is_surely_good, items))
    return (dos,) * can_be_ok + (donts,) * can_be_donts


def _only_names_a_subject(heading: str) -> bool:
    is_known = has_only_harmless_words(heading) or leans_to_donts(heading)
    return is_known and not (says_no(heading) or _allows_them_partly(heading))


def _allows_them_partly(heading: str) -> bool:
    has_a_condition = _ALLOWS_PARTLY.search(without_harmless_phrases(heading)) is not None
    return has_a_condition and not starts_at_once(heading)


def _reads_right(reading: Reading) -> bool:
    """Whether the rules of the app read it like the clinician."""
    return (
        is_avoid_line(reading.text) == (reading.side is Side.dont)
        and action_level_of(reading.text, None) is ActionLevel.none
        and what_is_mixed(reading.text, ActionLevel.none) is None
    )
