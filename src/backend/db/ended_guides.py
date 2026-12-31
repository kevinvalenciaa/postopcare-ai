"""When a visitor's guide ends in the public demo.

It stays in the database as it is, because a published version can't be changed or deleted. But
nobody can open or change it any more.
"""

from __future__ import annotations

from core.public_demo import demo_rules
from db.example_addresses import is_example
from db.models import Guide, utc_now


class GuideHasEnded(Exception):
    """The guide was a visitor's, and its time in the public demo is over."""


def has_ended(guide: Guide) -> bool:
    """Never without the demo, and never for an example that ships with the app."""
    rules = demo_rules()
    if rules is None or is_example(guide):
        return False
    return utc_now() >= guide.created_at + rules.guides_last


def refuse_ended(guide: Guide) -> None:
    if has_ended(guide):
        raise GuideHasEnded
