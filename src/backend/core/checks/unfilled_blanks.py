"""A blank from the clinic's form that nobody filled in. The patient would read the blank."""

from __future__ import annotations

from typing import Iterator

from core.blanks import blanks
from core.checks.findings import Kind, Need, Problem, key_for, words_key
from core.checks.guide import CheckedGuide


def check(guide: CheckedGuide) -> Iterator[Problem]:
    for line in guide.lines:
        if line.has_blank:
            unfinished = " ".join(s for s in line.sentences if blanks(s))
            yield Problem(
                key=key_for(Kind.blank, words_key(line.text)),
                kind=Kind.blank,
                message=f"“{unfinished}” has a blank that nobody filled in.",
                needs=(Need.blank,),
                lines=(line.statement,),
                passages=guide.passages_about(line.text),
            )
