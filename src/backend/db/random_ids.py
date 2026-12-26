"""Ids for web addresses. There is no sign-in, so an address has to be hard to guess."""

from __future__ import annotations

import string

from nanoid import generate as generate_nanoid

_ALPHABET = string.digits + string.ascii_letters
_SIZE = 12


def random_id() -> str:
    return generate_nanoid(_ALPHABET, _SIZE)
