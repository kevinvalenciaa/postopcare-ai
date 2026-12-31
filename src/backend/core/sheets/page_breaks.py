"""Put a sheet that was copied page by page back on one page.

A PDF leaves "Page 1 of 3" and the clinic's name in the middle of a sentence. Those rows are taken
out, and so are the empty rows if the sentence goes on below them. Only its place shows what a row
is: "Harbor Joint Institute, 402-555-0136" can also be whom to call.
"""

from __future__ import annotations

import re
from itertools import groupby
from typing import NamedTuple, Optional

from core.cut_donts import (
    can_head_a_list,
    could_be_the_rest,
    leaves_a_dont_open,
    needs_a_verb,
    stops_in_a_dont,
)
from core.page_details import asks_for, is_a_notice, takes_a_number
from core.sheets.blocks import read_row
from core.sheets.cut_lists import (
    is_in_a_list_for_some,
    is_in_a_list_of_donts,
    with_lists_of_donts_whole,
)
from core.sheets.cut_numbers import with_numbers_in_their_sentences
from core.sheets.page_rows import (
    MAX_ROWS_OF_A_BREAK,
    find_page_numbers,
    find_repeated,
    find_running_heads,
    is_a_bare_number,
    is_a_page_number,
    is_letterhead,
    is_surely_letterhead,
    names_a_place,
)
from core.sheets.table_breaks import with_tables_whole
from core.sheets.wording import (
    ends_sentence,
    is_heading,
    is_unfinished,
    starts_mid_sentence,
)
from core.wording import donts

_LOOKS_LIKE_A_TABLE = re.compile(r"\t|\S {3,}\S")
_MIN_WORDS_OF_A_SENTENCE = 6
_MAX_ROWS_OF_A_SENTENCE = 12
_STARTS_WITH_NOT = re.compile(r"\s*(?P<word>not|NOT)(?:\s+(?P<rest>[a-z].*)|\s*$)")
_ENDS_WITH_DO = re.compile(r"\b(?:[Dd]o|DO|should|must|may)\s*$")
_IN_BETWEEN = re.compile(r"(?<=\S)\s+[•●▪■|]\s+")  # "Harbor Joint Institute • 402-555-0136"
_OPENS_A_NAME = re.compile(r"(?:a|an|the|your|our|their|his|her)\b")
_TAKES_A_NAME = re.compile(
    r"\b(?:call|(?<!to )contact|phone|see|visit|ask|tell|at|to|from|by)(?: the| our)?$",
    re.IGNORECASE,
)


class OnePage(NamedTuple):
    text: str
    page_furniture: tuple[str, ...]  # page numbers, and what a page repeats at its top or bottom


def on_one_page(text: str) -> OnePage:
    rows, furniture = with_tables_whole(_with_do_and_not_together(text.splitlines()))
    pages = _Pages(rows)
    kept: list[str] = []
    for is_between_pages, stretch in groupby(range(len(rows)), key=pages.may_be_between_pages):
        indexes = list(stretch)
        out = pages.furniture_in(indexes, kept) if is_between_pages else set()
        goes_on = is_between_pages and pages.goes_on_below(indexes, kept, has_furniture=bool(out))
        for index in indexes:
            if index in out:
                furniture.append(" ".join(rows[index].split()))
            elif rows[index].strip():
                kept.append(_IN_BETWEEN.sub(", ", rows[index]) if is_between_pages else rows[index])
            elif not goes_on:
                kept.append(rows[index])
        starts_anew = bool(out) and pages.starts_anew_below(indexes, kept)
        if starts_anew and is_in_a_list_for_some(kept):
            kept.append("")  # nobody can tell whether "If you have a drain:" goes on
    whole = with_numbers_in_their_sentences(with_lists_of_donts_whole(kept))
    return OnePage("\n".join(whole), tuple(furniture))


def _with_do_and_not_together(rows: list[str]) -> list[str]:
    """ "Do not" and "put cream on it", from "Do" and "not put cream on it"."""
    together: list[Optional[str]] = list(rows)
    for index, row in enumerate(rows):
        rest = _STARTS_WITH_NOT.match(row)
        above = _row_that_ends_with_do(rows, index) if rest else None
        if rest and above is not None:
            together[above] = f"{together[above].rstrip()} {rest['word']}"
            together[index] = rest["rest"]
    return [row for row in together if row is not None]


def _row_that_ends_with_do(rows: list[str], below: int) -> Optional[int]:
    has_an_unknown_row = False
    for index in range(below - 1, max(below - 1 - MAX_ROWS_OF_A_BREAK, -1), -1):
        row = rows[index]
        if _ENDS_WITH_DO.search(row):
            is_a_heading = row.strip().lower() == "do"
            return None if has_an_unknown_row and is_a_heading else index
        is_of_a_page = is_a_page_number(rows, index) or is_letterhead(row) or is_a_notice(row)
        if not row.strip() or is_of_a_page:
            continue
        if starts_mid_sentence(row.strip()) or is_unfinished(row.strip()):
            return None
        has_an_unknown_row = True
    return None


class _Pages:
    def __init__(self, rows: list[str]) -> None:
        self._rows = rows
        self._numbers = find_page_numbers(rows)
        self._repeated = find_repeated(rows)
        self._running_heads = find_running_heads(rows, self._numbers)

    def may_be_between_pages(self, index: int) -> bool:
        row = self._rows[index]
        return (
            not row.strip()
            or index in self._numbers | self._repeated
            or is_a_bare_number(self._rows, index)
            or is_letterhead(row)
            or is_a_notice(row)
        )

    def furniture_in(self, indexes: list[int], kept: list[str]) -> set[int]:
        """The rows of a stretch that surely aren't part of the text around it."""
        notices = {index for index in indexes if is_a_notice(self._rows[index])}
        return notices | self._names_in(indexes, notices, kept)

    def _names_in(self, indexes: list[int], notices: set[int], kept: list[str]) -> set[int]:
        names = {index for index in indexes if self._rows[index].strip()} - notices
        above, below = _sentence_at_the_end(kept), _sentence_at_the_start(self._below(indexes))
        is_cut = stops_in_a_dont(above) or (bool(above) and is_unfinished(above))
        goes_on = _is_open(above) and starts_mid_sentence(below)
        heads = names & self._running_heads
        if is_in_a_list_of_donts(kept, self._below(indexes)):
            heads |= self._letterhead_in_a_list(indexes)
        if numbers := names & self._numbers:
            others = {index for index in names if not _belongs_to(above, self._rows[index], below)}
            return numbers | heads | (others if is_cut or goes_on else set())
        is_a_cut_dont = is_cut or (goes_on and bool(donts(f"{above} {below}")))
        may_fit = any(self._could_fit(above, index, below) for index in names)
        return names if is_a_cut_dont and not may_fit else heads

    def _letterhead_in_a_list(self, indexes: list[int]) -> set[int]:
        """Its items have marks, or "Group Sports" could be one of them."""
        has_marks = read_row(self._below(indexes)[0]).is_item
        return {
            index
            for index in indexes
            if is_surely_letterhead(self._rows[index])
            or (has_marks and names_a_place(self._rows[index]))
        }

    def _below(self, indexes: list[int]) -> list[str]:
        return self._rows[indexes[-1] + 1 :]

    def _could_fit(self, above: str, index: int, below: str) -> bool:
        """Whether a row could be part of the sentence, as "Tylenol PM" is below "Do not take"."""
        row = self._rows[index]
        if is_a_bare_number(self._rows, index):
            return takes_a_number(above) and not below[:1].isdigit()
        takes_a_name = _TAKES_A_NAME.search(above) and not _OPENS_A_NAME.match(below)
        is_what_it_bans = can_head_a_list(above) and not is_letterhead(row)
        return bool(takes_a_name) or is_what_it_bans or _belongs_to(above, row, below)

    def goes_on_below(self, indexes: list[int], kept: list[str], has_furniture: bool) -> bool:
        """Whether the sentence above goes on below, for all that its words tell."""
        above, below = _sentence_at_the_end(kept), _sentence_at_the_start(self._below(indexes))
        if not (below and _is_open(above)):
            return False
        if starts_mid_sentence(below):
            is_long = len(above.split()) >= _MIN_WORDS_OF_A_SENTENCE and not above[0].islower()
            return has_furniture or is_long or leaves_a_dont_open(above)
        return has_furniture and leaves_a_dont_open(above) and could_be_the_rest(below)

    def starts_anew_below(self, indexes: list[int], kept: list[str]) -> bool:
        """Whether nothing there looks like the rest of the sentence above."""
        first = next(filter(str.strip, self._below(indexes)), "")
        if not first or read_row(first).is_item:
            return bool(first)
        above = _sentence_at_the_end(kept)
        may_go_on = bool(above) and (is_unfinished(above) or leaves_a_dont_open(above))
        return not (may_go_on or starts_mid_sentence(first.strip()))


def _belongs_to(above: str, row: str, below: str) -> bool:
    """Whether a row is what "Do not take" is about, such as "Extra Strength Tylenol"."""
    is_of_a_page = is_surely_letterhead(row) or names_a_place(row)
    return asks_for(above, row, below) or not (is_of_a_page or needs_a_verb(above))


def _is_open(sentence: str) -> bool:
    has_an_end = ends_sentence(sentence) or sentence.endswith(":")
    return bool(sentence) and not (has_an_end or is_heading(sentence))


def _sentence_at_the_end(rows: list[str]) -> str:
    """The words above a page break, back to an empty row or a list mark."""
    paragraph: list[str] = []
    for row in reversed(rows[-_MAX_ROWS_OF_A_SENTENCE:]):
        if _LOOKS_LIKE_A_TABLE.search(row) or (paragraph and not row.strip()):
            break
        block = read_row(row)
        paragraph.insert(0, block.text)
        if block.is_item:
            break
    return " ".join(filter(None, paragraph))


def _sentence_at_the_start(rows: list[str]) -> str:
    """The words below a page break, up to an empty row, a list mark or the end of a sentence."""
    paragraph: list[str] = []
    for row in rows[:_MAX_ROWS_OF_A_SENTENCE]:
        is_apart = read_row(row).is_item or _LOOKS_LIKE_A_TABLE.search(row) or not row.strip()
        if is_apart or (paragraph and ends_sentence(paragraph[-1])):
            break
        paragraph.append(row.strip())
    return " ".join(paragraph)
