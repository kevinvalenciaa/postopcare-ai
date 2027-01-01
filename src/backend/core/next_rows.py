"""Whether a text may run on into the next row of a sheet, where a paste lost the line break.

What stands in the next row can say something else entirely, so it must not count as a part of
the first one.
"""

from __future__ import annotations

import re

# "101°F", "101 ° or higher" and "over 101° for 2 days", unlike "at 8 ° No tub baths"
_DEGREES = re.compile(
    r"(?<=\d)(?:°| °(?=\s?(?:[fc]|fahrenheit|celsius|or|and)\b|\W*$))", re.IGNORECASE
)
_BETWEEN_NUMBERS = re.compile(r"(?<=\d)(?:\s?[-–—]\s?|/)(?=\d)")
_COMPARES = re.compile(r"[<>≤≥~≈]=?\s*(?=\d)|(?<=\d)\+(?=\s|$)")  # ">10 lb", "10+ lb"
# "►", "|" and any other sign may be the bullet of a next row. So may "2)" and the "o" that a round
# bullet turns into.
_MAY_START_A_ROW = re.compile(
    r"[^\w\s,.!?:'\"()%&-]|_|\s-|-\s|\b\w{1,2}\)\s|(?-i:\s(?:[b-z]|[^\W\d_A-Za-z])\s)"
)

# What follows a name or a list and can only go on with it, as in "with food".
ENDS_OR_GOES_ON = (
    r"(?=\W*$|\s+(?:for|until|till|unless|while|when|if|after|before|during|in|on|at|or|with"
    r"|without|near|that|than|to|as|like|such|because|from|of|around|between|under|over|x)\b)"
)
# "Do not smoke Drink water" lost its full stop. "Do not use Advil with food" names a medicine.
_CAPITAL = re.compile(
    rf"\b([\w'-]+)\s+(?!(?:Dr|St)\b)[A-Z][a-z][\w-]*(?i:(?P<ends>{ENDS_OR_GOES_ON}))?"
)
_BEFORE_A_NAME = re.compile(
    r"(?:tak|us|stopp|skipp|miss|start|restart|resum|mix)(?:e|ing)?|stop|skip|and|or|with|without|on"
    r"|extra|regular|of|to|by|as|than|until|before|after|unless|your|the|an?|more|any|no|from|for|in|at|if|both"
    r"|because|since|while|when|is|are|like|not",
    re.IGNORECASE,
)
# "Do Not Drive or Lift" is written like a heading.
_SMALL_WORD = re.compile(r"\b[a-z]{4,}")


def has_a_sign_of_a_next_row(text: str) -> bool:
    """For a text with straight quotes, without the bullet in front of it."""
    return _MAY_START_A_ROW.search(_without_signs_in_amounts(text)) is not None


def _without_signs_in_amounts(text: str) -> str:
    """ "2 to 3 times", "101 degrees F" and "10 lb", where a sign doesn't start a row."""
    text = _COMPARES.sub("", _BETWEEN_NUMBERS.sub(" to ", text))
    return _DEGREES.sub(" degrees ", text)


def may_go_on_in_the_next_row(text: str) -> bool:
    """Also for one without a sign, as "Do not smoke Drink water"."""
    return len(rows_in(text)) > 1


def rows_in(text: str) -> list[str]:
    """ "Do not smoke" and "Drink water" from "Do not smoke ► Drink water", also without a sign."""
    text = _without_signs_in_amounts(text)
    signs = [sign.span() for sign in _MAY_START_A_ROW.finditer(text)]
    capitals = _CAPITAL.finditer(text) if _SMALL_WORD.search(text) else ()
    breaks = [(capital.end(1), capital.end(1)) for capital in capitals if _is_no_name(capital)]
    rows, start = [], 0
    for end, next_start in sorted(signs + breaks):
        rows.append(text[start:end])
        start = max(start, next_start)
    return [row.strip() for row in [*rows, text[start:]]]


def _is_no_name(capital: re.Match[str]) -> bool:
    before = capital[1]
    if _BEFORE_A_NAME.fullmatch(before):
        return False
    return not (before[0].isupper() and capital["ends"] is not None)
