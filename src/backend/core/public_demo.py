"""The one setting that turns the app into a public demo, and every limit that then holds."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import timedelta
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

# Any other value turns the demo on, so a typing mistake can't take the limits away.
_OFF = {"", "0", "false", "no", "off"}


@dataclass(frozen=True)
class DemoRules:
    """A live guide is a new one with its AI check, or one more AI check of a guide."""

    live_guides_a_day: int
    live_guides_per_visitor: int
    # A model reads at most one token per byte, so this also limits what a request can cost.
    longest_request_bytes: int
    guides_last: timedelta  # those of visitors, not the examples


# The longest request in our tests, a draft from published pages, has 33,000 bytes.
PUBLIC_DEMO = DemoRules(
    live_guides_a_day=3,
    live_guides_per_visitor=1,
    longest_request_bytes=60_000,
    guides_last=timedelta(days=1),
)


def demo_rules() -> Optional[DemoRules]:
    """None while the app is only for its owner. Nothing is limited then."""
    setting = os.getenv("PUBLIC_DEMO", "").strip().lower()
    return None if setting in _OFF else PUBLIC_DEMO
