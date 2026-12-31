"""When a visitor's guide ends in the public demo.

It stays in the database as it is, because a published version can't be changed or deleted. But
nobody can open or change it any more.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from core.public_demo import demo_rules
from db.example_addresses import is_example
from db.models import Guide, utc_now


class GuideHasEnded(Exception):
    """The guide was a visitor's, and its time in the public demo is over."""


def end_of(guide: Guide) -> Optional[datetime]:
    """In UTC. None without the demo, and for an example that ships with the app."""
    rules = demo_rules()
    if rules is None or is_example(guide):
        return None
    return guide.created_at + rules.guides_last


def has_ended(guide: Guide) -> bool:
    end = end_of(guide)
    return end is not None and utc_now() >= end


def refuse_ended(guide: Guide) -> None:
    if has_ended(guide):
        raise GuideHasEnded
