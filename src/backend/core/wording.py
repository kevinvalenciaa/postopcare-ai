"""Compare wording. Spacing and line breaks never count, so a list can be quoted on one line."""

from __future__ import annotations

import re
from typing import Iterable


def same_words(one: str, other: str) -> bool:
    return one.split() == other.split()


def is_word_for_word(passage: str, page: str) -> bool:
    """Whether a page holds this exact passage.

    Whole words only: "after 1" is not a passage of "after 10 days".
    """
    words = " ".join(passage.split())
    return bool(words) and f" {words} " in f" {' '.join(page.split())} "


def mentions_any(line: str, phrases: Iterable[str]) -> bool:
    """Whether a line holds one of these words or phrases, in any case."""
    alternatives = "|".join(re.escape(phrase) for phrase in phrases)
    return re.search(rf"(?<!\w)(?:{alternatives})(?!\w)", line, re.IGNORECASE) is not None
