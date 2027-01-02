"""Which pages a browser may call the API from."""

from __future__ import annotations

import os

from core.public_demo import demo_rules

_ON_THIS_COMPUTER = ["http://localhost:3000", "http://127.0.0.1:3000"]


def pages_that_may_call() -> list[str]:
    """In the public demo, also the ones at the address that is in the patient links."""
    public_address = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
    is_public = demo_rules() is not None and public_address != ""
    return [*_ON_THIS_COMPUTER, public_address] if is_public else _ON_THIS_COMPUTER
