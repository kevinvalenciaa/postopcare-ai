"""Find what a typed name means in the list of surgeries.

A name matches only if every word in it is accounted for: it is part of one listed name, or says
nothing about which operation it is, such as "right". So "revision knee replacement" finds nothing
rather than a knee replacement. The wrong surgery would mean the wrong advice.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Iterable, Iterator, Optional

from core.surgeries.catalog import Catalog, NotAnOperation, Surgery, load_catalog
from core.surgeries.names import IGNORED_WORDS, SameWords, parts_of, split_words, telling_words
from core.surgeries.spelling import Spelling

SURGERY = "surgery"  # what "operation" and "procedure" are read as, too


@dataclass(frozen=True)
class Match:
    surgery: Surgery


@dataclass(frozen=True)
class AskWhich:
    """The name could mean any of these, or an operation that isn't listed."""

    choices: tuple[Surgery, ...]


Answer = Match | AskWhich | NotAnOperation
Words = frozenset[str]


class SurgerySearch:
    def __init__(self, catalog: Catalog):
        self._same_words = SameWords(catalog.same_words)
        self._answers = self._index(catalog)
        self._spelling = Spelling(
            known_words=self._words_in(catalog), not_misspellings=catalog.not_misspellings
        )

    def find(self, typed: str) -> Optional[Answer]:
        return self._read(typed, self._corrected_words)

    def find_as_spelled(self, typed: str) -> Optional[Answer]:
        return self._read(typed, self._telling_words)

    def _read(self, typed: str, words_in: Callable[[str], Words]) -> Optional[Answer]:
        """The name as a whole, as in "Hernia repair (inguinal)", or else each part of it."""
        whole = self._answer_to(words_in(typed))
        if whole:
            return whole
        parts = [words for part in parts_of(typed) if (words := words_in(part))]
        return _agreed([self._answer_to(words) for words in parts]) if len(parts) > 1 else None

    def _answer_to(self, words: Words) -> Optional[Answer]:
        if words in self._answers:
            return self._answers[words]
        without_surgery = self._answers.get(words - {SURGERY})
        # "Concussion surgery" is no concussion.
        return None if isinstance(without_surgery, NotAnOperation) else without_surgery

    def _corrected_words(self, name: str) -> Words:
        return self._read_words(self._spelling.corrected(word) for word in split_words(name))

    def _telling_words(self, name: str) -> Words:
        return self._read_words(split_words(name))

    def _read_words(self, words: Iterable[str]) -> Words:
        return telling_words(self._same_words.replace_in(words))

    def _index(self, catalog: Catalog) -> dict[Words, Answer]:
        surgeries = {surgery.id: surgery for surgery in catalog.surgeries}
        answers: dict[Words, Answer] = {}
        for name, answer in _names_and_answers(catalog, surgeries):
            words = self._telling_words(name)
            if answers.setdefault(words, answer) != answer:
                raise ValueError(f"“{name}” is listed with two meanings")
        return answers

    @staticmethod
    def _words_in(catalog: Catalog) -> set[str]:
        names = [
            *(name for surgery in catalog.surgeries for name in surgery.all_names),
            *(part for surgery in catalog.surgeries for part in surgery.body_parts),
            *(name for unclear in catalog.unclear_names for name in unclear.names),
            *(name for each in catalog.not_operations for name in each.all_names),
            *catalog.same_words.keys(),
            *catalog.same_words.values(),
        ]
        return {word for name in names for word in split_words(name)} | IGNORED_WORDS


def _names_and_answers(
    catalog: Catalog, surgeries: dict[str, Surgery]
) -> Iterator[tuple[str, Answer]]:
    for surgery in catalog.surgeries:
        for name in surgery.all_names:
            yield name, Match(surgery)
            yield from ((f"{name} {part}", Match(surgery)) for part in surgery.body_parts)
    for part, choices in _surgeries_by_body_part(catalog).items():
        yield part, AskWhich(tuple(choices))
    for unclear in catalog.unclear_names:
        choices = tuple(surgeries[id] for id in unclear.could_be)
        yield from ((name, AskWhich(choices)) for name in unclear.names)
    for not_an_operation in catalog.not_operations:
        yield from ((name, not_an_operation) for name in not_an_operation.all_names)


def _surgeries_by_body_part(catalog: Catalog) -> dict[str, list[Surgery]]:
    by_part: dict[str, list[Surgery]] = {}
    for surgery in catalog.surgeries:
        for part in surgery.body_parts:
            by_part.setdefault(part, []).append(surgery)
    return by_part


def _agreed(answers: list[Optional[Answer]]) -> Optional[Answer]:
    """What all parts of a name can mean, such as "Gallbladder removal (lap chole)"."""
    if all(answer == answers[0] for answer in answers):
        return answers[0]
    possible = [_possible(answer) for answer in answers]
    shared = tuple(each for each in possible[0] if all(each in others for others in possible))
    if not shared:
        return None
    is_sure = any(isinstance(answer, Match) for answer in answers)
    return Match(shared[0]) if is_sure else AskWhich(shared)


def _possible(answer: Optional[Answer]) -> tuple[Surgery, ...]:
    match answer:
        case Match(surgery):
            return (surgery,)
        case AskWhich(choices):
            return choices
        case _:
            return ()


@lru_cache
def _search() -> SurgerySearch:
    return SurgerySearch(load_catalog())


def find_surgery(typed: str) -> Optional[Answer]:
    """What a typed name means, forgiving small misspellings. None if the list doesn't have it."""
    return _search().find(typed)


def surely_named(name: str) -> Optional[Surgery]:
    """The surgery that a name means exactly as it is spelled."""
    answer = _search().find_as_spelled(name)
    return answer.surgery if isinstance(answer, Match) else None
