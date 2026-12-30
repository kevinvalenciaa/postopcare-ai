"""Read the signs that a sheet has on rows of their own, such as "✗" or "No" below "Drive".

The same rows say the opposite if each sign belongs to the row above it instead of the one below
it. Only a block that starts with an item and ends with a sign, or the other way round, shows which.
"""

from __future__ import annotations

import re
from itertools import takewhile
from typing import Callable, NamedTuple, Optional

from core.cut_donts import could_be_banned, is_a_lone_no, stops_in_a_dont
from core.list_headings import names_an_activity
from core.sheets.tables import Cell, Table
from core.sheets.wording import (
    ends_sentence,
    is_section_name,
    is_title,
    is_unfinished,
    opens_a_list,
    sends_for_help,
)
from core.sides import Side, is_a_lone_sign, side_of_heading

_LIST_MARK = re.compile(r"^\s*(?:[^\w\s\"'“‘(]|\d{1,2}[.)]|[o§]\s)\s*")


class SignedRows(NamedTuple):
    rows: Optional[list[str | Table]]  # None if they are clear as they are
    length: int  # in lines of the sheet


def read_lone_signs(lines: list[str]) -> Optional[SignedRows]:
    """The block that starts on the first line, if it has signs in rows of their own."""
    length = _length(lines)
    if not any(map(_is_a_sign, lines[:length])):
        return None
    length += len(_more_items(lines[length:]))
    above, rows, below = _without_text_around([line for line in lines[:length] if line.strip()])
    if len(rows) < 2 or _is_a_cut_sentence(rows, below):
        return None
    starts_with_a_sign, ends_with_a_sign = _is_a_sign(rows[0]), _is_a_sign(rows[-1])
    signed = None
    if _is_the_heading_of_a_list(rows, [line for line in lines[length:] if line.strip()]):
        return SignedRows(None, length)
    if starts_with_a_sign and not ends_with_a_sign:
        if not any(map(_is_a_yes_or_no, rows)):
            return SignedRows(None, length)  # each sign is the heading of what comes below it
        signed = _with_their_answers(rows)
    elif ends_with_a_sign and not starts_with_a_sign:
        signed = _with_the_signs_below(rows) or [_whole(rows)]
    elif any(map(_says_no, rows)) or any(map(names_an_activity, rows)):
        signed = [_whole(rows)]
    else:
        return None  # ticks can be the bullets of a list
    return SignedRows([*above, *(signed or [_whole(rows)]), *below], length)


def _is_a_cut_sentence(rows: list[str], below: list[str]) -> bool:
    """ "Do not", a clinic's name and "put cream on it.", or "Keep it dry. Do NOT" and "stop"."""
    goes_on = bool(below) and below[0].lstrip()[0].islower()
    return goes_on and (_starts_with_a_cut_no(rows) or any(map(stops_in_a_dont, rows)))


def _starts_with_a_cut_no(rows: list[str]) -> bool:
    """ "No" above "Rivertown Ortho", unlike "No" above "Driving or"."""
    no, *others = rows
    return is_a_lone_no(no) and not any(
        _is_a_sign(row) or could_be_banned(row.strip()) for row in others
    )


def _is_the_heading_of_a_list(rows: list[str], below: list[str]) -> bool:
    """Whether "Never" stands between "Rest at home." and "• Drive."."""
    *sentences, sign = rows
    is_the_only_sign = _is_a_sign(sign) and all(map(_is_text, sentences))
    has_items_below = bool(below) and (
        _LIST_MARK.match(below[0]) is not None or names_an_activity(below[0].strip(" ."))
    )
    return is_the_only_sign and has_items_below and not _LIST_MARK.match(sentences[-1])


def _length(lines: list[str]) -> int:
    """Up to an empty line, unless the signs or all rows have one above and one below them."""
    if length := _length_of_single_rows(lines):
        return length
    for index, line in enumerate(lines):
        if not line.strip() and not (
            _is_a_sign_apart(lines, index - 1, step=-1)
            or _is_a_sign_apart(lines, index + 1, step=1)
        ):
            return index
    return len(lines)


def _length_of_single_rows(lines: list[str]) -> int:
    """Of rows with an empty line between each two, up to a text that comes after a sign."""
    has_a_sign = False
    end = 0
    for index in range(0, len(lines), 2):
        row, below = lines[index], "".join(lines[index + 1 : index + 2])
        is_single = bool(row.strip()) and (not below.strip() or _is_text(below))
        if not is_single or (has_a_sign and _is_text(row)):
            break
        has_a_sign = has_a_sign or _is_a_sign(row)
        end = index + 1
        if below.strip():
            break
    return end if has_a_sign else 0


def _is_a_sign_apart(lines: list[str], index: int, step: int) -> bool:
    if not (0 <= index < len(lines) and _is_a_sign(lines[index])):
        return False
    after = index + step
    is_at_the_end = not 0 <= after < len(lines)
    return is_at_the_end or not lines[after].strip() or _is_text(lines[after])


def _more_items(lines: list[str]) -> list[str]:
    """ "Swim" after an empty line may still belong to a sign further up."""
    return list(takewhile(lambda line: not _is_text(line), lines))


def _without_text_around(rows: list[str]) -> tuple[list[str], list[str], list[str]]:
    """The text above the items and signs, those rows, and the text below them."""
    is_apart = _tells_text_from_items(rows)
    above = list(takewhile(is_apart, rows))
    rest = rows[len(above) :]
    below = list(takewhile(is_apart, reversed(rest)))[::-1]
    return above, rest[: len(rest) - len(below)], below


def _tells_text_from_items(rows: list[str]) -> Callable[[str], bool]:
    """ "Rest at home." is no item if the items are no sentences, or if they have bullets."""
    others = [row for row in rows if not (_is_a_sign(row) or _is_text(row))]
    have_marks = bool(others) and all(map(_LIST_MARK.match, others[1:])) and len(others) > 1

    def is_apart(row: str) -> bool:
        has_no_mark = have_marks and not _LIST_MARK.match(row)
        is_an_item = _is_a_sign(row) or not others
        return not is_an_item and (has_no_mark or _is_text(row))

    return is_apart


def _is_text(row: str) -> bool:
    text = " ".join(row.split())
    if not text or _is_a_sign(row):
        return False
    is_a_heading = is_section_name(text) or is_title(text) or opens_a_list(text)
    return is_a_heading or ends_sentence(text) or sends_for_help(text)


def _is_a_sign(row: str) -> bool:
    """ "✗", "No" or "Not OK". "Not OK:" can only be the heading of what comes below it."""
    is_a_heading = side_of_heading(row) is not None and not row.rstrip().endswith(":")
    return is_a_lone_sign(row) or is_a_heading


def _is_a_yes_or_no(row: str) -> bool:
    return is_a_lone_sign(row) and row.strip().lower() in ("yes", "no")


def _says_no(row: str) -> bool:
    is_a_no = _is_a_sign(row) and side_of_heading(row) is not Side.do
    return is_a_no and row.strip().lower() != "yes"


def _with_the_signs_below(rows: list[str]) -> Optional[list[str]]:
    """ "Drive ✗" and "Driving: No", if every item has a sign of its own."""
    items, signs = rows[::2], rows[1::2]
    if len(items) != len(signs) or any(map(_is_a_sign, items)) or not all(map(_is_a_sign, signs)):
        return None
    return [f"{item.rstrip()}{_colon(sign)} {sign.strip()}" for item, sign in zip(items, signs)]


def _colon(sign: str) -> str:
    is_a_word = any(map(str.isalpha, sign)) and sign.strip() not in "Øø"
    return ":" if is_a_word else ""


def _with_their_answers(rows: list[str]) -> Optional[list[str]]:
    """ "No: Driving" and "No: Lifting", if no row can be the rest of the one above it."""
    signed, answer = [], ""
    for above, row in zip(["", *rows], rows):
        if _is_a_sign(row):
            answer = row.strip()
        elif is_unfinished(above or "-") and not _is_a_sign(above):
            return None
        else:
            signed.append(f"{answer}: {_LIST_MARK.sub('', row, count=1).strip()}")
    return signed


def _whole(rows: list[str]) -> Table:
    text = "\n".join(" ".join(row.split()) for row in rows)
    return Table((), (Cell(text, None),), len(rows))
