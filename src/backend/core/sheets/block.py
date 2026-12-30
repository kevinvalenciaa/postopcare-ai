"""One paragraph, heading or list item of a pasted sheet, or a whole table."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from core.sheets.tables import Table


@dataclass(frozen=True)
class Block:
    text: str
    mark: str = ""  # "•" or "1." for a list item
    indent: int = 0
    follows_gap: bool = False  # an empty line comes before it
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

    def is_marked_like(self, other: Block) -> bool:
        return self._mark_kind == other._mark_kind and abs(self.indent - other.indent) <= 1

    @property
    def _mark_kind(self) -> str:
        return re.sub(r"[a-z]", "a", re.sub(r"\d+", "1", self.mark.lower()))
