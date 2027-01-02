"""Instructions that nobody turns around, such as "Keep your cut dry" and "Wash your hands".

They say what to do even in a list that doesn't say whether it has dos or don'ts.
"""

from __future__ import annotations

import re

from core.quantities import NUMBER

BETWEEN_ITEMS = r"(?:[,;/&+•|]|\.(?=\s|$)|\b(?:and|or)\b)"
_WOUND = r"(?:cuts?|incisions?|wounds?|stitches|staples|bandages?|dressings?|splint|cast|skin)"
_OFTEN = r"(?:\s+(?:often|daily|(?:every|each|all)\s+day|a\s+lot|at\s+home))*"
# Unlike "Keep a pillow under your knee" and "Take short walks", which some patients must not do
_NEVER_A_DONT = re.compile(
    r"\W*(?:\d{1,2}[.)]\s+)?"
    rf"(?:(?:rest|relax|drink\s+(?:(?:plenty|lots)\s+of\s+)?(?:water|fluids)){_OFTEN}"
    r"|get\s+(?:enough|(?:plenty|lots)\s+of)\s+(?:rest|sleep)"
    rf"|wash\s+your\s+hands{_OFTEN}"
    rf"(?:\s+(?:before\s+and\s+after|before|after)\s(?:(?!{BETWEEN_ITEMS}).)+)?"
    r"|keep\s+(?:all\s+)?your\s+(?:follow-up\s+)?(?:visits?|appointments?)"
    rf"|keep\s+(?:your|the)\s+{_WOUND}\s+(?:clean|dry|clean\s+and\s+dry|dry\s+and\s+clean)"
    rf"(?:\s+for\s+(?:the\s+(?:first|next)\s+)?{NUMBER}\s+(?:hours?|days?|weeks?))?)\.?",
    re.IGNORECASE,
)


def is_never_a_dont(text: str) -> bool:
    """Also with a bullet or a number before it and a period after it."""
    return _NEVER_A_DONT.fullmatch(text) is not None
