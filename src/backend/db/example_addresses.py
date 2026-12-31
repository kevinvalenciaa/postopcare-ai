"""The fixed addresses of the example guides that ship with the app.

A link or a printed QR code of an example has to open it after the database is deleted, so its
address is written here and not made up. It has a hyphen, which no random address has.
"""

from __future__ import annotations

from typing import Mapping

from db.models import Guide

# By surgery id. Each is the address of the example's review page and of its patient page.
EXAMPLE_ADDRESSES: Mapping[str, str] = {
    "keyhole-gallbladder-removal": "gallbladder-demo",
    "inguinal-hernia-repair": "hernia-demo",
    "knee-replacement": "knee-demo",
}


def is_example(guide: Guide) -> bool:
    return guide.public_id in EXAMPLE_ADDRESSES.values()
