"""Waiting for the write lock, which only one connection to the database can hold."""

from __future__ import annotations

import time
from typing import Callable, TypeVar

from sqlalchemy.exc import OperationalError

Result = TypeVar("Result")
SECONDS_BETWEEN_TRIES = 0.05


def keep_trying_while_locked(act: Callable[[], Result], seconds: float) -> Result:
    """For what SQLite refuses at once if another connection writes, without its usual wait."""
    deadline = time.monotonic() + seconds
    while True:
        try:
            return act()
        except OperationalError as error:
            if not _is_about_a_lock(error) or time.monotonic() >= deadline:
                raise
        time.sleep(SECONDS_BETWEEN_TRIES)


def _is_about_a_lock(error: OperationalError) -> bool:
    return error.orig.sqlite_errorname.startswith("SQLITE_BUSY")
