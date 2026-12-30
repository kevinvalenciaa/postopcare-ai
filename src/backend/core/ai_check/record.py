"""What a version keeps about its AI check: the outcome, who answered, and what was found."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum, auto
from typing import Any, Optional

from core.ai_check.reply import FindingKind
from core.ai_check.shown import Heading, heading_of
from core.checks.findings import words_key
from db.models import GuideVersion, Statement


class Outcome(StrEnum):
    done = auto()
    no_key = auto()
    too_slow = auto()
    failed = auto()


@dataclass(frozen=True)
class QuotedLine:
    key: str
    words: str  # the ones that the finding is about


@dataclass(frozen=True)
class Finding:
    kind: FindingKind
    lines: tuple[QuotedLine, ...]  # two for a contradiction
    basis_words: Optional[str] = None
    belongs_under: Optional[Heading] = None  # set for a wrong heading


@dataclass(frozen=True)
class AiCheck:
    outcome: Outcome
    model_version: Optional[str] = None
    prompt_version: Optional[str] = None
    line_keys: tuple[str, ...] = ()  # every line as it was checked
    findings: tuple[Finding, ...] = ()

    def to_store(self) -> dict[str, Any]:
        return asdict(self)


def ai_check_of(version: GuideVersion) -> Optional[AiCheck]:
    """None if nobody has asked for one, as for the sample sheet."""
    stored = version.ai_check
    if not stored:
        return None
    return AiCheck(
        outcome=Outcome(stored["outcome"]),
        model_version=stored["model_version"],
        prompt_version=stored["prompt_version"],
        line_keys=tuple(stored["line_keys"]),
        findings=tuple(map(_finding, stored["findings"])),
    )


def _finding(stored: dict[str, Any]) -> Finding:
    heading = stored["belongs_under"]
    return Finding(
        kind=FindingKind(stored["kind"]),
        lines=tuple(QuotedLine(**line) for line in stored["lines"]),
        basis_words=stored["basis_words"],
        belongs_under=Heading(heading) if heading else None,
    )


def seen_key(line: Statement) -> str:
    """The same as long as patients read the same words under the same heading.

    Never an id, which changes when a guide is copied to a new version.
    """
    return f"{words_key(line.text)}:{heading_of(line)}"
