"""Read the signs that a sheet has on rows of their own, such as "✗" below "Drive".

The same rows say the opposite if each sign belongs to the row above it instead of the one below
it. Only a block that starts with an item and ends with a sign, or the other way round, shows which.
"""

from __future__ import annotations

from typing import NamedTuple, Optional

from core.sheets.tables import Cell, Table
from core.sheets.wording import (
    ends_sentence,
    is_section_name,
    is_title,
    opens_a_list,
    sends_for_help,
)
from core.sides import Side, is_a_lone_sign, side_of_heading


class SignedRows(NamedTuple):
    rows: list[str | Table]
    length: int  # in lines of the sheet


def read_lone_signs(lines: list[str]) -> Optional[SignedRows]:
    """The block that starts on the first line, if it has signs in rows of their own."""
    length = _length(lines)
    rows = [line for line in lines[:length] if line.strip()]
    headings = _headings_above(rows)
    rows = rows[len(headings) :]
    if not (rows and _has_verdicts(rows)):
        return None
    starts_with_a_sign, ends_with_a_sign = _is_verdict(rows[0]), _is_verdict(rows[-1])
    if starts_with_a_sign and not ends_with_a_sign:
        return None  # each sign is the heading of what comes below it
    if ends_with_a_sign and not starts_with_a_sign and _is_a_sign_below_each(rows):
        signed = [_with_sign(item, sign) for item, sign in zip(rows[::2], rows[1::2])]
        return SignedRows([*headings, *signed], length)
    if not any(map(_says_no, rows)):
        return None
    length += _length_of_more_items(lines[length:])
    rows = [" ".join(line.split()) for line in lines[:length] if line.strip()][len(headings) :]
    return SignedRows([*headings, Table((), (Cell("\n".join(rows), None),), len(rows))], length)


def _length(lines: list[str]) -> int:
    """Up to an empty line that isn't next to a sign."""
    for index, line in enumerate(lines):
        if line.strip():
            continue
        above = next(filter(str.strip, reversed(lines[:index])), "")
        below = next(filter(str.strip, lines[index:]), "")
        if not below or not (_is_verdict(above) or _is_verdict(below)):
            return index
    return len(lines)


def _length_of_more_items(lines: list[str]) -> int:
    """ "Swim" after an empty line may still belong to a sign further up."""
    for index, line in enumerate(lines):
        is_apart = is_section_name(line) or is_title(line) or opens_a_list(line)
        if line.strip() and (is_apart or ends_sentence(line) or sends_for_help(line)):
            return index
    return len(lines)


def _headings_above(rows: list[str]) -> list[str]:
    first = " ".join(rows[0].split()) if rows else ""
    is_heading = is_section_name(first) or is_title(first) or opens_a_list(first)
    return rows[:1] if is_heading and not _is_verdict(first) else []


def _has_verdicts(rows: list[str]) -> bool:
    has_a_word_below_each = len(rows) > 2 and _is_a_sign_below_each(rows)
    return any(map(is_a_lone_sign, rows)) or has_a_word_below_each


def _is_verdict(row: str) -> bool:
    is_a_heading = side_of_heading(row) is not None and not row.rstrip().endswith(":")
    return is_a_lone_sign(row) or is_a_heading


def _is_a_sign_below_each(rows: list[str]) -> bool:
    items, signs = rows[::2], rows[1::2]
    return (
        len(items) == len(signs)
        and all(map(_is_verdict, signs))
        and not any(map(_is_verdict, items))
    )


def _says_no(row: str) -> bool:
    is_a_no = is_a_lone_sign(row) and side_of_heading(row) is not Side.do
    return is_a_no and row.strip().lower() != "yes"


def _with_sign(item: str, sign: str) -> str:
    """ "Drive ✗" and "Driving: No"."""
    is_a_word = any(map(str.isalpha, sign)) and sign.strip() not in "Øø"
    return f"{item.rstrip()}{':' if is_a_word else ''} {sign.strip()}"
