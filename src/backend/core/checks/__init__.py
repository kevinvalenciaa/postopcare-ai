"""Find what is missing, vague, contradictory or unsourced in a guide, without any AI.

    findings = check_guide(version, packet, today=date.today())

The clinician settles every problem before approving. Notes never block approval.
The checks compare wording and numbers. They don't judge whether advice is medically right.

Run them again after each edit. Problem.key stays the same until an edit changes the problem
itself, so a problem that was settled stays settled. A line the clinician writes or edits has to
have the origin "clinician": those lines are not compared with a source.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from typing import Iterable, Iterator, Optional

from core.checks import (
    changed_numbers,
    contradictions,
    counts_from_today,
    disagreements,
    doubtful_headers,
    dropped_donts,
    frequencies,
    left_out_signs,
    loose_signs,
    lost_limits,
    lost_words,
    medicines,
    missing_topics,
    mixed_sides,
    no_source,
    other_numbers,
    parted_sentences,
    quotes,
    reading_level,
    source_rights,
    torn_donts,
    unfilled_blanks,
    unstated_days,
    vague_words,
    warning_signs,
    wrong_country,
)
from core.checks.findings import (
    Amount,
    FillIn,
    Findings,
    Kind,
    LineToFill,
    Need,
    Note,
    NoteKind,
    NumberBox,
    Problem,
    SourcePassage,
)
from core.checks.guide import CheckedGuide, Line
from core.checks.ranking import riskiest_first
from core.licences import is_unchanged
from db.models import GuideVersion
from ingestion.source_importer import Packet

__all__ = [
    "Amount",
    "FillIn",
    "Findings",
    "Kind",
    "LineToFill",
    "Need",
    "Note",
    "NoteKind",
    "NumberBox",
    "Problem",
    "SourcePassage",
    "check_guide",
    "differences_from_source",
]

_RULES_FOR_EVERY_LINE = (
    warning_signs.check,
    left_out_signs.check,
    loose_signs.check,
    lost_words.check,
    lost_limits.check,
    parted_sentences.check,
    torn_donts.check,
    missing_topics.check,
    unfilled_blanks.check,
    mixed_sides.check,
    other_numbers.check,
    contradictions.check,
    frequencies.check,
    vague_words.check,
    counts_from_today.check,
    unstated_days.check,
    no_source.check,
    wrong_country.check,
    doubtful_headers.check,
)
_COMPARISONS_WITH_THE_SOURCE = (changed_numbers.check, dropped_donts.check, medicines.check)


def check_guide(version: GuideVersion, packet: Optional[Packet], today: date) -> Findings:
    """Check a guide, with the published sources for its surgery if there are any."""
    guide = CheckedGuide(version, packet, today)
    problems = [
        *(each for line in guide.source_lines for each in differences_from_source(line, guide)),
        *(problem for rule in _RULES_FOR_EVERY_LINE for problem in rule(guide)),
    ]
    in_order = riskiest_first(_one_for_each_key(problems))
    return Findings(
        problems=tuple(disagreements.with_disagreement(problem, packet) for problem in in_order),
        notes=tuple(_notes(guide)),
    )


def differences_from_source(line: Line, guide: CheckedGuide) -> list[Problem]:
    """What a line says that its passage doesn't.

    It stops at the first step that fails: the next ones would only report the same gap again.
    """
    no_basis = [*source_rights.check_licence(line, guide)] or [*quotes.check(line, guide)]
    if no_basis:
        return no_basis
    if is_unchanged(line.statement.source, line.text, line.statement.quote):
        return []
    differences = [p for compare in _COMPARISONS_WITH_THE_SOURCE for p in compare(line, guide)]
    return differences or [*source_rights.check_exact_words(line, guide)]


def _one_for_each_key(problems: Iterable[Problem]) -> list[Problem]:
    """Two lines with the same words have the same problem, so it is one problem on both."""
    by_key: dict[str, Problem] = {}
    for problem in problems:
        same = by_key.get(problem.key)
        lines = (*same.lines, *problem.lines) if same else problem.lines
        by_key[problem.key] = replace(problem, lines=tuple(dict.fromkeys(lines)))
    return list(by_key.values())


def _notes(guide: CheckedGuide) -> Iterator[Note]:
    if not guide.is_drafted:  # a draft shows the source of each line
        yield _basis_of_the_checks(guide.packet)
    yield from source_rights.overdue_notes(guide)
    yield reading_level.note(guide)


def _basis_of_the_checks(packet: Optional[Packet]) -> Note:
    if packet:
        return Note(
            kind=NoteKind.compared_with,
            message=(
                f"We compared your sheet with sources on {packet.name.lower()} from: "
                f"{'; '.join(packet.publishers)}."
            ),
        )
    return Note(
        kind=NoteKind.no_published_source,
        message=(
            "We have no published source for this surgery, so nothing here was compared with one."
        ),
    )
