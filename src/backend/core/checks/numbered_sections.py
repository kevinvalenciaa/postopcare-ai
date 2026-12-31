"""The numbered sections of a sheet: "21. THE CUT ON YOUR LEG" below "20. HOW TO CHECK YOUR PULSE".

A list of warning signs can be set the same way, as "2. YELLOW EYES" below "1. FEVER". So a row only
surely opens another section if it names a topic, and if the rows below it are about that.
"""

from __future__ import annotations

import re
from typing import Optional

from core.checks.laid_lines import LaidLines
from core.checks.sheet_rows import cells_of
from core.checks.sure_advice import is_surely_advice
from core.headings import is_heading
from core.list_numbers import list_number
from core.symptoms import names_a_symptom
from core.wording import sentences

_WHERE_OR_WHAT_FOR = re.compile(r" (?:ON|AT|FOR|IN|AFTER) (?:YOUR |THE )?[A-Z]+$")
_HEALTHY_HABITS = re.compile(r"(?:YOUR )?(?:[A-Z]+-)?HEALTHY HABITS")


def opens_another_section(sheet: LaidLines, row: int, rule_row: int) -> bool:
    """Whether a row surely heads the section after the one where a rule stands."""
    if not (_is_a_heading(sheet, row) and _names_a_topic(sheet, row)):
        return False
    before = _heading_above(sheet, row)
    if before is None or before >= rule_row:
        return False
    is_the_next = list_number(sheet.rows[row]) == _number_after(sheet, before)
    return is_the_next and _is_all_advice(sheet, row)


def _is_a_heading(sheet: LaidLines, row: int) -> bool:
    """ "20. HOW TO CHECK YOUR PULSE" above "Sit down", with an empty line before it."""
    is_set_apart = row == 0 or sheet.follows_gap(row)
    if not is_set_apart or row + 1 == len(sheet.rows) or list_number(sheet.rows[row]) is None:
        return False
    below = sheet.rows[row + 1]
    return sheet.rows[row].isupper() and not below.isupper() and list_number(below) is None


def _names_a_topic(sheet: LaidLines, row: int) -> bool:
    """ "THE CUT ON YOUR LEG", unlike "THE CUT GAPES" and "PINS AND NEEDLES"."""
    heading = cells_of(sheet.rows, row)[0].text
    topic = _WHERE_OR_WHAT_FOR.sub("", heading)
    is_one = is_heading(topic) or _HEALTHY_HABITS.fullmatch(topic) is not None
    return is_one and not names_a_symptom(heading)


def _heading_above(sheet: LaidLines, row: int) -> Optional[int]:
    return next((above for above in reversed(range(row)) if _is_a_heading(sheet, above)), None)


def _number_after(sheet: LaidLines, heading: int) -> int:
    return (list_number(sheet.rows[heading]) or 0) + 1


def _is_all_advice(sheet: LaidLines, heading: int) -> bool:
    """Whether some of its rows surely are advice, and none of the others names a symptom."""
    texts = [
        text
        for row in range(heading + 1, _end_of_section(sheet, heading))
        for text in sentences(sheet.rows[row])
    ]
    others = [text for text in texts if not is_surely_advice(text)]
    return len(others) < len(texts) and not any(map(names_a_symptom, others))


def _end_of_section(sheet: LaidLines, heading: int) -> int:
    below = range(heading + 1, len(sheet.rows))
    return next((row for row in below if _is_a_heading(sheet, row)), len(sheet.rows))
