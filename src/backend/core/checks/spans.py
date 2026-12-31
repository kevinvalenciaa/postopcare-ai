"""When a line applies, if that is clear: "Week 1:", "Weeks 2 to 3:", or the days it is shown on."""

from __future__ import annotations

import math
from itertools import product
from typing import Optional

from core.named_stages import Stage, stage_in_front
from db.models import Statement


def spans_of(sentence: str, line: Statement) -> list[Stage]:
    """None at all if a sentence of a line may apply at any time."""
    return [span for span in (stage_in_front(sentence), _days_shown(line)) if span]


def never_meet(one: list[Stage], other: list[Stage]) -> bool:
    return any(a.ends_before(b) or b.ends_before(a) for a, b in product(one, other))


def _days_shown(line: Statement) -> Optional[Stage]:
    if line.first_day is None and line.last_day is None:
        return None
    last = math.inf if line.last_day is None else line.last_day
    return Stage("day shown", line.first_day or 0, last)
