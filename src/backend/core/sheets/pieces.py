"""Number the parts of a sheet, and find the words that introduce each one.

The layout often leaves no doubt: bullets under "Do not:" belong to it. When a sheet lost its
bullets, only the first row after "Do not:" surely does. How sure the layout is about the rest
is kept, for `assembly` to compare with what the model says.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field, replace
from enum import StrEnum, auto
from typing import Iterator, Optional

from core.allowed_rows import (
    allows_it_with_limits,
    allows_one_thing,
    belongs_below,
    may_allow_something,
)
from core.answers import has_an_answer, is_an_answer
from core.cases import is_advice_for_a_case, is_surely_advice_for_a_case, names_a_case
from core.cut_donts import is_surely_the_rest, stops_in_a_dont
from core.introductions import has_a_null_sign, starts_with_a_null_sign
from core.limiting_headings import names_a_limit
from core.list_headings import side_of_items_below
from core.rows_below import (
    has_its_own_advice,
    has_words_of_its_own,
    may_be_nested_below,
    may_belong_below,
)
from core.sheets.arrows import without_arrows
from core.sheets.block import Block
from core.sheets.blocks import read_blocks
from core.sheets.limiting_blocks import with_limiting_headings_marked
from core.sheets.open_boxes import with_open_boxes_whole
from core.sheets.page_breaks import on_one_page
from core.sheets.page_rows import is_a_contact
from core.sheets.tables import Table
from core.sheets.ticked_answers import with_ticked_answers
from core.sheets.unclear_headings import with_unclear_headings_marked
from core.sheets.wording import (
    allows_a_list,
    ends_sentence,
    gives_a_time,
    has_its_own_ban,
    is_a_ban,
    is_a_sentence_of_advice,
    is_heading,
    is_label,
    is_next_step,
    is_only_a_cross,
    is_section_name,
    is_title,
    is_written_like,
    may_be_page_header,
    only_gives_a_time,
    opens_a_list,
    reads_like_a_sentence,
    refers_to_a_list,
    says_what_to_do,
    sends_for_help,
    split_sentences,
    stands_alone,
    starts_a_new_rule,
)
from core.sides import Side, has_a_cross, side_of_heading, side_of_mark


class Kind(StrEnum):
    text = auto()
    introduction = auto()  # "Do not:", "Call 911 if", "First 24 hours"
    heading = auto()  # "Wound care". It only names a subject.
    page_furniture = auto()  # "Page 1 of 3". It is never part of a line.


class Certainty(StrEnum):
    sure = auto()
    unclear = auto()  # it introduces them, but it doesn't say whether to do them
    likely = auto()
    unlikely = auto()
    no = auto()


_INTRODUCES = {Certainty.sure, Certainty.unclear}


@dataclass(frozen=True)
class Introduction:
    number: int
    certainty: Certainty


@dataclass(frozen=True)
class Piece:
    number: int
    text: str
    kind: Kind
    block: int  # pieces of one paragraph or list item have the same one
    is_item: bool = False
    introductions: tuple[Introduction, ...] = ()
    heading: Optional[int] = None
    is_next_step: bool = False  # "Then you may shower", which needs the step before it
    list_before: Optional[int] = None  # where it starts, for "If you have any of these, call us"


def split_into_pieces(text: str) -> list[Piece]:
    sheet = on_one_page(with_ticked_answers(text))
    blocks = with_open_boxes_whole(read_blocks(sheet.text))
    blocks = _with_page_headers_marked(without_arrows(blocks))
    blocks = with_limiting_headings_marked(with_unclear_headings_marked(blocks))
    reader = _Reader()
    for block, following in zip(blocks, [*blocks[1:], None]):
        if _is_page_furniture(block, first=blocks[0]):
            reader.add_furniture(block)
        else:
            reader.add(block, following)
    for row in sheet.page_furniture:
        reader.add_page_furniture(row)
    return _with_lone_introductions_as_text(reader.pieces)


def _with_page_headers_marked(blocks: list[Block]) -> list[Block]:
    times_seen = Counter(block.text for block in blocks)
    return [
        replace(block, may_be_page_header=True)
        if (times_seen[block.text] > 1 and not block.is_item and may_be_page_header(block.text))
        or _keeps_a_ban_from_its_items(block, above, below)
        else block
        for above, block, below in zip([None, *blocks], blocks, [*blocks[1:], None])
    ]


def _keeps_a_ban_from_its_items(
    block: Block, above: Optional[Block], below: Optional[Block]
) -> bool:
    """ "Rivertown Ortho" between "Do not:" and "• Drive"."""
    if not (above and below and below.is_item) or above.is_item or block.is_item or block.table:
        return False
    is_a_name = block.text[0].isupper() and not ends_sentence(block.text)
    is_new_heading = opens_a_list(block.text) or side_of_heading(block.text) is not None
    is_below_a_ban = side_of_items_below(above.text) is Side.dont and opens_a_list(above.text)
    return is_a_name and is_below_a_ban and not is_new_heading


def _with_lone_introductions_as_text(pieces: list[Piece]) -> list[Piece]:
    """ "Call 911" with nothing below it is a line. So is "2 weeks" under "Driving"."""
    finished_rules = {
        piece.number
        for piece in pieces
        if is_advice_for_a_case(piece.text)
        or allows_one_thing(piece.text)
        or has_words_of_its_own(piece.text)
    }
    introducing = {
        introduction.number
        for piece in pieces
        for introduction in piece.introductions
        if introduction.certainty is not Certainty.unlikely
        or introduction.number not in finished_rules
    }
    return [
        # As an item, so that no model can put the next row into its line.
        replace(piece, kind=Kind.text, is_item=piece.is_item or allows_one_thing(piece.text))
        if piece.kind is Kind.introduction
        and piece.number not in introducing
        and _says_something(piece)
        else piece
        for piece in pieces
    ]


def _says_something(piece: Piece) -> bool:
    is_for_a_case = is_advice_for_a_case(piece.text.rstrip(" :"))
    is_a_rule = stands_alone(piece.text) or is_for_a_case or has_words_of_its_own(piece.text)
    allows_it = allows_one_thing(piece.text) or allows_it_with_limits(piece.text)
    return is_a_rule or allows_it or _is_an_answer(piece) or has_a_null_sign(piece.text)


def _is_an_answer(piece: Piece) -> bool:
    is_under_something = bool(piece.introductions or piece.heading)
    return is_under_something and only_gives_a_time(piece.text)


_PAGE_NUMBER = re.compile(
    r"\W*(?:page|pg\.?|p\.)?\s*\d{1,2}(?:\s*(?:of|/)\s*\d{1,2})?\W*", re.IGNORECASE
)
_PAGE_OF = re.compile(r"\bpage \d{1,2} of \d{1,2}\b", re.IGNORECASE)


def _is_page_furniture(block: Block, first: Block) -> bool:
    """A page number, or the sheet's title coming back on every page. It doesn't end a list."""
    if block.is_item:
        return False
    is_numbered = _PAGE_NUMBER.fullmatch(block.text) or _PAGE_OF.search(block.text)
    is_title_again = block.may_be_page_header and block.text == first.text and is_title(block.text)
    return bool(is_numbered) or is_title_again


@dataclass
class _Scope:
    """Words that may introduce what comes after them, and what has come after them so far."""

    piece: Piece
    block: Block
    opens: bool  # False for a plain list item, which only introduces what is nested in it
    followers: list[Block] = field(default_factory=list)
    is_in_doubt: bool = False  # something in between may have ended the list
    may_have_ended: bool = False  # an empty line or other bullets came between its items
    has_ended: bool = False  # a paragraph came after it. Only another list item could go back
    # Kept, because looking through all followers for each new row would take seconds.
    has_a_cross: bool = field(init=False)  # in its own words, or in a follower
    has_nested_items: bool = False
    has_a_cut_row: bool = False
    first_item: Optional[Block] = None
    last_item: Optional[Block] = None
    first_entry: Optional[Block] = None  # an item, or a row that opens no list of its own
    last_entry: Optional[Block] = None
    has_a_gap: bool = False  # an empty line between two rows, or above the only one
    widest_gap: int = 0  # the same in empty lines

    def __post_init__(self) -> None:
        self.has_a_cross = has_a_cross(self.piece.text)

    def add(self, block: Block) -> None:
        self.followers.append(block)
        self.has_a_cross = self.has_a_cross or has_a_cross(block.text)
        self.has_a_cut_row = self.has_a_cut_row or block.is_cut
        is_nested = self.block.is_item and _is_nested(block, self.block)
        self.has_nested_items = self.has_nested_items or is_nested
        if block.is_item:
            self.first_item, self.last_item = self.first_item or block, block
        if block.is_item or not _opens_a_list(block):
            self.first_entry, self.last_entry = self.first_entry or block, block
        self._add_gap(block)

    def _add_gap(self, block: Block) -> None:
        is_between_rows = len(self.followers) > 2
        self.has_a_gap = block.follows_gap or (is_between_rows and self.has_a_gap)
        gap_before = self.widest_gap if is_between_rows else 0
        self.widest_gap = max(gap_before, block.empty_rows_above)

    @property
    def has_items(self) -> bool:
        return self.first_item is not None

    @property
    def only_gives_a_time(self) -> bool:
        return only_gives_a_time(self.piece.text)

    @property
    def only_limits(self) -> bool:
        """ "Week 1" and "If you have a drain" say nothing about whether to do it."""
        return self.only_gives_a_time or self.block.limits_its_rows

    @property
    def is_for_some(self) -> bool:
        """ "If you have a drain" says for whom, and nothing about whether to do it."""
        return self.opens and names_a_case(self.piece.text)

    @property
    def is_unsure_for_some(self) -> bool:
        """Once one row may be for everyone, so may each row after it."""
        return self.is_for_some and (self.may_have_ended or self.is_in_doubt)

    @property
    def is_unclear(self) -> bool:
        return self.block.is_unclear_heading


class _Reader:
    def __init__(self) -> None:
        self.pieces: list[Piece] = []
        self._scopes: list[_Scope] = []
        self._heading: Optional[Piece] = None
        self._blocks_read = 0
        self._pieces_up_to_a_table = 0
        self._allowing: set[int] = set()  # the numbers of rows such as "Activity: OK after 2 weeks"

    def add_page_furniture(self, row: str) -> None:
        self._add_apart(row, Kind.page_furniture)

    def add_furniture(self, block: Block) -> None:
        self._add_apart(block.text, Kind.text)

    def _add_apart(self, text: str, kind: Kind) -> None:
        self.pieces.append(Piece(len(self.pieces) + 1, text, kind, block=self._blocks_read))
        self._blocks_read += 1

    def add(self, block: Block, following: Optional[Block]) -> None:
        ends_open = block.text.endswith(":")
        is_followed = following is not None and (ends_open or not following.follows_gap)
        if block.table:
            self._add_table(block, block.table)
        elif block.is_cut:
            self._add_text(block)
        elif self._is_unclear_heading(block):
            self._add_opening(block)
        elif refers_to_a_list(block.text) and not (opens_a_list(block.text) and is_followed):
            self._add_end_of_list(block)
        elif _opens_a_list(block):
            self._add_opening(block)
        elif self._is_heading(block, following):
            self._add_heading(block)
        else:
            self._add_text(block)
        self._blocks_read += 1

    def _is_unclear_heading(self, block: Block) -> bool:
        lists = [scope for scope in self._scopes if scope.opens and not scope.only_gives_a_time]
        is_an_item = (
            lists and not block.text.endswith(":") and _could_be_in(lists[-1], block, False)
        )
        return block.is_unclear_heading and not is_an_item

    def _add_table(self, block: Block, table: Table) -> None:
        around = tuple(
            introduction
            for introduction in self._introductions_for(block)
            if (introduction.certainty is Certainty.sure and self._gives_a_time(introduction))
            or (introduction.certainty in _INTRODUCES and table.is_row_by_row)
        )
        has_headings_apart = table.is_row_by_row or any(
            cell.column is not None for cell in table.cells
        )
        headings = [
            self._add_table_heading(heading, around)
            for heading in (table.headings if has_headings_apart else ())
        ]
        for cell in table.cells:
            heading = None if cell.column is None else headings[cell.column]
            self._add_cell(cell.text, heading, around)
        self._scopes = [scope for scope in self._scopes if scope.only_gives_a_time]
        self._pieces_up_to_a_table = len(self.pieces)

    def _gives_a_time(self, introduction: Introduction) -> bool:
        return only_gives_a_time(self.pieces[introduction.number - 1].text)

    def _add_table_heading(self, heading: str, around: tuple[Introduction, ...]) -> Piece:
        introduces = side_of_heading(heading) is Side.dont or opens_a_list(heading)
        piece = self._add_piece(heading, Kind.introduction if introduces else Kind.heading, around)
        self._blocks_read += 1
        return piece

    def _add_cell(
        self, text: str, heading: Optional[Piece], around: tuple[Introduction, ...]
    ) -> None:
        introductions = around
        if heading and heading.kind is Kind.introduction:
            introductions = (*around, Introduction(heading.number, Certainty.sure))
        piece = self._add_piece(text, Kind.text, introductions, is_item=True)
        if heading and heading.kind is Kind.heading:
            piece = replace(piece, heading=heading.number)
        self.pieces[-1] = replace(piece, is_next_step=False)  # the cell before is another column's
        self._blocks_read += 1

    def _add_opening(self, block: Block) -> None:
        introductions = self._introductions_for(block)
        *before, opening = [block.text] if block.is_item else split_sentences(block.text)
        for sentence in before:
            self._add_piece(sentence, Kind.text, introductions)
        piece = self._add_piece(opening, Kind.introduction, introductions)
        if self._heading and _replaces(piece, self._heading):
            self._heading = None
        self._scopes.append(_Scope(piece, block, opens=True))

    def _add_end_of_list(self, block: Block) -> None:
        opening = next((scope for scope in reversed(self._scopes) if scope.opens), None)
        start = opening.piece.number if opening else self._start_of_the_last_list()
        piece = self._add_piece(block.text, Kind.text)
        self.pieces[-1] = replace(piece, list_before=start)
        self._scopes = []

    def _start_of_the_last_list(self) -> Optional[int]:
        rest = reversed(self.pieces[self._pieces_up_to_a_table :])
        start = next(rest, None)
        if start is None or start.kind is not Kind.text:
            return None
        for piece in rest:
            if not piece.is_item or piece.introductions != start.introductions:
                break
            start = piece
        return start.number

    def _add_heading(self, block: Block) -> None:
        self._scopes = [scope for scope in self._scopes if _outlasts_heading(scope, block)]
        for scope in self._scopes:
            scope.is_in_doubt = scope.is_in_doubt or bool(scope.followers)
        piece = self._add_piece(block.text, Kind.heading)
        self._heading = None if is_title(block.text) else piece

    def _add_text(self, block: Block) -> None:
        introductions = self._introductions_for(block)
        by_number = {scope.piece.number: scope for scope in self._scopes}
        changes_its_meaning = any(
            by_number[introduction.number].opens and not by_number[introduction.number].only_limits
            for introduction in introductions
        )
        for sentence in [block.text] if changes_its_meaning else _sentences(block):
            is_item = block.is_item or has_an_answer(sentence)
            piece = self._add_piece(sentence, Kind.text, introductions, is_item)
        if block.is_item or has_its_own_advice(piece.text):
            self._scopes.append(_Scope(piece, block, opens=False))

    def _add_piece(
        self,
        text: str,
        kind: Kind,
        introductions: tuple[Introduction, ...] = (),
        is_item: bool = False,
    ) -> Piece:
        piece = Piece(
            number=len(self.pieces) + 1,
            text=text,
            kind=kind,
            block=self._blocks_read,
            introductions=tuple(self._needed(introductions, text)),
            heading=self._heading_for(text, introductions),
            is_item=is_item,
            is_next_step=is_next_step(text) and not has_a_cross(text),
        )
        self.pieces.append(piece)
        if may_allow_something(text):
            self._allowing.add(piece.number)
        return piece

    def _heading_for(self, text: str, introductions: tuple[Introduction, ...]) -> Optional[int]:
        above = [self.pieces[introduction.number - 1].text for introduction in introductions]
        is_a_dont = any(map(has_a_cross, [text, *above])) or any(map(is_a_ban, above))
        if not self._heading or (is_a_dont and _is_for_what_to_do(self._heading)):
            return None
        return self._heading.number

    def _introductions_for(self, block: Block) -> tuple[Introduction, ...]:
        """What introduces a block. An introduction whose list has ended is dropped for good."""
        introductions = []
        still_open = []
        for scope in self._scopes:
            scope.has_ended = scope.has_ended or _is_a_new_paragraph(scope, block)
            scope.may_have_ended = scope.may_have_ended or _may_start_another_list(scope, block)
            certainty = _certainty(scope, block)
            if certainty is None:
                break
            if certainty is Certainty.likely and self._surely_allows(scope, block):
                certainty = Certainty.sure
            if scope.is_unsure_for_some and certainty is not Certainty.no:
                certainty = Certainty.unlikely  # so "Walk every day" is for everyone
            is_apart = certainty in (Certainty.unlikely, Certainty.no)
            may_end_it = is_apart and not self._reads_each_row_by_itself(scope)
            scope.is_in_doubt |= may_end_it and not block.may_be_page_header
            scope.add(block)
            still_open.append(scope)
            if certainty is not Certainty.no:
                is_unclear = scope.is_unclear and not is_apart
                certainty = Certainty.unclear if is_unclear else certainty
                introductions.append(Introduction(scope.piece.number, certainty))
        self._scopes = still_open
        return tuple(introductions)

    def _surely_allows(self, scope: _Scope, block: Block) -> bool:
        """ "Golf" below "Activity: OK after 2 weeks", even if "Rest at home." comes in between."""
        is_open = not (scope.is_in_doubt or scope.may_have_ended)
        reads_it = is_open and self._reads_each_row_by_itself(scope)
        return reads_it and belongs_below(scope.piece.text, block.text)

    def _reads_each_row_by_itself(self, scope: _Scope) -> bool:
        return scope.piece.number in self._allowing and allows_one_thing(scope.piece.text)

    def _needed(self, introductions: tuple[Introduction, ...], text: str) -> Iterator[Introduction]:
        """Without those that the words after them make superfluous.

        "Restrictions" adds nothing to "No driving", unlike "Restrictions for 2 weeks" and "If you
        have a drain".
        """
        words = [self.pieces[introduction.number - 1].text for introduction in introductions]
        last_advice = max((at for at, each in enumerate(words) if says_what_to_do(each)), default=0)
        is_answered = has_an_answer(text)
        for index, introduction in enumerate(introductions):
            is_marked_too = is_only_a_cross(words[index]) and side_of_mark(text) is Side.dont
            is_repeated = (
                is_answered
                or index < last_advice
                or (is_a_ban(words[index]) and (has_its_own_ban(text) or is_marked_too))
            )
            is_a_limit = gives_a_time(words[index]) or names_a_limit(words[index])
            is_wanted = is_a_limit or not is_repeated
            above = self.pieces[introduction.number - 1]
            is_nested = above.kind is Kind.text and above.is_item
            may_belong = may_be_nested_below if is_nested else may_belong_below
            if is_wanted and may_belong(above.text, text):
                yield introduction

    def _is_heading(self, block: Block, following: Optional[Block]) -> bool:
        if block.is_item or has_a_null_sign(block.text) or is_advice_for_a_case(block.text):
            return False
        if is_an_answer(block.text) or has_its_own_advice(block.text):
            return False
        if side_of_mark(block.text) is Side.do:
            return True
        is_label_of_next = following is not None and is_label(block.text, following.text)
        if block.may_be_page_header and any(scope.opens for scope in self._scopes):
            return False
        lists = [scope for scope in self._scopes if scope.opens and not scope.only_gives_a_time]
        if not lists or is_section_name(block.text):
            return is_heading(block.text) or is_label_of_next
        return is_heading(block.text) and not _could_be_in(lists[-1], block, is_label_of_next)


def _opens_a_list(block: Block) -> bool:
    could_open_one = opens_a_list(block.text) or block.limits_its_rows
    is_finished = has_its_own_advice(block.text)
    return _allows_what_is_below(block) or (could_open_one and not is_finished)


def _allows_what_is_below(block: Block) -> bool:
    """ "You may shower after 2 days" above "• Golf", even without its colon."""
    is_finished = block.is_item or ends_sentence(block.text)
    return allows_one_thing(block.text) and not is_finished


def _sentences(block: Block) -> list[str]:
    """The sentences of a block. A don't stays with the rows that may be its other half."""
    whole, *cut = block.text.split("\n") if block.is_cut else [block.text]
    *before, last = split_sentences(whole)
    return [*before, "\n".join([last, *cut])]


def _could_be_in(scope: _Scope, block: Block, is_label_of_next: bool) -> bool:
    """Whether "Driving" is something to avoid, in a list without bullets, or a new heading."""
    if not scope.followers:
        return scope.piece.text.endswith(":") or not is_label_of_next
    is_new_style = block.text.isupper() and not scope.followers[-1].text.isupper()
    is_after_bullets = scope.followers[0].is_item
    is_apart = _leaves_a_new_gap(scope, block) and not _is_one_more_dont(scope, block)
    return not (is_label_of_next or is_after_bullets or is_new_style or is_apart)


def _outlasts_heading(scope: _Scope, heading: Block) -> bool:
    """ "WEEK 1" also covers what is under "Activity", but not what is under "WEEK 2"."""
    is_same_style = scope.piece.text.isupper() == heading.text.isupper()
    is_under_a_heading = scope.piece.heading is not None
    return scope.only_gives_a_time and not (is_under_a_heading or is_same_style)


def _replaces(opening: Piece, heading: Piece) -> bool:
    is_same_style = opening.text.isupper() == heading.text.isupper()
    return is_same_style and not opening.text.endswith(":")


def _certainty(scope: _Scope, block: Block) -> Optional[Certainty]:
    """How surely a block belongs to these words. None if the list has ended."""
    if _is_marked_otherwise(scope, block):
        return None
    if scope.block.is_item:
        return _certainty_under_item(scope, block)
    starts_a_list = _opens_a_list(block) and not block.is_item
    if has_its_own_advice(scope.piece.text):
        is_apart = starts_a_list or block.is_unclear_heading
        goes_on = not is_apart and may_belong_below(scope.piece.text, block.text)
        return Certainty.sure if goes_on else None
    if starts_a_list:
        return _certainty_for_opening(scope, block)
    if scope.piece.text.endswith("?") and scope.followers and not block.is_item:
        return None
    return _certainty_in_list(scope, block)


def _is_marked_otherwise(scope: _Scope, block: Block) -> bool:
    """Whether "✗ Drive" comes below "OK to do", or "✓ Walk" in a list of crossed-out items."""
    if has_a_cross(block.text):
        return _is_for_what_to_do(scope.piece)
    is_ticked_under_a_ban = side_of_mark(block.mark) is Side.do and is_a_ban(scope.piece.text)
    if not (is_ticked_under_a_ban and scope.opens and scope.followers):
        return False
    ticks_are_bullets = side_of_mark(scope.followers[0].mark) is Side.do
    return scope.has_a_cross and not ticks_are_bullets


def _is_for_what_to_do(heading: Piece) -> bool:
    return side_of_heading(heading.text) is Side.do or (
        heading.kind is Kind.introduction and allows_a_list(heading.text)
    )


def _certainty_under_item(scope: _Scope, block: Block) -> Optional[Certainty]:
    is_set_further_in = block.indent > scope.block.indent + 1
    if is_surely_advice_for_a_case(scope.piece.text) and not is_set_further_in:
        return None
    is_apart = block.follows_gap and not scope.opens and not is_set_further_in
    if _is_nested(block, scope.block) and not is_apart:
        stands_alone = scope.piece.text.endswith(".") and reads_like_a_sentence(block.text)
        return Certainty.sure if scope.opens or not stands_alone else Certainty.no
    if not scope.opens or scope.has_nested_items or opens_a_list(block.text):
        return None
    return _certainty_in_list(scope, block)  # the bullets of the inner list may be lost


def _is_nested(block: Block, parent: Block) -> bool:
    if not block.is_item or block.indent < parent.indent - 1:
        return False
    sides = side_of_mark(parent.mark), side_of_mark(block.mark)
    if sides == (Side.do, Side.dont):
        return False
    has_a_no = any(starts_with_a_null_sign(item.text) for item in (parent, block))
    is_marked_like_it = block.is_marked_like(parent) or None not in sides or has_a_no
    return block.indent > parent.indent + 1 or not is_marked_like_it


def _certainty_for_opening(scope: _Scope, block: Block) -> Optional[Certainty]:
    """ "FIRST WEEK" and then "Do not:". Both count for what comes next."""
    if scope.only_limits:
        return None if _ends_a_limit(scope, block) else _certainty_in_list(scope, block)
    if not scope.followers:
        return Certainty.sure
    has_parts = opens_a_list(scope.followers[0].text)
    return Certainty.likely if has_parts and not says_what_to_do(block.text) else None


def _ends_a_limit(scope: _Scope, block: Block) -> bool:
    """ "Week 2" ends "Week 1", and so does "Constipation" once "Week 1" has rows."""
    if only_gives_a_time(block.text):
        return True
    is_same_style = scope.piece.text.isupper() == block.text.isupper()
    is_the_next_part = gives_a_time(block.text) or (bool(scope.followers) and is_same_style)
    return block.limits_its_rows and is_the_next_part


def _certainty_in_list(scope: _Scope, block: Block) -> Certainty:
    if not scope.followers and _has_to_go_on(scope.piece.text, block):
        is_the_rest = is_surely_the_rest(block.text, scope.piece.text.rstrip(" :"))
        return Certainty.sure if is_the_rest else Certainty.unclear
    is_new_rule = not scope.only_limits and (
        starts_a_new_rule(block.text, scope.piece.text)
        or (scope.has_ended and not block.is_item)
        or (block.follows_gap and sends_for_help(block.text))
        or _says_whom_to_call(scope, block)
    )
    if is_new_rule and not (block.is_item and not scope.block.is_item):
        return Certainty.no
    if not scope.followers:
        return Certainty.sure
    members = [follower for follower in scope.followers if not follower.may_be_page_header]
    if not members:
        return Certainty.likely
    if scope.only_limits and _opens_a_list(members[0]):  # "Week 1", "Do not:", "• Drive"
        members = members[1:] or [block]
    if scope.is_in_doubt or members[0].is_item != block.is_item:
        return Certainty.likely if block.text[0].islower() else Certainty.unlikely
    if is_a_ban(scope.piece.text) and _is_a_sentence_after_items(scope, block):
        return Certainty.unclear
    if scope.may_have_ended or _leaves_a_new_gap(scope, block):
        is_one_more = block.is_item or _is_one_more_dont(scope, block)
        return Certainty.likely if is_one_more else Certainty.unlikely
    if is_a_ban(scope.piece.text) and all(has_its_own_ban(each.text) for each in members):
        return Certainty.unlikely  # "Restrictions" was only a heading over "No driving"
    is_uninterrupted = len(members) == len(scope.followers)
    is_bullet_of_this_list = block.is_item and not scope.block.is_item and is_uninterrupted
    is_sure = is_bullet_of_this_list or scope.only_limits
    return Certainty.sure if is_sure else Certainty.likely


def _says_whom_to_call(scope: _Scope, block: Block) -> bool:
    """ "Go to the emergency room if you faint." or "Office: 555-0100" after the items of a list."""
    if block.is_item or not scope.followers:
        return False
    is_after_bullets = scope.has_items
    is_first_contact = is_a_contact(block.text) and not is_a_contact(scope.followers[0].text)
    return is_first_contact or (is_after_bullets and sends_for_help(block.text))


def _has_to_go_on(opening: str, block: Block) -> bool:
    """Whether "Do not" has nothing else that could be its end. "No driving" says it again."""
    is_cut = stops_in_a_dont(opening.rstrip(" :"))
    return is_cut and not (block.is_item or has_its_own_ban(block.text))


def _is_a_new_paragraph(scope: _Scope, block: Block) -> bool:
    """An empty line, then "If you have chest pain, call 911." or "Keep the bandage dry."."""
    if block.is_item or not (scope.followers and _leaves_a_new_gap(scope, block)):
        return False
    first = scope.followers[0]
    is_set_like_the_list = not first.is_item and ends_sentence(first.text)
    is_advice = is_a_sentence_of_advice(block.text)
    return sends_for_help(block.text) or (is_advice and not is_set_like_the_list)


def _may_start_another_list(scope: _Scope, block: Block) -> bool:
    """An empty line between "• Empty it" and "• Walk". What follows is as unsure as "Walk" is.

    So is "1. Wash your hands" after "1. Drive" and "2. Swim", which can be the steps of a list
    whose heading got lost.
    """
    if scope.is_for_some and scope.followers:
        return _may_end_a_list_for_some(scope, block)
    if not (block.is_item and scope.followers):
        return False
    may_be_steps = is_a_ban(scope.piece.text) and block.counts_from_one_again(scope.followers[-1])
    return may_be_steps or _leaves_a_new_gap(scope, block)


def _may_end_a_list_for_some(scope: _Scope, block: Block) -> bool:
    if scope.has_a_cut_row:
        return True  # a heading such as "Food and drink" may be in there
    is_set_otherwise = _has_another_mark if block.is_item else _has_lost_its_bullet
    return is_set_otherwise(scope, block) or block.empty_rows_above > scope.widest_gap


def _has_another_mark(scope: _Scope, block: Block) -> bool:
    first, last = scope.first_entry, scope.last_entry
    return bool(first and last) and block.starts_another_list(first, before=last)


def _has_lost_its_bullet(scope: _Scope, block: Block) -> bool:
    """ "Walk" below "• Empty it", unlike "Empty it" below "• At home:"."""
    first, last = scope.first_item, scope.last_item
    if not (first and last) or last.text.endswith(":"):
        return False
    return block.indent <= first.indent + 1


def _is_a_sentence_after_items(scope: _Scope, block: Block) -> bool:
    """ "Walk every day." after "Drive" and "Swim", if the whole list has empty lines."""
    is_like_the_list = block.is_item or not ends_sentence(block.text)
    return block.follows_gap and not (is_like_the_list or ends_sentence(scope.followers[0].text))


def _is_one_more_dont(scope: _Scope, block: Block) -> bool:
    """Whether "Swimming" after an empty line is still under "Do not:", as "Drive" before it is."""
    first = scope.followers[0]
    is_like_it = first.is_item == block.is_item and is_written_like(block.text, first.text)
    return is_like_it and (scope.is_unclear or is_a_ban(scope.piece.text))


def _leaves_a_new_gap(scope: _Scope, block: Block) -> bool:
    """An empty line, in a list that had none between its items."""
    return block.follows_gap and not scope.has_a_gap
