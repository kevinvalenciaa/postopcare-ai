"""Lay the lines of a guide on the sheet that they were made from, by their words alone.

Nothing here knows how the sheet was read. So a word that got lost on the way shows up as one that
no line covers, whatever the layout was.
"""

from __future__ import annotations

import re
from itertools import accumulate
from typing import Iterable, Iterator, NamedTuple, Sequence

from core.checks.sentence_ends import ENDS_A_SENTENCE
from core.checks.sheet_rows import Row
from core.wording import content_words, straight_quotes
from db.models import Statement

_NEW_PAGE = "\f"
_WORD = re.compile(r"\d+(?:[.,/:]\d+)*|[^\W\d_]+(?:'[^\W\d_]+)*")
_NOT_SHOWN = dict.fromkeys(map(ord, "\u00ad\u200b\u200c\u200d\u2060\ufeff"))
_VERBS = {"cannot": "can", "dont": "do", "can't": "can", "won't": "will"}
_ENDS_WITH_NOT = re.compile(r"(?P<verb>\w+)n'ts?")
_MIN_WORDS_BY_THEMSELVES = 3


class Word(NamedTuple):
    text: str  # in small letters. "Don't" is two words, "do" and "not"
    row: int
    start: int  # in its row
    end: int


class _Run(NamedTuple):
    """Words that a line and the sheet have in the same order."""

    in_line: int
    in_sheet: int
    length: int

    @property
    def of_the_line(self) -> range:
        return range(self.in_line, self.in_line + self.length)

    @property
    def of_the_sheet(self) -> range:
        return range(self.in_sheet, self.in_sheet + self.length)

    def words_from(self, other: _Run) -> int:
        """How many words of the sheet stand between the two."""
        first, second = sorted((self, other), key=lambda run: run.in_sheet)
        return second.in_sheet - (first.in_sheet + first.length)


class LaidLines:
    def __init__(self, sheet: str, lines: Sequence[Statement], former_texts: Iterable[str]) -> None:
        """The former texts are those that a reviewer has changed or deleted since."""
        sheet = sheet.translate(_NOT_SHOWN)
        rows = sheet.splitlines()
        self.rows = [row for row in rows if row.strip()]
        self._below_a_gap = _rows_below_a_gap(rows)
        self._on_top_of_a_page = _rows_on_top_of_a_page(sheet)
        self.words = [word for index, row in enumerate(self.rows) for word in words_in(row, index)]
        self._places: dict[str, list[int]] = {}
        self._words_of_row: dict[int, list[int]] = {}
        for index, word in enumerate(self.words):
            self._places.setdefault(word.text, []).append(index)
            self._words_of_row.setdefault(word.row, []).append(index)
        self._lines = lines
        self._texts = [*(line.text for line in lines), *former_texts]
        self._texts_at: dict[int, set[int]] = {}
        places = {
            text: self._lay([word.text for word in words_in(text)]) for text in {*self._texts}
        }
        for number, text in enumerate(self._texts):
            for index in places[text]:
                self._texts_at.setdefault(index, set()).add(number)

    def is_covered(self, index: int) -> bool:
        return index in self._texts_at

    def texts_at(self, indexes: Iterable[int]) -> dict[int, str]:
        """Every wording that covers some of the sheet's words, by its number."""
        numbers = set().union(*(self._texts_at.get(index, ()) for index in indexes))
        return {number: self._texts[number] for number in sorted(numbers)}

    def lines_at(self, indexes: Iterable[int]) -> tuple[Statement, ...]:
        """The lines that cover some of the sheet's words, without those that are gone."""
        return tuple(self._lines[n] for n in self.texts_at(indexes) if n < len(self._lines))

    def lines_with_all(self, indexes: Iterable[int]) -> frozenset[Statement]:
        """The lines that cover every one of some words, without those that are gone."""
        numbers = [self._texts_at.get(index, set()) for index in indexes]
        in_all = set.intersection(*numbers) if numbers else set()
        return frozenset(self._lines[n] for n in in_all if n < len(self._lines))

    def follows_gap(self, row: int) -> bool:
        """Whether an empty line comes before a row."""
        return row in self._below_a_gap

    def starts_a_page(self, row: int) -> bool:
        """Whether a page ends right above a row, so that an empty line there says nothing."""
        return row in self._on_top_of_a_page

    def words_in_row(self, row: int) -> list[int]:
        return self._words_of_row.get(row, [])

    def words_in_cell(self, cell: Row) -> list[int]:
        """The words of a row, or of one column of it, with those of its mark."""
        words = self.words_in_row(cell.index)
        return [index for index in words if cell.start <= self.words[index].start < cell.end]

    def words_behind_mark(self, cell: Row) -> list[int]:
        """The words of a row, or of one column of it, without the "1" of "1. Second week"."""
        return self.words_in_cell(cell)[len(list(words_in(cell.mark))) :]

    def seam_between(self, above: int, below: int) -> tuple[int, int] | None:
        """The last word of one row and the first word of another, if both have words."""
        words_above, words_below = self._words_of_row.get(above), self._words_of_row.get(below)
        return (words_above[-1], words_below[0]) if words_above and words_below else None

    def between(self, index: int) -> str:
        """What stands between a word and the next one. A new row counts as a space."""
        first, second = self.words[index], self.words[index + 1]
        if first.row == second.row:
            return self.rows[first.row][first.end : second.start]
        return f"{self.rows[first.row][first.end :]} {self.rows[second.row][: second.start]}"

    def text_from(self, first: int, last: int) -> str:
        """From one word to another as the sheet has it, with the marks that follow the last."""
        start, end = self.words[first], self.words[last]
        is_at_the_end = last + 1 == len(self.words) or self.words[last + 1].row != end.row
        stop = len(self.rows[end.row]) if is_at_the_end else self.words[last + 1].start
        if start.row == end.row:
            return self.rows[start.row][start.start : stop].strip()
        between = self.rows[start.row + 1 : end.row]
        rows = [self.rows[start.row][start.start :], *between, self.rows[end.row][:stop]]
        return "\n".join(rows).strip()

    def rows_shown(self, first: int, last: int) -> str:
        return "\n".join(row.strip() for row in self.rows[first : last + 1])

    def _lay(self, line: list[str]) -> set[int]:
        """The words of the sheet that a line has, with as many as can be of those around them.

        "Do not" alone fits in many places. It belongs where the words next to it in the line are.
        """
        runs = list(self._longest_runs(line))
        anchors = [run for run in runs if self._says_what_it_is_about(run)]
        if anchors:
            laid = [run for run in runs if run in anchors or _is_nearest(run, runs, anchors)]
        else:
            laid = [run for run in runs if run.length == len(line) and self._is_clear(run)]
        return {index for run in laid for index in run.of_the_sheet}

    def _longest_runs(self, line: list[str]) -> Iterator[_Run]:
        runs = list(self._runs(line))
        longest = [0] * len(line)
        for run in runs:
            for index in run.of_the_line:
                longest[index] = max(longest[index], run.length)
        for run in runs:
            if any(longest[index] == run.length for index in run.of_the_line):
                yield run

    def _runs(self, line: list[str]) -> Iterator[_Run]:
        """Every run that is no part of a longer one in the same place."""
        lengths: dict[int, int] = {}  # of the runs that end at the word before, by place
        for index, text in enumerate([*line, ""]):
            places = self._places.get(text, ())
            going_on = {place: lengths.get(place - 1, 0) + 1 for place in places}
            for place, length in lengths.items():
                if place + 1 not in going_on:
                    yield _Run(index - length, place - length + 1, length)
            lengths = going_on

    def _is_clear(self, run: _Run) -> bool:
        """Whether words that could be anywhere, such as "6 weeks", are surely the ones meant."""
        return run.length >= _MIN_WORDS_BY_THEMSELVES or self._is_a_whole_sentence(run)

    def _is_a_whole_sentence(self, run: _Run) -> bool:
        first, last = run.of_the_sheet[0], run.of_the_sheet[-1]
        return self._ends_after(first - 1) and self._ends_after(last)

    def _ends_after(self, index: int) -> bool:
        """Whether a sentence, a row or one of its columns ends with a word."""
        is_at_an_end = index in (-1, len(self.words) - 1)
        if is_at_an_end or self.words[index].row != self.words[index + 1].row:
            return True
        between = self.between(index)
        return "\t" in between or ENDS_A_SENTENCE.search(between) is not None

    def _says_what_it_is_about(self, run: _Run) -> bool:
        return bool(content_words(" ".join(self.words[index].text for index in run.of_the_sheet)))


def _rows_on_top_of_a_page(sheet: str) -> set[int]:
    """Their numbers without the empty rows."""
    *pages, _ = sheet.split(_NEW_PAGE)
    return set(accumulate(_count_rows(page) for page in pages))


def _count_rows(page: str) -> int:
    return sum(1 for row in page.splitlines() if row.strip())


def _rows_below_a_gap(rows: list[str]) -> set[int]:
    """Their numbers without the empty rows."""
    below: set[int] = set()
    number, is_empty = 0, False
    for row in rows:
        if row.strip():
            if is_empty:
                below.add(number)
            number += 1
        is_empty = not row.strip()
    return below


def _is_nearest(run: _Run, runs: list[_Run], anchors: list[_Run]) -> bool:
    """Whether a run stands nearer than the same words elsewhere to what they are about."""
    after = [anchor for anchor in anchors if anchor.in_line > run.in_line]
    first = min((anchor.in_line for anchor in after), default=None)
    next_to_it = [anchor for anchor in after if anchor.in_line == first] or anchors[-1:]
    same = [each for each in runs if each.of_the_line == run.of_the_line]
    return any(
        run
        == min(same, key=lambda each: (each.in_sheet > anchor.in_sheet, each.words_from(anchor)))
        for anchor in next_to_it
    )


def words_in(text: str, row: int = 0) -> Iterator[Word]:
    for match in _WORD.finditer(straight_quotes(text).lower()):
        verb = _verb_before_not(match[0])
        for part in (verb, "not") if verb else (match[0],):
            yield Word(part, row, *match.span())


def _verb_before_not(word: str) -> str | None:
    """ "do" for "don't", and "should" for "shouldn't"."""
    ends_with_not = _ENDS_WITH_NOT.fullmatch(word)
    return _VERBS.get(word) or (ends_with_not["verb"] if ends_with_not else None)
