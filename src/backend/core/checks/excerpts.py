"""Pick the part of a long passage that is about a subject, in the passage's exact words."""

from __future__ import annotations

from typing import Callable

SHORT_ENOUGH = 240  # characters, about four rows on the review screen


def excerpt(passage: str, is_about_it: Callable[[str], bool]) -> tuple[str, ...]:
    """The rows on the subject, each with the words that introduce it, as unbroken parts.

    A row that lost its "Do not:" would say the opposite. A passage that is short, or has no row
    on the subject, comes whole.
    """
    if len(passage) <= SHORT_ENOUGH:
        return (passage,)
    rows = passage.splitlines()
    on_subject = [number for number, row in enumerate(rows) if is_about_it(row)]
    if not on_subject:
        return (passage,)
    shown = {
        number for row in on_subject for number in (*_introductions(rows, row), row)
    }
    parts: list[list[str]] = []
    for number in sorted(shown):
        if number - 1 in shown:
            parts[-1].append(rows[number])
        else:
            parts.append([rows[number]])
    return tuple("\n".join(part) for part in parts)


def _introductions(rows: list[str], number: int) -> list[int]:
    """The nearest rows above that end with a colon."""
    last = next((n for n in range(number - 1, -1, -1) if rows[n].endswith(":")), None)
    if last is None:
        return []
    first = last
    while first > 0 and rows[first - 1].endswith(":"):
        first -= 1
    return list(range(first, last + 1))
