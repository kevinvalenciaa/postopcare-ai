"""Read a "don't" that has no "don't" in it: "skip hot tubs" as "avoid hot tubs".

Under the heading "Avoid", "Skip your exercises" and "Stop your blood thinner" could be read as the
opposite. So "skip" and "stop" count only in front of what patients are often told not to do.
"""

from __future__ import annotations

import re

from core.dont_words import QUALITY, THING
from core.introductions import LEAD_IN
from core.often_banned import ACTIVITY
from core.wording import SURELY_AN_ACTIVITY

ASKS_TO = (
    r"(?:(?:you\s+(?:should|must|need\s+to|have\s+to)|be\s+sure\s+to|remember\s+to|try\s+to)\s+)*"
)
_START = rf"^(?P<lead_in>{LEAD_IN}){ASKS_TO}"
_KEEPS_FROM_ANYTHING = re.compile(
    rf"{_START}(?:(?:refrain|abstain)\s+from|hold\s+off\s+on|(?:steer|stay|keep)\s+clear\s+of)\s+",
    re.IGNORECASE,
)
_OFTEN_BANNED = (
    r"(?:(?:the|any|all|hot|long|contact|taking|using|drinking|playing|riding|having|wearing"
    r"|going|to)\s+)*"
    rf"(?:(?:{ACTIVITY}\s+)*{ACTIVITY}|(?:{QUALITY}\s+)+{THING}|stairs|caffeine|chips|nuts|popcorn"
    r"|straws?|aspirin|ibuprofen|naproxen|advil|motrin|aleve|nsaids?)"
    r"(?=\W*$|\s*[,&]|\s+(?:and|or|for|until|unless|while|during|because|since|please)\b)"
)
_LEAVES_OUT_SOMETHING_BAD = re.compile(
    rf"{_START}(?:skip|stop|quit|give\s+up|cut\s+out|(?:stay|keep)\s+off|put\s+off|postpone|delay)"
    rf"\s+(?={_OFTEN_BANNED})",
    re.IGNORECASE,
)
# "Stop aspirin after 7 days" says how long to take it. "For 7 days after surgery" is no such time.
_SAYS_WHEN_TO_STOP = re.compile(
    r"(?:(?!\b(?:for|until|unless|while|during)\b).)*"
    r"\b(?:if|when(?:ever)?|once|before|after|as\s+soon\s+as)\b",
    re.IGNORECASE,
)
# "Wait to put in the next drop" is about a step, and "wait 5 days to shower" says when to start.
_WAITS_TO_DO_IT = re.compile(
    rf"{_START}wait\s+to\s+(?!(?:take|use|put|apply)\b)(?={SURELY_AN_ACTIVITY})",
    re.IGNORECASE,
)


def in_plain_words(instruction: str) -> str:
    """ "Avoid hot tubs" for "skip hot tubs", and "do not drive" for "wait to drive"."""
    instruction = _WAITS_TO_DO_IT.sub(r"\g<lead_in>do not ", instruction)
    instruction = _KEEPS_FROM_ANYTHING.sub(r"\g<lead_in>avoid ", instruction)
    if _SAYS_WHEN_TO_STOP.match(instruction):
        return instruction
    return _LEAVES_OUT_SOMETHING_BAD.sub(r"\g<lead_in>avoid ", instruction)
