"""Whether a rule already says what the model found, so that nobody has to settle it twice.

A rule can be wrong. So it only stands in for a finding about the very words that it means, and
never for what else the model found on the line.
"""

from __future__ import annotations

import re
from typing import Sequence

from core.ai_check.exact_words import find_words
from core.ai_check.record import Finding
from core.ai_check.reply import FindingKind
from core.checks.findings import Kind, Problem
from core.quantities import quantities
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
    said = [(quoted.words, rule.words) for quoted in finding.lines if rule.words]
    if rule.source_words:
        said.append((finding.basis_words or "", rule.source_words))
    return bool(said) and all(_says_no_more(quote, words) for quote, words in said)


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
