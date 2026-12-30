"""Tell the rows that a page adds to a sheet: its number, the clinic's name, the date of print."""

from __future__ import annotations

import re
from collections import Counter
from typing import Optional

from core.blanks import blanks
from core.list_headings import names_an_activity
from core.sheets.blocks import read_row
from core.sheets.wording import (
    ends_sentence,
    is_a_command,
    is_set_like_a_heading,
    is_title,
    is_unfinished,
    may_be_page_header,
    opens_a_list,
    sends_for_help,
    splits_an_amount,
)
from core.symptoms import names_a_symptom
from core.wording import donts

MAX_ROWS_OF_A_BREAK = 8  # between two pages, empty rows too

# Page numbers

_COUNT = r"(?:\s*(?:of|/)\s*\d{1,3})"
_WHOLE_ROW = re.compile(
    rf"\W*(?:page|pg\.?|p\.)\s*(?P<named>\d{{1,3}}){_COUNT}?\W*"
    r"|\W*(?P<before>\d{1,3})\s*\|\s*page\W*"
    r"|\s*[-–—]\s*(?P<between_dashes>\d{1,3})\s*[-–—]\s*",
    re.IGNORECASE,
)
_IN_A_ROW = re.compile(  # "Harbor Joint Institute    Page 2 of 3"
    r"\bpage (?P<counted>\d{1,3}) of \d{1,3}\b"
    r"|(?:\s{2,}|[|•·–—,-]\s*)page (?P<last>\d{1,3})\s*$"
    r"|^\s*page (?P<first>\d{1,3})(?:\s{2,}|\s*[|•·–—-])",
    re.IGNORECASE,
)
_BARE_NUMBER = re.compile(
    rf"\s*(?:(?P<plain>\d{{1,2}}){_COUNT}?|[-–—~|\[]\s*(?P<set_off>\d{{1,2}})\s*[-–—~|\]])\s*",
    re.IGNORECASE,
)
_TAKES_A_NUMBER = re.compile(
    r"\b(?:than|over|under|above|below|for|least|most|about|every|to|after|past|by|day|week)$",
    re.IGNORECASE,
)


def find_page_numbers(rows: list[str]) -> set[int]:
    """The rows with a page number. A bare "2" is one only if it is in line with the others."""
    named = {index: number for index, row in enumerate(rows) if (number := _named_number(row))}
    bare = {
        index: number
        for index, row in enumerate(rows)
        if (number := _number_in(_BARE_NUMBER.fullmatch(row))) and is_a_bare_number(rows, index)
    }
    in_order = [number for _, number in sorted({**named, **bare}.items())]
    counts_up = all(after == before + 1 for before, after in zip(in_order, in_order[1:]))
    has_others = len(in_order) > 1
    is_one = {index for index in bare if counts_up and (has_others or _stands_apart(rows, index))}
    return named.keys() | is_one


def is_a_page_number(rows: list[str], index: int) -> bool:
    return _named_number(rows[index]) is not None or is_a_bare_number(rows, index)


def _named_number(row: str) -> Optional[int]:
    match = _WHOLE_ROW.fullmatch(row)
    if match is None and not _says_something(row):
        match = _IN_A_ROW.search(row)
    return _number_in(match)


def without_page_number(row: str) -> str:
    """ "Harbor Joint Institute" from "Harbor Joint Institute    Page 2 of 3"."""
    rest = "" if _WHOLE_ROW.fullmatch(row) else _IN_A_ROW.sub(" ", row)
    return " ".join(rest.split())


def _number_in(match: Optional[re.Match[str]]) -> Optional[int]:
    return int(next(filter(None, match.groupdict().values()))) if match else None


def is_a_bare_number(rows: list[str], index: int) -> bool:
    """Whether a row is only a number that can count pages, unlike "10" above "pounds"."""
    if _BARE_NUMBER.fullmatch(rows[index]) is None:
        return False
    start = max(index - MAX_ROWS_OF_A_BREAK, 0)
    above = next(filter(str.strip, reversed(rows[start:index])), "")
    below = list(filter(str.strip, rows[index + 1 : index + 1 + MAX_ROWS_OF_A_BREAK]))
    rest = next((row for row in below if not is_letterhead(row)), "")
    is_an_amount = rows[index].strip().isdigit() and splits_an_amount(rows[index], rest)
    has_a_number_below = bool(below) and _BARE_NUMBER.fullmatch(below[0]) is not None
    has_its_page_number_below = has_a_number_below and takes_a_number(above)
    return above.rstrip()[-1:].isdigit() or not (is_an_amount or has_its_page_number_below)


def takes_a_number(text: str) -> bool:
    """ "Do not lift more than"."""
    return _TAKES_A_NUMBER.search(text.rstrip()) is not None


def _stands_apart(rows: list[str], index: int) -> bool:
    around = [rows[near] for near in (index - 1, index + 1) if 0 <= near < len(rows)]
    return len(around) < 2 or any(not row.strip() or is_letterhead(row) for row in around)


# Names, addresses and dates

_PHONE = r"\(?\b\d{3}\)?[-. ]\s?\d{3}[-. ]\d{4}\b"
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
_DATE = (
    rf"(?:{_MONTH} \d{{1,2}}(?:st|nd|rd|th)?,? \d{{4}}|\d{{1,2}} {_MONTH} \d{{4}}|{_MONTH} \d{{4}}"
    r"|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\d{4}-\d\d-\d\d|\d{1,2}/\d{4})"
    r"(?:,? (?:at )?\d{1,2}:\d\d(?::\d\d)?(?: ?[ap]\.?m\b\.?)?)?"
)
_ADDRESS = (
    r"(?:\d+ [A-Z][\w.]*(?: [A-Z][\w.]*)* (?:st|street|ave|avenue|rd|road|blvd|boulevard|dr|drive"
    r"|ln|lane|way|hwy|highway|pkwy|parkway)\b.*|\b[A-Z]{2} \d{5}\b|(?:https?://|www\.)\S+|\S+@\S+)"
)
_HAS_A_PHONE = re.compile(_PHONE)
_HAS_A_DATE = re.compile(_DATE, re.IGNORECASE)
_STANDS_FOR_ITSELF = re.compile(
    rf"{_PHONE}|{_DATE}|{_ADDRESS}|\b(?:phone|telephone|tel|fax|ph|printed|revised|rev|updated"
    r"|last (?:updated|revised|reviewed)|reviewed|effective|issued|form|version|copyright|on)\b"
    r"[.:]*"
    r"|[©#\d]+|\(?\bcontinued(?: (?:on|from) (?:the )?(?:next|previous|last) page)?\)?",
    re.IGNORECASE,
)
_PLACE = re.compile(
    r"\b(?:institute|centers?|centre|clinics?|hospital|orthop(?:a)?edics?|surgeons|associates"
    r"|physicians|group|partners|specialists)\b|\b(?:medical|surgical|health(?:care)?)\W*$",
    re.IGNORECASE,
)
_SAYS_SO = re.compile(  # "Discharge Instructions: Total Hip Replacement"
    rf"{_PHONE}|{_DATE}|{_ADDRESS}|©|\b(?:printed|revised|rev|form|continued|version|copyright"
    r"|telephone|tel|fax)\b"
    r"|\b(?:discharge|after[- ]?care|home[- ]?care|post-?op(?:erative)?|recovery)\s+"
    r"(?:instructions|guide|sheet)\b",
    re.IGNORECASE,
)
_PLAIN_WORDS = re.compile(r"[a-z\s]+")  # "on", as in "do not walk on"
_CONNECTS = frozenset("a and at for in of the".split())
_MAX_WORDS_OF_A_NAME = 10
_IS_A_CONTACT = re.compile(
    r"\W*(?:office|phone|after|clinic|nurse|day|night|weekend|emergenc|call|doctor|surgeon|pharmacy"
    r"|questions?)\b[^:]*:",
    re.IGNORECASE,
)


def is_letterhead(row: str) -> bool:
    """Whether a row could be a page's header or footer: a name, a date or an address."""
    is_part_of_a_sentence = _BARE_NUMBER.fullmatch(row) or _PLAIN_WORDS.fullmatch(row)
    if is_part_of_a_sentence or read_row(row).is_item or _IS_A_CONTACT.match(row):
        return False
    if _says_something(row):
        return False
    name = _STANDS_FOR_ITSELF.sub(" ", row)
    is_known = _SAYS_SO.search(row) or _PLACE.search(name) or is_title(row.strip())
    return bool(is_known) and _is_a_name(name)


def is_surely_letterhead(row: str) -> bool:
    """Whether it says so itself, unlike "Bathing", "Tylenol 3" and "Group Sports"."""
    return _SAYS_SO.search(row) is not None and is_letterhead(row)


def is_a_contact(row: str) -> bool:
    """ "Office: 402-555-0190", and "Phone: ____"."""
    return _IS_A_CONTACT.match(row) is not None and (names_a_phone(row) or bool(blanks(row)))


def names_a_place(row: str) -> bool:
    """ "Harbor Joint Institute"."""
    return _PLACE.search(row) is not None and is_letterhead(row)


def names_a_date(row: str) -> bool:
    return _HAS_A_DATE.search(row) is not None


def names_a_phone(row: str) -> bool:
    return _HAS_A_PHONE.search(row) is not None


def _is_a_name(text: str) -> bool:
    """ "Harbor Joint Institute", or nothing."""
    words = re.findall(r"[^\W\d_][\w'’-]*", text)
    if words and all(word.lower() in _CONNECTS for word in words):  # "For 6"
        return False
    return len(words) <= _MAX_WORDS_OF_A_NAME and all(
        word[0].isupper() or word in _CONNECTS for word in words
    )


def _says_something(row: str) -> bool:
    row = row.strip()
    return bool(ends_sentence(row) or donts(row) or is_a_command(row) or sends_for_help(row))


# Rows that come back

_ROWS_NEAR_AN_EDGE = 3
_BEFORE_THE_TEXT = -1
_MAX_ROWS_OF_A_LIST = 30
_HAS_A_DOSE = re.compile(r"\d\s*(?:mg|mcg|ml|g|units?|tablets?|pills?|capsules?)\b", re.IGNORECASE)


def find_repeated(rows: list[str]) -> set[int]:
    """The rows that come back, as a header does. "Golf" can also stand in two lists."""
    words = [_without_numbers(row) for row in rows]
    times_seen = Counter(words)
    return {
        index
        for index, row in enumerate(rows)
        if row.strip() and times_seen[words[index]] > 1 and _could_come_back(row)
    }


def find_running_heads(rows: list[str], page_numbers: set[int]) -> set[int]:
    """The rows that come back beside another page number. A name of the clinic needs only one.

    A list can also start or end the text, so the ends of the text don't make a row a header. They
    only have more copies of one that stands beside page numbers.
    """
    near_an_edge = {
        index
        for edge in (*page_numbers, _BEFORE_THE_TEXT, len(rows))
        for index in range(edge - _ROWS_NEAR_AN_EDGE, edge + _ROWS_NEAR_AN_EDGE + 1)
        if 0 <= index < len(rows)
    }
    repeated = {i for i in near_an_edge & find_repeated(rows) if _can_be_a_header(rows, i)}
    of_a_page = repeated | page_numbers | {i for i in near_an_edge if is_letterhead(rows[i])}
    edges = {index: _edge_beside(rows, index, page_numbers, of_a_page) for index in repeated}
    edges_of: dict[str, set[int]] = {}
    for index, edge in edges.items():
        if edge is not None:
            edges_of.setdefault(_without_numbers(rows[index]), set()).add(edge)

    def is_a_head(index: int) -> bool:
        beside = edges_of[_without_numbers(rows[index])]
        numbers = beside & page_numbers
        needs_one = names_the_clinic(rows[index]) or _is_a_title(rows[index], beside)
        return len(numbers) > 1 or (bool(numbers) and needs_one)

    return {index for index, edge in edges.items() if edge is not None and is_a_head(index)}


def _is_a_title(row: str, edges: set[int]) -> bool:
    """ "Rivertown Ortho" above all the text. No list has started there."""
    return _BEFORE_THE_TEXT in edges and _is_set_as_a_name(row)


def _edge_beside(
    rows: list[str], index: int, page_numbers: set[int], of_a_page: set[int]
) -> Optional[int]:
    """The nearest page number, or end of the text, that only a page's own rows part from this."""

    def is_beside(edge: int) -> bool:
        between = range(min(index, edge) + 1, max(index, edge))
        return all(other in of_a_page or not rows[other].strip() for other in between)

    near = [
        edge
        for edge in (*page_numbers, _BEFORE_THE_TEXT, len(rows))
        if abs(index - edge) <= _ROWS_NEAR_AN_EDGE and is_beside(edge)
    ]
    return min(near, key=lambda edge: (edge not in page_numbers, abs(index - edge)), default=None)


def _can_be_a_header(rows: list[str], index: int) -> bool:
    """ "Rivertown Ortho", unlike "Arm goes limp" in a list or a date below "Do not drive until"."""
    if is_surely_letterhead(rows[index]) and _is_what_the_row_above_needs(rows, index):
        return False
    return _is_set_as_a_name(rows[index]) or not is_in_a_list(rows, index)


def _is_what_the_row_above_needs(rows: list[str], index: int) -> bool:
    """Whether a date, a phone number or an address is below "until" or "Your visit:"."""
    above = rows[index - 1].strip() if index else ""
    if not above or is_a_page_number(rows, index - 1):
        return False
    return is_unfinished(above) or (above.endswith(":") and not opens_a_list(above))


def _is_set_as_a_name(row: str) -> bool:
    is_set_so = is_set_like_a_heading(" ".join(row.split()))
    return is_set_so or is_letterhead(row) or is_a_contact(row)


def is_in_a_list(rows: list[str], index: int) -> bool:
    """Whether a row without a mark can be an item below "Call us if:", on the page before too."""
    is_apart = is_at_a_break = False  # a page break has empty rows of its own
    for above in reversed(range(max(index - _MAX_ROWS_OF_A_LIST, 0), index)):
        row = rows[above].strip()
        if is_a_page_number(rows, above):
            is_apart, is_at_a_break = False, True
        elif not row:
            is_apart = not is_at_a_break
        elif opens_a_list(row):
            return True
        elif not is_letterhead(row):
            if is_apart or read_row(row).is_item:
                return False
            is_at_a_break = False
    return index > _MAX_ROWS_OF_A_LIST  # too long to tell


def _could_come_back(row: str) -> bool:
    text = " ".join(row.split())
    is_an_item = read_row(row).is_item or names_an_activity(text) or _HAS_A_DOSE.search(text)
    has_words = any(map(str.isalpha, text))
    is_a_symptom = names_a_symptom(text) and not names_the_clinic(row)
    return has_words and not (is_an_item or is_a_symptom) and may_be_page_header(text)


def names_the_clinic(row: str) -> bool:
    """ "Harbor Pain Center" and "Discharge Instructions", unlike "Yellow Discharge"."""
    return names_a_place(row) or is_surely_letterhead(row)


def _without_numbers(row: str) -> str:
    return " ".join(re.sub(r"\d+", "0", row).split())
