"""What a version keeps about how it was drafted."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Optional

from core.checks.findings import words_key
from db.models import GuideVersion


@dataclass(frozen=True)
class Drafting:
    page_count: int  # how many pages the model was given
    dropped: dict[
        str, int
    ]  # how many of its lines failed a check, by core.drafting.faults.Fault
    line_keys: list[
        str
    ]  # the lines nobody has written or chosen, so someone has to confirm them

    def to_store(self) -> dict[str, Any]:
        return asdict(self)


def drafting_of(version: GuideVersion) -> Optional[Drafting]:
    """None if the version comes from a clinic's sheet."""
    return Drafting(**version.drafting) if version.drafting else None


def line_key(text: str) -> str:
    """The same as long as the words are. New words are the reviewer's own."""
    return words_key(text)
