"""Spot a blank that nobody filled in: "See Dr. ____ on ____", "Take ___ tablets", "[date]"."""

from __future__ import annotations

import re

BLANK = "____"  # as the app writes one
_FIELD = (
    r"(?:dates?|times?|days?|weeks?|months?|hours?|numbers?|names?|phone|amount|dose|doctor|dr"
    r"|surgeon|provider|physician|nurse|clinic|office|hospital|pharmacy|address|location|weight"
    r"|pounds|lbs?|medicines?|medications?|drug|procedure|surgery|patient|reason|blank|here|tbd)"
)
# "[date]" and "[phone number]" are to fill in. "[acetaminophen]" and "[10 lb]" already say it.
_FIELD_NAME = (
    rf"(?:(?:insert|enter|fill|add|select|choose|specify)\b[^\[\]{{}}<>()]*"
    rf"|(?=[^\d\[\]{{}}<>]*\b{_FIELD}\b)[^\s\d\[\]{{}}<>]+(?:\s[^\s\d\[\]{{}}<>]+){{0,2}})"
)
_BLANK = re.compile(
    rf"""
    _{{2,}}
    |(?<!\S)_(?!\w)                    # "_ _ _", and one alone
    |(?<![\w.])\.{{4,}}|\.{{8,}}|…{{2,}}  # "normal...." only trails off
    |(?<!\S)[-–—]{{4,}}(?!\S)
    |(?<=[\w.][ ])\*{{3}}(?!\*)       # "in *** weeks"
    |\(\s*\)|\[\s*\]
    |\[\s*{_FIELD_NAME}\s*\]|{{\s*{_FIELD_NAME}\s*}}|<\s*{_FIELD_NAME}\s*>
    |\((?:insert|fill\ in)\b[^()]*\)
    |(?<=\w\s)\[x\]                    # "in [X] weeks". In front of a line it's a tick.
    |\bx{{2,}}\b|\btbd\b
    """,
    re.IGNORECASE | re.VERBOSE,
)
# "*** CALL US ***"
_EMPHASIS = re.compile(r"^\s*\*{3}[^*]+\*{3}", re.MULTILINE)


def blanks(text: str) -> list[str]:
    """Every blank in a text, as written."""
    return [match[0] for match in _BLANK.finditer(_EMPHASIS.sub("", text))]
