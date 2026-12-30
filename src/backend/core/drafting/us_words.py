"""UK words that a published page has, in the words of a US clinic."""

from __future__ import annotations

import re

_KEYHOLE = re.compile(r"\bkeyhole\b", re.IGNORECASE)
_A_AND_E = re.compile(r"\bA&E\b")


def in_us_words(passage: str) -> str:
    """A passage as a line. A model that drafts one has to say where to go in its own words."""
    return _A_AND_E.sub("the emergency room", laparoscopic_for_keyhole(passage))


def laparoscopic_for_keyhole(text: str) -> str:
    """The NHS says "keyhole", and the model repeats it. US clinics say "laparoscopic surgery"."""
    return _KEYHOLE.sub(
        lambda word: "Laparoscopic" if word[0][0].isupper() else "laparoscopic", text
    )
