"""Find the other half of a don't that a new row, or a new page, cuts in two.

"• Do not take", a clinic's name and "Tylenol with your pills." may be one sentence. Where that is
sure, the rows are joined. Where it only may be, they stay together as one problem to settle, since
"Tylenol with your pills." on its own tells the patient to take it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from core.cut_donts import (
    can_head_a_list,
    could_be_banned,
    could_be_the_rest,
    is_a_lone_no,
    is_in_a_paragraph,
    leaves_a_dont_open,
    needs_a_verb,
    says_enough,
    stops_in_a_dont,
)
from core.list_headings import may_head_donts, names_an_activity
from core.sheets.block import Block
from core.sheets.wording import (
    ends_sentence,
    is_heading,
    is_unfinished,
    opens_a_list,
    split_sentences,
    starts_mid_sentence,
)

_MAX_ROWS_OF_A_HEADER = 4
_MAX_ROWS_KEPT_TOGETHER = 8
_ENDS_WITH_A_PHONE = re.compile(r"\d{3}[-. ]\d{4}\W*$")


@dataclass(frozen=True)
class Seam:
    """Where a block ends and the next rows start."""

    above: Block
    below: list[Block]  # at least one row
    full_length: float  # of a row that was wrapped

    def joins_a_dont(self) -> Optional[bool]:
        """Whether the next row surely is the rest of a don't. None if no don't is cut here."""
        row = self.below[0]
        if leaves_a_dont_open(self.above.text) and self._goes_on_later():
            return False
        if self._finds_its_verb_later():
            return False
        if _stops_mid_row(self.above) or self._has_one_row_left():
            return self._is_surely_the_rest()
        if _has_no_end(self.above) and row.text[0].islower() and not row.starts_an_item:
            return True
        return None

    def may_join_a_dont(self) -> bool:
        """Whether the next row could be the rest of a don't, so that it can't stand alone."""
        row = self.below[0]
        if self.above.table or row.table or row.is_item:
            return False
        if self.above.is_cut:
            has_room = self.above.text.count("\n") < _MAX_ROWS_KEPT_TOGETHER
            return has_room and (self._still_lacks_its_end() or self._goes_on_later())
        if _stops_mid_row(self.above) or self._finds_its_verb_later():
            return True
        return leaves_a_dont_open(self.above.text) and (
            self._has_its_end_below() or self._is_between_items() or self._goes_on_later()
        )

    def _has_one_row_left(self) -> bool:
        """ "Tylenol with your pills." below "• Do not take", unless more items may follow."""
        above, (row, *others) = self.above, self.below
        is_an_item_of_its_own = above.is_item and is_a_lone_no(above.text)
        if not (is_an_item_of_its_own or stops_in_a_dont(above.text) or _has_no_end(above)):
            return False
        if not others or others[0].is_item or others[0].follows_gap:
            return above.is_item
        is_followed_by_advice = ends_sentence(row.text) and says_enough(others[0].text)
        is_no_item = row.text[0].islower() and others[0].text[0].isupper()
        return is_followed_by_advice and (is_no_item or not needs_a_verb(above.text))

    def _is_surely_the_rest(self) -> bool:
        row = self.below[0]
        numbers = [near.text.isdigit() for near in self.below[:_MAX_ROWS_OF_A_HEADER]]
        if numbers[0] and sum(numbers) > 1:  # one of them is the page's
            return False
        is_out_of_place = needs_a_verb(self.above.text) or _stands_for_itself(row.text)
        return row.text[0].islower() or not is_out_of_place

    def _still_lacks_its_end(self) -> bool:
        row = self.below[0].text
        if row[0].islower():
            return True
        says_more = _stands_for_itself(row) or is_heading(row)
        nothing_fits_yet = all(map(_stands_for_itself, self.above.text.split("\n")[1:]))
        return not says_more and (nothing_fits_yet or not ends_sentence(self.above.text))

    def _has_its_end_below(self) -> bool:
        is_a_list = may_head_donts(self.above.text) and not is_in_a_paragraph(self.above.text)
        return not is_a_list and could_be_the_rest(self._paragraph_below())

    def _paragraph_below(self) -> str:
        """The next row, and those that it was wrapped into."""
        text = ""
        for row in self.below:
            text = f"{text} {row.text}".strip()
            if row.last_row_length < self.full_length or ends_sentence(row.text):
                break
        return text

    def _is_between_items(self) -> bool:
        """ "Motrin while you take Eliquis" with no mark, below "• Never take Advil or"."""
        row, *others = self.below
        is_the_only_one = (
            self.above.is_item and bool(others) and others[0].is_marked_like(self.above)
        )
        return is_the_only_one and not is_heading(row.text) and could_be_the_rest(f"{row.text}.")

    def _goes_on_later(self) -> bool:
        """Whether "near the wound." comes after a row or two that a page put in between."""
        is_cut = _stops_mid_row(self.above) or (self.above.is_item and _has_no_end(self.above))
        for between, row in zip(self.below[:_MAX_ROWS_OF_A_HEADER], self.below[1:]):
            if row.table or row.is_item or not self._stands_apart(between):
                return False
            is_the_rest = _is_a_bare_end(row.text) and not _is_a_bare_end(between.text)
            if starts_mid_sentence(row.text) or (is_the_rest and is_cut):
                return True
        return False

    def _finds_its_verb_later(self) -> bool:
        """ "put weight on it" below "Try not to" and "Rivertown Ortho"."""
        if not (needs_a_verb(self.above.text) or is_a_lone_no(self.above.text)):
            return False
        for between, row in zip(self.below[:_MAX_ROWS_OF_A_HEADER], self.below[1:]):
            if between.is_item or row.table or row.is_item or could_be_banned(between.text):
                return False
            if row.text[0].islower() and _starts_with_a_verb(row.text):
                return True
        return False

    def _stands_apart(self, row: Block) -> bool:
        """Whether a row starts and ends by itself, as a page's header does."""
        if row.table or row.is_item or starts_mid_sentence(row.text) or is_unfinished(row.text):
            return False
        has_an_end = ends_sentence(row.text) or _ENDS_WITH_A_PHONE.search(row.text) is not None
        return has_an_end or row.last_row_length < self.full_length


def _stops_mid_row(block: Block) -> bool:
    """ "Keep it dry. Do not", unlike "Do not" on a row of its own, which can head a list."""
    if stops_in_a_dont(block.text):
        return not can_head_a_list(block.text)
    is_a_heading = opens_a_list(block.text) and not is_in_a_paragraph(block.text)
    return _has_no_end(block) and not is_a_heading


def _has_no_end(block: Block) -> bool:
    """ "Do not take Tylenol with"."""
    return leaves_a_dont_open(block.text) and is_unfinished(block.text)


def _starts_with_a_verb(row: str) -> bool:
    return names_an_activity(row) or says_enough(row)


def _is_a_bare_end(row: str) -> bool:
    """ "10 days."."""
    first = split_sentences(row)[0]
    return ends_sentence(first) and not _stands_for_itself(first)


def _stands_for_itself(row: str) -> bool:
    """ "Rest at home." and "Questions? Call 402-555-0190"."""
    return says_enough(row) or _ENDS_WITH_A_PHONE.search(row) is not None
