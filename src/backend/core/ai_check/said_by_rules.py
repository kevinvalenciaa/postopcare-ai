"""Whether a rule already says what the model found, so that nobody has to settle it twice.

A rule can be wrong. So it only stands in for a finding about the very words that it means, and
never for what else the model found on the line.
"""

from __future__ import annotations

import re
from itertools import combinations
from typing import Sequence

from core.ai_check.exact_words import find_words
from core.ai_check.record import Finding
from core.ai_check.reply import FindingKind
from core.ai_check.shown import basis_of
from core.checks.findings import Kind, Problem
from core.checks.subjects import subjects_in, words_on
from core.quantities import quantities
from core.wording import content_words, sentences
from db.models import Statement

_DIFFERS_FROM_THE_SOURCE = {Kind.changed_number, Kind.dropped_dont}
_SAID_BY_RULES = {
    FindingKind.other_meaning: _DIFFERS_FROM_THE_SOURCE,
    FindingKind.left_out: {*_DIFFERS_FROM_THE_SOURCE, Kind.left_out_part},
    FindingKind.wrong_heading: {Kind.warning_level},
    FindingKind.contradiction: {Kind.contradiction},
    FindingKind.vague: {Kind.vague, Kind.blank, Kind.counts_from_today},
}
# What stands on either side of one of these can be wrong by itself.
_JOINT = re.compile(
    r"[,;\n]|\b(?:and|or|but|if|unless|until|till|when|while|once|except)\b", re.IGNORECASE
)
_MARK = "■"  # in a quote, in place of the words that the rule means


def is_said_by(rule: Problem, finding: Finding, lines: Sequence[Statement]) -> bool:
    if rule.kind not in _SAID_BY_RULES[finding.kind]:
        return False
    if not all(line in rule.lines for line in lines):
        return False
    if rule.kind is Kind.changed_number and not _differs_only_in_number(rule, finding, lines[0]):
        return False
    if rule.kind is Kind.contradiction and not _differ_only_in_amount(rule, finding, lines):
        return False
    said = [(quoted.words, rule.words) for quoted in finding.lines if rule.words]
    if rule.source_words:
        said.append((finding.basis_words or "", rule.source_words))
    return bool(said) and all(_says_no_more(quote, words) for quote, words in said)


def _differs_only_in_number(rule: Problem, finding: Finding, line: Statement) -> bool:
    """Whether the line and its source say the same in the quotes, once the number is taken out."""
    basis = basis_of(line)
    if basis is None:
        return False
    text, words = (_without(rule.words, each) for each in (line.text, finding.lines[0].words))
    source_text, source_words = (
        _without(rule.source_words, each) for each in (basis.text, finding.basis_words or "")
    )
    return _has(source_text, words) and _has(text, source_words)


def _differ_only_in_amount(rule: Problem, finding: Finding, lines: Sequence[Statement]) -> bool:
    """Not if each side says something else too: "sitting down after" and "standing up after"."""
    named = frozenset().union(*(_words_for_its_subjects(line.text) for line in lines))
    sides = [
        content_words(part) - named
        for quoted in finding.lines
        for sentence in sentences(_with_marks_for(rule.words, quoted.words))
        for part in _JOINT.split(sentence)
        if _MARK in part
    ]
    return not any(one - other and other - one for one, other in combinations(sides, 2))


def _words_for_its_subjects(text: str) -> frozenset[str]:
    """ "Shower", and "keep" and "dry" without what stands between them."""
    named = [words.split() for subject in subjects_in(text) for words in words_on(subject, text)]
    return content_words(" ".join(f"{words[0]} {words[-1]}" for words in named if words))


def _has(text: str, words: str) -> bool:
    return not re.search(r"\w", words) or find_words(words, text) is not None


def _without(number: Sequence[str], text: str) -> str:
    return _with_marks_for(number, text).replace(_MARK, " ")


def _says_no_more(quote: str, rule_words: Sequence[str]) -> bool:
    """Whether every part of a quote has words that the rule means, and no amount besides."""
    marked = _with_marks_for(rule_words, quote)
    parts = [part for part in _JOINT.split(marked) if re.search(rf"\w|{_MARK}", part)]
    return bool(parts) and all(_MARK in part for part in parts) and not quantities(marked)


def _with_marks_for(rule_words: Sequence[str], quote: str) -> str:
    for words in sorted(rule_words, key=len, reverse=True):
        while found := find_words(words, quote):
            quote = quote.replace(found, _MARK)
    return quote
