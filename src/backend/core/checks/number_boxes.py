"""Put a box into a line's own words, wherever the clinician has to give a number.

"No heavy lifting." becomes "Don’t lift more than [pounds] for [time]." The app never suggests
a number. The clinician sees the finished line before it is saved, and can still change it.
"""

from __future__ import annotations

import re
from typing import Iterable, NamedTuple, Optional

from core.blanks import BLANK
from core.checks.findings import Amount, FillIn, LineToFill, Need, NumberBox
from core.quantities import NUMBER, vague_lengths
from db.models import Statement

# Stand in for the boxes while a sentence is reworded. No sheet has these characters.
_MARKS = {
    "\ue000": Amount.pounds,
    "\ue001": Amount.time,
    "\ue002": Amount.temperature,
    "\ue003": Amount.times_a_day,
}
_MARK_OF = {amount: mark for mark, amount in _MARKS.items()}
_POUNDS, _TIME = _MARK_OF[Amount.pounds], _MARK_OF[Amount.time]
_TEMPERATURE = _MARK_OF[Amount.temperature]

_THINGS = (
    r"(?:objects?|things?|items?|loads?|bags?|boxes|weights?|groceries|stuff|furniture)"
)
# The first one that fits is used.
_WEIGHT_WORDINGS = [
    (re.compile(pattern, re.IGNORECASE), wording)
    for pattern, wording in (
        (
            r"^no heavy lifting(?=\s*(?:$|[.!;,(]|(?:for|until|while|during|after|before)\b))",
            f"Don’t lift more than {_POUNDS}",
        ),
        (r"\bheavy lifting\b", f"lifting over {_POUNDS}"),
        (r"\b(?:light|limited) lifting\b", f"lifting up to {_POUNDS}"),
        (r"\blimit lifting\b", f"limit lifting to {_POUNDS}"),
        (
            r"\b((?:any|no|some)thing)(?: too| that is| that’s| that's)? heavy\b",
            rf"\1 over {_POUNDS}",
        ),
        (rf"\bheavy ({_THINGS})\b", rf"\1 over {_POUNDS}"),
        (rf"\blight ({_THINGS})\b", rf"\1 up to {_POUNDS}"),
        (r"\btoo much weight\b", f"more than {_POUNDS}"),
    )
]
_MOST_WEIGHT = f"The most you may lift is {_POUNDS}."

_VAGUE_LENGTH_PARTS = re.compile(
    r"^(?P<before>(?:for|in|after|over|within) |the (?:first|next|last) )?.*?"
    r"(?P<after> after (?:your )?(?:surgery|operation))?$",
    re.IGNORECASE,
)
# "Don’t drive, and ask someone to help you" and "Don’t drive because the pills make you sleepy".
_ANOTHER_STEP = "ask|call|eat|get|have|keep|let|rest|take|use|walk|wear"
_REST_OF_THE_SENTENCE = re.compile(
    rf"(?:\s*,? (?:because|since|so|and (?:{_ANOTHER_STEP}))\b.*|\s*[.!]*)$",
    re.IGNORECASE | re.DOTALL,
)

_FEVER = re.compile(
    r"\bfever\b|(?<!your )(?<!the )(?<!room )(?<!water )\btemperature\b", re.IGNORECASE
)
_LOWEST_FEVER = f"A fever is {_TEMPERATURE} or higher."

_UNIT = r"(?:hours?|hrs?|days?|nights?|weeks?|wks?|months?|years?)"
# "2 days" fits wherever "24 hours" stood. "Day 2", "the third day" and "right away" may not.
_FITS_ANYWHERE = re.compile(
    rf"(?:{NUMBER}(?:\s*(?:-|–|—|to|or|and)\s*{NUMBER})? {_UNIT}"
    rf"|(?:an?|the first) {_UNIT}(?: or (?:two|so))?)",
    re.IGNORECASE,
)


class Place(NamedTuple):
    """Where a line gives an amount that another one contradicts."""

    line: Statement
    start: int
    end: int
    amount: Amount

    @property
    def words(self) -> str:
        return self.line.text[self.start : self.end]


def boxes_for_gaps(line: Statement, gaps: dict[Need, str]) -> FillIn:
    """A box for each number that a sentence of the line lacks."""
    text = line.text
    for sentence in dict.fromkeys(gaps.values()):
        filled = sentence
        for need in (need for need, lacking in gaps.items() if lacking == sentence):
            filled = _WITH_A_BOX[need](filled)
        text = text.replace(sentence, filled, 1)
    return FillIn(lines=(_split(line, text),))


def boxes_for_a_limit(line: Statement) -> FillIn:
    """The blanks of a line in core/drafting/fixed_lines.py. "More than ____" is a weight."""
    text = line.text.replace(f"more than {BLANK}", f"more than {_POUNDS}").replace(
        BLANK, _TIME
    )
    return FillIn(lines=(_split(line, text),))


def boxes_for_a_fever(lines: Iterable[Statement]) -> FillIn:
    return FillIn(
        lines=tuple(_split(line, _with_a_temperature(line.text)) for line in lines)
    )


def boxes_for_one_answer(places: Iterable[Place]) -> Optional[FillIn]:
    """A box in place of each clashing amount. None if another amount may not fit there."""
    places = list(dict.fromkeys(places))
    if not all(map(_can_be_swapped, places)):
        return None
    lines = dict.fromkeys(place.line for place in places)
    return FillIn(
        lines=tuple(
            _split(
                line, _with_boxes_at(line.text, [p for p in places if p.line is line])
            )
            for line in lines
        ),
        choices=tuple(dict.fromkeys(place.words for place in places)),
    )


def _can_be_swapped(place: Place) -> bool:
    return place.amount is not Amount.time or bool(
        _FITS_ANYWHERE.fullmatch(place.words)
    )


def _with_boxes_at(text: str, places: list[Place]) -> str:
    for place in sorted(places, key=lambda place: place.start, reverse=True):
        text = text[: place.start] + _MARK_OF[place.amount] + text[place.end :]
    return text


def _with_a_weight(sentence: str) -> str:
    for pattern, wording in _WEIGHT_WORDINGS:
        reworded, count = pattern.subn(wording, sentence, count=1)
        if count:
            return (
                reworded[0].upper() + reworded[1:]
                if sentence[0].isupper()
                else reworded
            )
    return _followed_by(sentence, _MOST_WEIGHT)


def _with_a_length(sentence: str) -> str:
    vague = vague_lengths(sentence)[0]
    around = _VAGUE_LENGTH_PARTS.match(vague)
    length = f"{around['before'] or ''}{_TIME}{around['after'] or ''}"
    return sentence.replace(vague, length, 1)


def _with_an_end(sentence: str) -> str:
    """ "Don’t drive." as "Don’t drive for 2 weeks." """
    rest = _REST_OF_THE_SENTENCE.search(sentence).start()
    return f"{sentence[:rest]} for {_TIME}{sentence[rest:]}"


def _with_a_temperature(text: str) -> str:
    reworded, count = _FEVER.subn(rf"\g<0> over {_TEMPERATURE}", text, count=1)
    return reworded if count else _followed_by(text, _LOWEST_FEVER)


_WITH_A_BOX = {
    Need.pounds: _with_a_weight,
    Need.length: _with_a_length,
    Need.end: _with_an_end,
}


def _followed_by(text: str, sentence: str) -> str:
    stop = "" if text.rstrip().endswith((".", "!", "?")) else "."
    return f"{text.rstrip()}{stop} {sentence}"


def _split(line: Statement, text: str) -> LineToFill:
    parts = re.split(f"([{''.join(_MARKS)}])", text)
    return LineToFill(
        line=line,
        parts=tuple(NumberBox(_MARKS[p]) if p in _MARKS else p for p in parts if p),
    )
