"""Whether a line is about a visit to the clinic, which the patient has to arrange or plan for.

"Come to our office after 2 weeks" and "Have your staples taken out after 10 days" are. "You may go
to the office after 2 weeks" is about work.
"""

from __future__ import annotations

import re

from core.checks.subjects import CARE, Subject, mentions
from core.wording import straight_quotes

_GOES_THERE = re.compile(
    r"(?<!may )(?<!can )\b(?:"
    r"(?:go|come|get|head|report|return|be|stop|drop|swing)(?: (?:back|in|by|over|straight))*"
    rf" (?:(?:to|at|by) )?{CARE}\b"
    r"|come in\b|(?:come|stop|drop|swing) by\b|bring \w+(?: \w+)? in\b)",
    re.IGNORECASE,
)
_TAKEN_OUT = r"(?:stitch(?:es)?|sutures?|staples?|cast|splint|drain|tube|catheter|pins?|stent)"
_IS_DONE_THERE = re.compile(
    rf"\b(?:have|get) (?:\w+ )?{_TAKEN_OUT} (?:taken |cut |pulled )?(?:out|off|removed|changed)\b"
    rf"|\b{_TAKEN_OUT} (?:will |must |can |should |need to |has to |have to )?(?:be |come )"
    r"(?:taken )?(?:out|off|removed|changed)\b"
    r"|\b(?:x-?rays?|scans?|ultrasounds?|blood tests?)\b"
    r"|\b(?:we|our \w+|let us|the nurse|your surgeon) (?:will |can |to )?"
    r"(?:check|look at|examine|remove|change|take (?:out|off))\b",
    re.IGNORECASE,
)


def is_about_a_visit(text: str) -> bool:
    plain = straight_quotes(text)
    return (
        mentions(Subject.visit, text)
        or _GOES_THERE.search(plain) is not None
        or _IS_DONE_THERE.search(plain) is not None
    )
