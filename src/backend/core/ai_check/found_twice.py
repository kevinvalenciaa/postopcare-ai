"""Leave out what the model reports more than once, in one answer or in two."""

from __future__ import annotations

from typing import Iterable

from core.ai_check.exact_words import find_words
from core.ai_check.record import Finding
from core.ai_check.reply import FindingKind


def without_repeats(findings: Iterable[Finding]) -> list[Finding]:
    """The findings that no other one says all of. Of two that say the same, the first."""
    widest: list[Finding] = []
    for finding in findings:
        if not any(_says_all_of(finding, other) for other in widest):
            widest = [other for other in widest if not _says_all_of(other, finding)]
            widest.append(finding)
    return widest


def _says_all_of(finding: Finding, other: Finding) -> bool:
    """Whether the other one says all that a finding says, and maybe more."""
    return (
        _is_as_grave(finding.kind, other.kind)
        and finding.belongs_under is other.belongs_under
        and _quotes_all_of(finding, other)
    )


def _is_as_grave(kind: FindingKind, other: FindingKind) -> bool:
    """Whether the other kind of mistake is the same one, or a graver one."""
    # The model calls a lost "not" either of the two. But a reviewer who doesn't miss the part that
    # is left out has not agreed to another meaning.
    return other is kind or (kind, other) == (FindingKind.left_out, FindingKind.other_meaning)


def _quotes_all_of(finding: Finding, other: Finding) -> bool:
    words = {quoted.key: quoted.words for quoted in finding.lines}
    other_words = {quoted.key: quoted.words for quoted in other.lines}
    return (
        words.keys() == other_words.keys()
        and all(_is_inside(words[key], other_words[key]) for key in words)
        and _is_inside(finding.basis_words or "", other.basis_words or "")
    )


def _is_inside(words: str, other: str) -> bool:
    return words == other or find_words(words, other) is not None
