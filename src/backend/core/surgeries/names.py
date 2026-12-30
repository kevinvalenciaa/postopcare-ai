"""Reduce a surgery's name to the words that tell it from another one.

"Right total knee replacements" and "total replacement of the knee" both become the words
"total", "knee" and "replacement". No other word is ever dropped: one that the list doesn't know,
such as "revision", can make it another operation.
"""

from __future__ import annotations

import re
from typing import Iterable, Iterator, Mapping

SIDES = frozenset("left right both bilateral sided side l r lt rt b/l".split())
SMALL_WORDS = frozenset("the a an of my her his their got had has".split())
CLINIC_WORDS = frozenset(
    "patient pt s/p status post postop op elective scheduled".split()
)
IGNORED_WORDS = SIDES | SMALL_WORDS | CLINIC_WORDS

_IN_BRACKETS = re.compile(r"[(\[]([^()\[\]]*)[)\]]")
_POSSESSIVE = re.compile(r"['’]s?\b|['’]")
# "T&A", "C/S" and "s/p" are one word each. Any other "&" means "and", and "/" splits words.
_PAIR_OF_LETTERS = r"(?<![^\W_])[a-z][&/][a-z](?![^\W_])"
_WORD = re.compile(rf"{_PAIR_OF_LETTERS}|[^\W_]+|[&+]")
_AND = {"&": "and", "+": "and"}
_WITH = re.compile(r"\bw/")
# "L4-L5", "C5-6" and "L5/S1" say which part of the spine.
_SPINE_LEVEL = re.compile(r"\b([ctls])\d{1,2}(?:\s*[-–/]\s*[ctls]?\d{1,2})*\b")
_SPINE_PARTS = {"c": "cervical", "t": "thoracic", "l": "lumbar", "s": "sacral"}
# How many vessels a heart bypass has: "CABG x3".
_COUNT = re.compile(r"\bx\s?\d\b")


def parts_of(name: str) -> list[str]:
    """What is outside the brackets, and what is in each pair: "Knee replacement (TKR)"."""
    return [_IN_BRACKETS.sub(" ", name), *_IN_BRACKETS.findall(name)]


def split_words(name: str) -> list[str]:
    """In lower case, without punctuation."""
    text = _POSSESSIVE.sub("", name.casefold().replace(".", ""))
    text = _WITH.sub("with ", text)
    text = _SPINE_LEVEL.sub(lambda level: f" {_SPINE_PARTS[level[1]]} ", text)
    text = _COUNT.sub(" ", text)
    return [_AND.get(word, word) for word in _WORD.findall(text)]


def singular(word: str) -> str:
    if len(word) <= 3 or word.endswith(("ss", "us", "is")):
        return word
    if word.endswith("ies"):
        return f"{word[:-3]}y"
    return word.removesuffix("s")


class SameWords:
    """Puts one word or phrase in place of all that mean the same, such as "lap"."""

    def __init__(self, same_words: Mapping[str, str]):
        self._replacements = {
            tuple(map(singular, split_words(phrase))): split_words(meaning)
            for phrase, meaning in same_words.items()
        }
        self._longest = max(map(len, self._replacements), default=0)

    def replace_in(self, words: Iterable[str]) -> list[str]:
        """The words in the singular, with each phrase replaced."""
        return list(self._replaced([singular(word) for word in words]))

    def _replaced(self, words: list[str]) -> Iterator[str]:
        position = 0
        while position < len(words):
            length = self._length_of_phrase_at(words, position)
            phrase = tuple(words[position : position + max(length, 1)])
            yield from self._replacements.get(phrase, phrase)
            position += len(phrase)

    def _length_of_phrase_at(self, words: list[str], position: int) -> int:
        """The longest phrase wins: "robotic assisted" before "robotic"."""
        lengths = range(self._longest, 0, -1)
        fits = (
            n
            for n in lengths
            if tuple(words[position : position + n]) in self._replacements
        )
        return next(fits, 0)


def telling_words(words: Iterable[str]) -> frozenset[str]:
    return frozenset(words) - IGNORED_WORDS
