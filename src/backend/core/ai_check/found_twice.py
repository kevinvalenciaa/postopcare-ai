"""Leave out what the model reports more than once, in one answer or in two."""

from __future__ import annotations

from typing import Iterable

from core.ai_check.exact_words import find_words
from core.ai_check.record import Finding
from core.ai_check.reply import FindingKind

# A lost "not" is a part left out, and gives the line another meaning. The model calls it either.
_DIFFERS_FROM_THE_BASIS = {FindingKind.other_meaning, FindingKind.left_out}


def without_repeats(findings: Iterable[Finding]) -> list[Finding]:
    """The first of all the findings that say the same about the same words."""
    kept: list[Finding] = []
    for finding in findings:
        if not any(_say_the_same(finding, earlier) for earlier in kept):
            kept.append(finding)
    return kept


def _say_the_same(one: Finding, other: Finding) -> bool:
    is_the_same_kind = one.kind is other.kind or {one.kind, other.kind} == _DIFFERS_FROM_THE_BASIS
    is_the_same_advice = one.belongs_under is other.belongs_under
    return is_the_same_kind and is_the_same_advice and _quote_the_same(one, other)


def _quote_the_same(one: Finding, other: Finding) -> bool:
    ones = {quoted.key: quoted.words for quoted in one.lines}
    others = {quoted.key: quoted.words for quoted in other.lines}
    return (
        ones.keys() == others.keys()
        and all(_overlap(words, others[key]) for key, words in ones.items())
        and _overlap(one.basis_words or "", other.basis_words or "")
    )


def _overlap(one: str, other: str) -> bool:
    is_inside = find_words(one, other) or find_words(other, one)
    return one == other or is_inside is not None
