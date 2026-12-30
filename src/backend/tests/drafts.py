"""What the model answered about the pages on each surgery, kept so that no test needs a key."""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

_FOLDER = Path(__file__).parent / "fixtures" / "drafts"
SURGERIES = tuple(path.stem.replace("_", "-") for path in sorted(_FOLDER.glob("*.json")))


@dataclass(frozen=True)
class KeptAnswer:
    model: str
    prompt_version: str
    pages_sha256: str  # of the pages as the model saw them
    answer: dict[str, Any]

    @property
    def lines(self) -> list[dict[str, Any]]:
        """A copy, for a test to put a fault into."""
        return copy.deepcopy(self.answer["lines"])


@lru_cache
def kept_answer(surgery_id: str) -> KeptAnswer:
    path = _FOLDER / f"{surgery_id.replace('-', '_')}.json"
    return KeptAnswer(**json.loads(path.read_text(encoding="utf-8")))


def answer_about(sent: str) -> str:
    """The kept answer to the same pages. Numbers would point elsewhere on any others."""
    digest = hashlib.sha256(_pages_in(sent).encode()).hexdigest()
    for surgery_id in SURGERIES:
        if kept_answer(surgery_id).pages_sha256 == digest:
            return json.dumps(kept_answer(surgery_id).answer)
    raise LookupError("The pages have changed since the answers in fixtures/drafts were kept.")


def _pages_in(sent: str) -> str:
    """Without the surgery's name in the first paragraph. Another name moves no number."""
    return sent.partition("\n\n")[2]
