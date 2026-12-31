"""Lines that are only right on the day they were written, such as "in 2 weeks" or "tomorrow".

The patient reads the guide day by day. On day 10, "in 2 weeks" is already the wrong date.
"""

from __future__ import annotations

import re
from typing import Iterator, Optional

from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide
from core.named_stages import is_numbered
from core.quantities import quantities

_FROM_SURGERY = re.compile(
    r"\b(?:after|from|(?:day|night|weeks?|months?) of|since|following) (?:\w+ )?"
    r"(?:surgery|operation|procedure)\b"
    r"|\bafter (?:you (?:get|go|are|leave)|going|leaving|discharge)\b",
    re.IGNORECASE,
)
_A_DAY = r"(?:day|night|morning|evening|afternoon|week|weekend|month|\w+day)"
_NAMED_DAY = re.compile(
    rf"\b(?:tomorrow|tonight|yesterday|week after next|(?:this|coming|next) {_A_DAY})\b",
    re.IGNORECASE,
)
_REST_OF_THE_DAY = re.compile(r"\bthe (?:rest|remainder) of the (?:day|week)\b", re.IGNORECASE)
# "On Tuesday" could be any week. "On Tuesday, March 3" and "closed on Sunday" are clear.
_WEEKDAY = re.compile(
    r"\b(?:on|by|until|before|after|from) (?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day\b"
    r"(?!,? (?:\w+ )?\d| through| to| and| or)",
    re.IGNORECASE,
)
_NOW = re.compile(r"\b(?:starting|beginning|as of|for|right) now\b(?! on)", re.IGNORECASE)
_OPENING_HOURS = re.compile(r"\b(?:open|closed?)\b", re.IGNORECASE)
_TODAY = re.compile(r"\btoday\b(?!'s|’s)", re.IGNORECASE)
_CALL = re.compile(r"\b(?:call|phone|contact)\b", re.IGNORECASE)

_NEXT = re.compile(r"\b(?:the|these|your) (?:next|coming)\s+(?:about\s+)?$", re.IGNORECASE)
_IN = re.compile(
    r"\b(?:in|within)\s+(?:about\s+|around\s+|another\s+|the next\s+)?$", re.IGNORECASE
)
_ANOTHER = re.compile(r"\banother\s+$", re.IGNORECASE)
_FROM_NOW = re.compile(r"^\s+from (?:now|today)\b", re.IGNORECASE)
_MORE_AFTER = re.compile(r"^\s+longer\b", re.IGNORECASE)
_THEN = re.compile(r"\b(?:then|after that)\b", re.IGNORECASE)
# "Bruises fade in 2 weeks" says how long it takes. "If you're no better in 2 days" counts from
# the day it starts.
_TAKES_TIME = re.compile(
    r"\b(?:recover\w*|heal\w*|goes?|going|fad\w+|dissolv\w+|improv\w+|better|falls?|come off"
    r"|settles?|lasts?|if|wears?|normal|most (?:people|patients)|many (?:people|patients))\b",
    re.IGNORECASE,
)


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for line in guide.lines:
        for sentence in line.sentences:
            words = _words_counting_from_today(sentence)
            if words:
                yield Problem(
                    key=key_for(Kind.counts_from_today, words_key(sentence)),
                    kind=Kind.counts_from_today,
                    message=(
                        f"“{words}” counts from the day the patient reads it. "
                        "Count from surgery, as in “2 weeks after surgery”."
                    ),
                    needs=(Need.days_after_surgery,),
                    lines=(line.statement,),
                    passages=guide.passages_about(sentence),
                    words=(words,),
                )


def _words_counting_from_today(sentence: str) -> Optional[str]:
    if _FROM_SURGERY.search(sentence):
        return None
    named = _NAMED_DAY.search(sentence) or _REST_OF_THE_DAY.search(sentence)
    if named:
        return named[0]
    weekday = _WEEKDAY.search(sentence)
    if weekday and not _OPENING_HOURS.search(sentence):
        return weekday[0]
    today = _TODAY.search(sentence) or _NOW.search(sentence)
    if today and not _CALL.search(sentence[: today.start()]):
        return today[0]
    return _length_from_today(sentence)


def _length_from_today(sentence: str) -> Optional[str]:
    for amount in quantities(sentence):
        if not amount.is_time_limit or is_numbered(amount):
            continue
        before, after = sentence[: amount.start], sentence[amount.end :]
        if match := _FROM_NOW.search(after):
            return f"{amount.words}{match[0]}"
        for opening in (_NEXT, _ANOTHER):
            if match := opening.search(before):
                return f"{match[0].strip()} {amount.words}"
        if _MORE_AFTER.search(after):
            return f"{amount.words} longer"
        is_a_date = (match := _IN.search(before)) and not _TAKES_TIME.search(before)
        if is_a_date:
            return f"{match[0].strip()} {amount.words}"
    return _more_time(sentence)


def _more_time(sentence: str) -> Optional[str]:
    match = re.search(r"\b\w+ more (?:days?|nights?|weeks?|months?)\b", sentence, re.IGNORECASE)
    is_staged = _THEN.search(sentence)
    return match[0] if match and not is_staged else None
