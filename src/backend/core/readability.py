"""The Flesch-Kincaid grade level of a text."""

from __future__ import annotations

import re
from dataclasses import dataclass

_VOWELS = "aeiouy"
_WORD = re.compile(r"\b[a-zA-Z]+\b")
# A period inside a number, as in "101.5", ends nothing.
_SENTENCE_BREAK = re.compile(
    r"[.!?]+(?=[\s\"”’)*]|$)"
    r"|\n\s*\n"
    r"|\n\s*(?=(?:[-*•]|\d{1,2}[.)])\s)"  # a bullet or a numbered step
)


def count_syllables(word: str) -> int:
    """Estimate syllables in a single English word. Heuristic, ~95% accurate.

    Algorithm: count vowel groups, subtract trailing 'e', floor at 1.
    """
    word = word.lower()
    if not word:
        return 0
    count = 0
    prev_vowel = False
    for ch in word:
        is_vowel = ch in _VOWELS
        if is_vowel and not prev_vowel:
            count += 1
        prev_vowel = is_vowel
    if word.endswith("e") and count > 1:
        count -= 1
    return max(1, count)


@dataclass
class ReadabilityScore:
    grade_level: float
    sentence_count: int


def _sentences(text: str) -> list[str]:
    """Sentences, and bullets even if they have no period."""
    return [part for part in _SENTENCE_BREAK.split(text) if _WORD.search(part)]


def score(text: str) -> ReadabilityScore:
    words = _WORD.findall(text)
    if not words:
        return ReadabilityScore(grade_level=0.0, sentence_count=0)

    sentence_count = len(_sentences(text))
    words_per_sentence = len(words) / sentence_count
    syllables_per_word = sum(map(count_syllables, words)) / len(words)
    return ReadabilityScore(
        grade_level=0.39 * words_per_sentence + 11.8 * syllables_per_word - 15.59,
        sentence_count=sentence_count,
    )
