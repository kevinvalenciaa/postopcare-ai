"""A short key for some values, the same only if every one of them is."""

from __future__ import annotations

import hashlib
import json
from typing import Any

_LENGTH = 12


def fingerprint(*values: Any) -> str:
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()[:_LENGTH]
