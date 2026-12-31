"""The checks of a guide's wording and numbers, without any AI. `rules.check_guide` runs them all.

Only the words for what they find are here. The modules that read a line's words use single checks,
and some checks use those modules, so loading every rule here would go round in a circle.
"""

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
]
