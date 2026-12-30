"""Correct a small misspelling of a word in the list, such as "galbladder".

A correction must never turn one operation into another, so a word stays as typed if it is short,
starts with another letter, is as close to a second word, or ends like another kind of operation:
"laminotomy" is no misspelt "laminectomy".
"""

from __future__ import annotations

from typing import Iterable

from core.surgeries.names import singular

SHORTEST_CORRECTED = 5
SHORTEST_WITH_TWO_MISTAKES = 9
KINDS_OF_OPERATION = (
    "ectomy", "otomy", "ostomy", "oscopy", "plasty", "pexy", "desis", "rrhaphy", "graphy", "lysis",
)  # fmt: skip


class Spelling:
    def __init__(self, known_words: Iterable[str], not_misspellings: Iterable[str]):
        known_words = set(known_words)
        self._known_words = known_words | set(map(singular, known_words))
        self._left_alone = self._known_words | set(not_misspellings)

    def corrected(self, word: str) -> str:
        """The word in the list that this one is a misspelling of, or the word as it is."""
        is_left_alone = not self._left_alone.isdisjoint({word, singular(word)})
        if is_left_alone or len(word) < SHORTEST_CORRECTED:
            return word
        distances = {
            known: mistakes_between(word, known)
            for known in self._known_words
            if self._could_be(word, known)
        }
        fewest = min(distances.values(), default=None)
        if fewest is None or fewest > _mistakes_allowed(word):
            return word
        closest = {
            singular(known)
            for known, distance in distances.items()
            if distance == fewest
        }
        return closest.pop() if len(closest) == 1 else word

    @staticmethod
    def _could_be(word: str, known: str) -> bool:
        return (
            len(known) >= SHORTEST_CORRECTED
            and known[0] == word[0]
            and abs(len(known) - len(word)) <= _mistakes_allowed(word)
            and _kind_of_operation(word) in (None, _kind_of_operation(known))
        )


def _mistakes_allowed(word: str) -> int:
    return 2 if len(word) >= SHORTEST_WITH_TWO_MISTAKES else 1


def _kind_of_operation(word: str) -> str | None:
    return next(
        (ending for ending in KINDS_OF_OPERATION if word.endswith(ending)), None
    )


def mistakes_between(one: str, other: str) -> int:
    """How many letters are missing, extra, wrong or swapped with the next one."""
    before_last: list[int] = []
    last = list(range(len(other) + 1))
    for row, letter in enumerate(one, start=1):
        current = [row]
        for column, other_letter in enumerate(other, start=1):
            cost = min(
                last[column] + 1,
                current[column - 1] + 1,
                last[column - 1] + (letter != other_letter),
            )
            is_swap = (
                row > 1
                and column > 1
                and letter == other[column - 2]
                and one[row - 2] == other_letter
            )
            current.append(min(cost, before_last[column - 2] + 1) if is_swap else cost)
        before_last, last = last, current
    return last[-1]
