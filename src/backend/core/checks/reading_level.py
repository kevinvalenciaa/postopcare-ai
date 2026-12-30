"""The guide's reading level. A plain note: easy words don't make a guide safe or right."""

from __future__ import annotations

from core.checks.findings import Note, NoteKind
from core.checks.guide import CheckedGuide
from core.readability import score


def note(guide: CheckedGuide) -> Note:
    bullets = "\n".join(f"- {line.text}" for line in guide.lines)
    grade = max(1, round(score(bullets).grade_level))
    return Note(
        kind=NoteKind.reading_level, message=f"Reading level: about US grade {grade}."
    )
