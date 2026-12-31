"""One paragraph, heading or list item of a pasted sheet, or a whole table."""

from __future__ import annotations

import re
from dataclasses import dataclass
from string import ascii_lowercase
from typing import Optional

from core.sheets.tables import Table

_COUNTING_MARK = re.compile(r"\(?(?:(?P<number>\d+)|(?P<letter>[a-z]))[.)]")


@dataclass(frozen=True)
class Block:
    text: str
    mark: str = ""  # "•" or "1." for a list item
    indent: int = 0
    follows_gap: bool = False  # an empty line comes before it
    empty_rows_above: int = 0
    may_be_page_header: bool = False  # it comes back, as a header does, or a sign in two lists
    starts_an_item: bool = False  # though no mark says so
    is_unclear_heading: bool = False  # "Common mistakes" above "Drive"
    limits_its_rows: bool = False  # "Goals for your third month" above "Drive"
    is_cut: bool = False  # row by row, because its halves may not belong together
    last_row_length: int = 0
    table: Optional[Table] = None  # a whole table is one block

    @property
    def is_item(self) -> bool:
        return bool(self.mark)

    def starts_another_list(self, first: Block, before: Block) -> bool:
        """Whether it can't be one more item of a list with this first item and the one before."""
        if self.indent > first.indent + 1:
            return False  # it is a part of the item before
        has_other_bullets = not self.is_marked_like(first)
        return has_other_bullets or (self.is_marked_like(before) and self._counts_again(before))

    def counts_from_one_again(self, before: Block) -> bool:
        """ "1." after "3.", unlike a list that has "1." in front of every item."""
        starts_again = self._place_in_its_list == 1 and (before._place_in_its_list or 1) > 1
        return starts_again and self.is_marked_like(before)

    def _counts_again(self, before: Block) -> bool:
        """ "1." after "3.", or "a." after "c."."""
        place_before, place = before._place_in_its_list, self._place_in_its_list
        return place is not None and place_before is not None and place <= place_before

    def is_marked_like(self, other: Block) -> bool:
        return self._mark_kind == other._mark_kind and abs(self.indent - other.indent) <= 1

    @property
    def _place_in_its_list(self) -> Optional[int]:
        """3 for "3." and "c)". A bullet has none, not even the bullet "o"."""
        mark = _COUNTING_MARK.fullmatch(self.mark.lower())
        if mark is None:
            return None
        return int(mark["number"]) if mark["number"] else ascii_lowercase.index(mark["letter"]) + 1

    @property
    def _mark_kind(self) -> str:
        return re.sub(r"[a-z]", "a", re.sub(r"\d+", "1", self.mark.lower()))
