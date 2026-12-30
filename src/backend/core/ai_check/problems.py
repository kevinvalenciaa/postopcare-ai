"""Turn what the model found into problems to settle. The code writes every message."""

from __future__ import annotations

from typing import Collection, Iterator, Mapping, Optional

from core.ai_check.fingerprint import fingerprint
from core.ai_check.found_twice import without_repeats
from core.ai_check.record import Finding, ai_check_of
from core.ai_check.reply import FindingKind
from core.ai_check.said_by_rules import is_said_by
from core.ai_check.shown import Basis, BasisKind, basis_of, heading_of, seen_key
from core.checks.findings import AiFinding, Kind, Problem, SourcePassage, key_for
from db.models import ActionLevel, GuideVersion, Statement

_KIND_OF = {
    FindingKind.other_meaning: Kind.other_meaning,
    FindingKind.left_out: Kind.left_out_part,
    FindingKind.wrong_heading: Kind.wrong_heading,
    FindingKind.contradiction: Kind.contradiction,
    FindingKind.vague: Kind.vague,
}
_WARNINGS = {ActionLevel.call_911, ActionLevel.call_clinic}
_ROWS_BEFORE, _ROWS_AFTER = 3, 1


def problems_found_by_ai(version: GuideVersion, by_rules: Collection[Problem]) -> list[Problem]:
    """The findings about lines that are still as they were, without what a rule says already."""
    check = ai_check_of(version)
    lines_by_key = {seen_key(line): line for line in version.statements}
    news = [
        finding
        for finding in (check.findings if check else ())
        if _is_news(finding, _lines_of(finding, lines_by_key), by_rules)
    ]
    # Only now, or a finding that a rule hides would hide a wider one with it.
    return [_problem(each, _lines_of(each, lines_by_key)) for each in without_repeats(news)]


def _is_news(finding: Finding, lines: list[Statement], by_rules: Collection[Problem]) -> bool:
    return bool(lines) and not any(is_said_by(rule, finding, lines) for rule in by_rules)


def _lines_of(finding: Finding, lines_by_key: Mapping[str, Statement]) -> list[Statement]:
    """Empty if one of them has changed or is gone."""
    found = [lines_by_key.get(quoted.key) for quoted in finding.lines]
    return found if all(found) else []


def _problem(finding: Finding, lines: list[Statement]) -> Problem:
    basis = basis_of(lines[0]) if finding.basis_words else None
    return Problem(
        key=_key(finding),
        kind=_KIND_OF[finding.kind],
        message=_message(finding, lines[0], basis),
        needs=(),
        lines=tuple(lines),
        passages=(_passage(basis, finding.basis_words),) if basis else (),
        ai_finding=AiFinding(
            words=tuple(quoted.words for quoted in finding.lines),
            basis_words=finding.basis_words,
            is_from_the_sheet=basis is not None and basis.kind is BasisKind.sheet,
        ),
    )


def _key(finding: Finding) -> str:
    """Made of all that a finding says, because a line can have two mistakes of one kind."""
    quotes = sorted((quoted.key, quoted.words) for quoted in finding.lines)
    said = fingerprint(quotes, finding.basis_words, finding.belongs_under)
    return key_for(_KIND_OF[finding.kind], "ai", said)


def _message(finding: Finding, line: Statement, basis: Optional[Basis]) -> str:
    words = f"“{finding.lines[0].words}”"
    based_on = "your sheet" if basis and basis.kind is BasisKind.sheet else "its source"
    match finding.kind:
        case FindingKind.other_meaning:
            return f"{words} may not mean what {based_on} says."
        case FindingKind.left_out:
            return f"{words} may be only a part of what {based_on} says."
        case FindingKind.wrong_heading:
            return f"{words} may belong under “{finding.belongs_under}”, not “{heading_of(line)}”."
        case FindingKind.contradiction:
            return f"{words} and “{finding.lines[1].words}” may contradict each other."
        case FindingKind.vague if line.action_level in _WARNINGS:
            return f"{words} may not tell patients clearly when to call."
        case FindingKind.vague:
            return f"{words} may not tell patients clearly how much, how long or until when."


def _passage(basis: Basis, words: str) -> SourcePassage:
    text = basis.text
    if basis.kind is BasisKind.sheet:
        text = "\n".join(_rows_around(words, basis.text))
    return SourcePassage(text, basis.source, excerpt=(text,))


def _rows_around(words: str, sheet: str) -> Iterator[str]:
    """The rows of the sheet with the words, and a few around them that aren't empty."""
    start = sheet.index(words)  # checked when the model answered
    before = sheet[:start].split("\n")
    after = sheet[start + len(words) :].split("\n")
    yield from list(filter(str.strip, before[:-1]))[-_ROWS_BEFORE:]
    yield before[-1] + words + after[0]
    yield from list(filter(str.strip, after[1:]))[:_ROWS_AFTER]
