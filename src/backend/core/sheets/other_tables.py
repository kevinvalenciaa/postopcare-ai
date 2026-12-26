"""Read a pasted table whose headings don't say what is OK and what isn't.

"Lifting<tab><tab>✓" below "Activity<tab>Yes<tab>No" turns into its opposite without its column. So
such a table stays whole, with its tabs, for the clinician to write out. It only goes row by row if
every row says it all, such as "Shower<tab>After 2 days", or a medicine with its dose.
"""

from __future__ import annotations

import re
from typing import Optional

from core.avoid_rule import is_avoid_line
from core.checks.subjects import subjects_in
from core.columns import cells_in, is_in_columns
from core.quantities import Measure, quantities
from core.sheets.tables import Cell, Table
from core.sheets.wording import (
    ends_sentence,
    has_its_own_ban,
    is_a_ban,
    is_a_sentence_of_advice,
    is_section_name,
    is_title,
    is_unfinished,
    opens_a_list,
    sends_for_help,
)
from core.sides import side_of_heading, side_of_mark

# Headings made of these words only ask when or how. "Stop", "Not" and "Restricted" aren't here.
_NEUTRAL_WORDS = frozenset(
    """
    a activities activity after again amount and appointment are at be begin can care clinic
    date day days details directions do doctor dose drug each exercise exercises for go goal
    goals how i if instructions is it item location many medication medications medicine
    medicines much name notes number often ok okay operation phase phone place plan problem
    problems purpose reach reason restart resume return safe safely start starting step
    supplies surgery symptom symptoms take task the this time timing to topic treatment used
    week weeks what when why with you your
    """.split()
)
_SAYS_WHEN = re.compile(
    r"(?:after|once|when|as soon as|starting|not (?:until|before|yet)|any ?time|right away)\b",
    re.IGNORECASE,
)
_NOT = re.compile(r"not\b", re.IGNORECASE)
_NUMBER_OR_DATE = re.compile(r"\d{3}[-. ]\d{4}\b|\b\d{1,2}/\d{1,2}\b")  # a phone number, or 3/14
_PAGE = re.compile(r"\bpage \d", re.IGNORECASE)
_ANSWER = re.compile(r"(?:yes|no|not|ok|okay|wait|never|avoid|don'?t|[xyn])\b", re.IGNORECASE)
_HOW_OFTEN = re.compile(
    r"\b(?:every|daily|nightly|twice|once (?:a|an|per)|as needed|with (?:food|meals)|at bedtime)\b",
    re.IGNORECASE,
)
_WIDE_GAP = re.compile(r"(?<=[^\s.:!?])[ ]{3,}(?=\S)")
_LIST_MARK = re.compile(r"\s*(?:[^\w\s\"'“‘(]|\d{1,2}[.)])")


def read_other_table(lines: list[str]) -> Optional[Table]:
    """The table that starts on the first line, if one does."""
    lines = _with_tabs(lines)
    if not is_in_columns(lines[0]):
        return None
    rows = lines[: _length(lines)]
    if _is_a_line_of_its_own(rows):
        return None
    return _read_row_by_row(rows) or Table((), (Cell(_whole(rows), None),), len(rows))


def _with_tabs(lines: list[str]) -> list[str]:
    """A PDF can have spaces between its columns. One such row alone is no table."""
    if len(lines) > 1 and all(is_in_columns(_WIDE_GAP.sub("\t", line)) for line in lines[:2]):
        return [_WIDE_GAP.sub("\t", line) for line in lines]
    return lines


def _length(lines: list[str]) -> int:
    """Up to an empty line, or up to a row that starts something else."""
    for index, (above, line) in enumerate(zip(lines, lines[1:]), 1):
        if not line.strip() or not (is_in_columns(line) or _lost_its_tabs(above, line)):
            return index
    return len(lines)


def _lost_its_tabs(above: str, row: str) -> bool:
    """ "see your surgeon" goes on with a cell, and "Swimming" may be one more row."""
    text = " ".join(row.split())
    if text[0].islower() or is_unfinished(above):
        return True
    is_a_heading = is_section_name(text) or opens_a_list(text) or side_of_heading(text) is not None
    is_text = ends_sentence(text) or _LIST_MARK.match(row) or sends_for_help(text)
    return not (is_a_heading or is_text)


def _is_a_line_of_its_own(rows: list[str]) -> bool:
    """ "Oakwood Surgical Center<tab>Page 1", a line that every printed page has."""
    cells = cells_in(rows[0])
    return len(rows) == 1 and any(
        is_title(cell) or _PAGE.search(cell) or _NUMBER_OR_DATE.search(cell) for cell in cells
    )


def _whole(rows: list[str]) -> str:
    return "\n".join("\t".join(cells_in(row)) for row in rows)


def _read_row_by_row(rows: list[str]) -> Optional[Table]:
    cells = [cells_in(row) for row in rows]
    if any(len(row) != len(cells[0]) or not all(row) for row in cells):
        return None
    header, *below = cells
    if len(header) > 2:
        return _read_facts(header, below, len(rows))
    if _is_surely_a_row(header):
        header, below = [], cells
    elif not _is_neutral(*header):
        return None
    if not (below and all(map(_says_it_all, below))):
        return None
    return _table_of(header, below, len(rows))


def _read_facts(header: list[str], rows: list[list[str]], length: int) -> Optional[Table]:
    """ "Ibuprofen: 600 mg, Every 6 hours", from more than two columns."""
    is_clear = _is_neutral(*header) and bool(rows) and all(map(_is_a_fact, rows))
    return _table_of(header, rows, length) if is_clear else None


def _table_of(header: list[str], rows: list[list[str]], length: int) -> Table:
    lines = (f"{label.rstrip(':')}: {', '.join(rest)}" for label, *rest in rows)
    return Table(tuple(header), tuple(Cell(line, None) for line in lines), length, True)


def _is_a_fact(row: list[str]) -> bool:
    label, *rest = row
    has_a_fact = any(_says_how_much(cell) or _gives_a_date(label, cell) for cell in rest)
    return _is_a_name(label) and has_a_fact and not any(map(_is_an_answer, rest))


def _is_an_answer(cell: str) -> bool:
    return side_of_mark(cell) is not None or _ANSWER.match(cell) is not None


def _is_neutral(*headings: str) -> bool:
    """ "Medicine", unlike "Week 1": a column for one time would lose it."""
    words = {word for heading in headings for word in re.findall(r"[a-z]+|\d", heading.lower())}
    return words <= _NEUTRAL_WORDS


def _is_surely_a_row(cells: list[str]) -> bool:
    """ "Shower<tab>After 2 days" or "Ibuprofen<tab>600 mg", unlike "Activity<tab>When"."""
    label, rest = cells
    if is_section_name(label) and is_a_sentence_of_advice(rest):
        return True
    if _gives_a_date(label, rest):
        return True
    names_something = subjects_in(label) or _says_how_much(rest)
    return bool(names_something) and not _is_neutral(label) and _says_it_all(cells)


def _says_it_all(row: list[str]) -> bool:
    """Whether a row reads right without any heading. "Drive<tab>2 weeks" doesn't."""
    label, rest = row
    if has_its_own_ban(rest) or _NOT.match(rest):
        return len(rest.split()) > 1 and is_avoid_line(f"{label}: {rest}")
    if _is_a_name(label) and is_a_sentence_of_advice(rest):
        return True
    says_when_or_how = _SAYS_WHEN.match(rest) or _says_how_much(rest) or _gives_a_date(label, rest)
    return _is_a_name(label) and bool(says_when_or_how)


def _says_how_much(text: str) -> bool:
    """ "600 mg every 6 hours"."""
    return _HOW_OFTEN.search(text) is not None or any(
        amount.measure is Measure.dose or amount.is_rate for amount in quantities(text)
    )


def _gives_a_date(label: str, text: str) -> bool:
    """ "Dr. Lee<tab>3/14", or a phone number. "Drive<tab>3/14" can mean from or until then."""
    return _NUMBER_OR_DATE.search(text) is not None and not subjects_in(label)


def _is_a_name(label: str) -> bool:
    """ "Shower" or "Week 1". "No driving<tab>After 2 weeks" says the opposite."""
    return not (is_a_ban(label) or side_of_mark(label) or ends_sentence(label))
