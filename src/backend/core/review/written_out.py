"""Tell the lines of a guide apart in what a reviewer writes in place of a table.

Rows copied from the table don't say what is OK. They stay one line, so that the page asks about it
as it asked about the table. No list has every activity, food and medicine, so a row stands alone
only if its own words say whether it is OK.
"""

from __future__ import annotations

import re
from itertools import groupby
from typing import Iterable, Iterator, Sequence

from core.avoid_rule import is_avoid_line
from core.checks.mixed_sides import what_is_mixed
from core.columns import has_columns, with_empty_ends_named
from core.heading_words import ASKS_FOR_HELP, FINE
from core.list_headings import points_below, side_of_items_below
from core.sides import is_a_lone_sign
from core.wording import straight_quotes
from db.models import ActionLevel

_SAYS_NOTHING = re.compile(r"[\s.*_=~–—•●○◦▪·-]*")  # an empty row, "-----" or a bullet
_BULLET = r"\W*(?:\d{1,2}[.)]\s+)?"
_ONLY_SOME = r"(?:that|which|what|who|where|when|while|if|until|unless|before|after)"
# "Please cook", "You may cook", "It's OK to cook" and "Cooking is fine", unlike "Pools that are safe
# for kids"
_ALLOWS = re.compile(
    rf"{_BULLET}(?:please\b|you\s+(?:may|can)\b|(?:(?:it\s+is|it's)\s+)?{FINE}\s+to\b"
    rf"|(?:(?!\b{_ONLY_SOME}\b).)*\b(?:is|are)\s+{FINE}\b)",
    re.IGNORECASE,
)
_SAYS_OK = re.compile(  # "Driving: OK after 2 weeks"
    r"[^:\n]*\w: (?:yes|ok|okay|fine|allowed|permitted|safe)\b[^:\n]*", re.IGNORECASE
)
_SENDS_FOR_HELP = re.compile(rf"{_BULLET}{ASKS_FOR_HELP}", re.IGNORECASE)


def lines_written(text: str) -> list[str]:
    """Each row is a line. A heading, as "Do not:", keeps the rows below it up to an empty row."""
    rows = [_with_single_spaces(row) for row in text.split("\n")]
    in_one_line = _joined(rows)
    if has_columns(in_one_line) or any(map(_is_only_a_sign, rows)):
        return [in_one_line]
    with_empty_cells = _joined(_with_empty_cells_named(rows))
    if has_columns(with_empty_cells):
        return [with_empty_cells]
    lines = _apart(rows)
    return [in_one_line] if _need_each_other(lines, in_one_line) else _with_unclear_joined(lines)


def _with_single_spaces(row: str) -> str:
    """The tabs between the cells stay."""
    row = "\t".join(" ".join(cell.split()) for cell in row.split("\t"))
    return row if _says_something(row) else ""


def _joined(rows: Iterable[str]) -> str:
    return "\n".join(rows).strip("\n")


def _is_only_a_sign(row: str) -> bool:
    """ "✗", "No" or "👎", which says something about the words above it or below it."""
    has_words = any(map(str.isalnum, row))
    return is_a_lone_sign(row) or (_says_something(row) and not has_words)


def _with_empty_cells_named(rows: Iterable[str]) -> Iterator[str]:
    """Below a heading, as "Do not:", a tab only moves a row to the right."""
    for block in _blocks(rows):
        first_listed = _heading_in(block)
        yield from map(with_empty_ends_named, block[:first_listed])
        yield from block[first_listed:]
        yield ""


def _need_each_other(lines: Sequence[str], in_one_line: str) -> bool:
    """Whether a row would lose what the rows around it say about it, or that nothing does."""
    lost_its_items = any("\n" not in line and heads for line, heads in _with_headings(lines))
    means_more_together = _is_asked_about(in_one_line) or is_avoid_line(in_one_line)
    return lost_its_items or (means_more_together and not all(map(_is_clear_alone, lines)))


def _with_unclear_joined(lines: Sequence[str]) -> list[str]:
    """ "Chew gum" and "Cook" as one line, wherever they stand, if the page asks about the two."""
    unclear = [line for line in lines if not _is_clear_alone(line)]
    together = "\n".join(unclear)
    if not _is_asked_about(together):
        return list(lines)
    return [*(line for line in lines if line not in unclear), together]


def _is_clear_alone(line: str) -> bool:
    """Whether it says itself what is OK, or the page asks about it anyway."""
    return says_whether_it_is_ok(line) or _is_asked_about(line)


def says_whether_it_is_ok(line: str) -> bool:
    """ "Wear a brace" doesn't. It may come from below "Do not"."""
    heading = line.partition("\n")[0]
    allows = (_SAYS_OK.fullmatch(line) or _ALLOWS.match(straight_quotes(line))) is not None
    has_a_side = side_of_items_below(heading) is not None or is_avoid_line(line)
    return allows or sends_for_help(line) or has_a_side


def sends_for_help(line: str) -> bool:
    return _SENDS_FOR_HELP.match(line) is not None


def _is_asked_about(line: str) -> bool:
    return what_is_mixed(line, ActionLevel.none) is not None


def _apart(rows: Iterable[str]) -> list[str]:
    plain = (" ".join(row.split()) for row in rows)
    return [line for block in _blocks(plain) for line in _lines_in(block)]


def _blocks(rows: Iterable[str]) -> Iterator[list[str]]:
    """The rows between two empty ones."""
    return (list(block) for has_text, block in groupby(rows, key=_says_something) if has_text)


def _lines_in(block: list[str]) -> list[str]:
    first_listed = _heading_in(block)
    lines, a_list = block[:first_listed], block[first_listed:]
    return [*lines, "\n".join(a_list)] if a_list else lines


def _heading_in(block: Sequence[str]) -> int:
    """The place of the first heading, or the end."""
    headings = (index for index, (_, heads) in enumerate(_with_headings(block)) if heads)
    return next(headings, len(block))


def _with_headings(rows: Sequence[str]) -> Iterator[tuple[str, bool]]:
    """Each row, and whether it heads what is below it."""
    for index, row in enumerate(rows, start=1):
        yield row, _heads_a_list(row) and not _says_ok_of_itself(row, rows[index:])


def _says_ok_of_itself(row: str, below: Sequence[str]) -> bool:
    """ "Walking: OK" above "Do not swim.", unlike "At home: OK" above only "Driving"."""
    next_rows = [each.partition("\n")[0] for each in below]
    needs_no_heading = any(says_whether_it_is_ok(each) or _heads_a_list(each) for each in next_rows)
    return _SAYS_OK.fullmatch(row) is not None and (needs_no_heading or not below)


def _says_something(row: str) -> bool:
    return _SAYS_NOTHING.fullmatch(row) is None


def _heads_a_list(row: str) -> bool:
    row = row.strip()
    return row.endswith(":") or points_below(row) or side_of_items_below(row) is not None
