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

from core.sheets.blocks import Block, read_blocks
from core.sheets.wording import (
    gives_a_time,
    has_its_own_ban,
    is_a_ban,
    is_heading,
    is_label,
    is_next_step,
    is_section_name,
    is_title,
    may_be_page_header,
    only_gives_a_time,
    opens_a_list,
    reads_like_a_sentence,
    refers_to_a_list,
    says_what_to_do,
    split_sentences,
    stands_alone,
    starts_a_new_rule,
)


class Kind(StrEnum):
    text = auto()
    introduction = auto()  # "Do not:", "Call 911 if", "First 24 hours"
    heading = auto()  # "Wound care". It only names a subject.


class Certainty(StrEnum):
    sure = auto()
    likely = auto()
    unlikely = auto()
    no = auto()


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
    blocks = _with_page_headers_marked(read_blocks(text))
    reader = _Reader()
    for block, following in zip(blocks, [*blocks[1:], None]):
        if _is_page_furniture(block, first=blocks[0]):
            reader.add_furniture(block)
        else:
            reader.add(block, following)
    return _with_lone_introductions_as_text(reader.pieces)


def _with_page_headers_marked(blocks: list[Block]) -> list[Block]:
    times_seen = Counter(block.text for block in blocks)
    return [
        replace(block, may_be_page_header=True)
        if times_seen[block.text] > 1 and not block.is_item and may_be_page_header(block.text)
        else block
        for block in blocks
    ]


def _with_lone_introductions_as_text(pieces: list[Piece]) -> list[Piece]:
    """ "Call 911" with nothing below it is a line. So is "2 weeks" under "Driving"."""
    introducing = {i.number for piece in pieces for i in piece.introductions}
    return [
        replace(piece, kind=Kind.text)
        if piece.kind is Kind.introduction
        and piece.number not in introducing
        and (stands_alone(piece.text) or _is_an_answer(piece))
        else piece
        for piece in pieces
    ]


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

    @property
    def only_gives_a_time(self) -> bool:
        return only_gives_a_time(self.piece.text)


class _Reader:
    def __init__(self) -> None:
        self.pieces: list[Piece] = []
        self._scopes: list[_Scope] = []
        self._heading: Optional[Piece] = None
        self._blocks_read = 0

    def add_furniture(self, block: Block) -> None:
        self.pieces.append(
            Piece(len(self.pieces) + 1, block.text, Kind.text, block=self._blocks_read)
        )
        self._blocks_read += 1

    def add(self, block: Block, following: Optional[Block]) -> None:
        is_followed = following is not None and not following.follows_gap
        if refers_to_a_list(block.text) and not (opens_a_list(block.text) and is_followed):
            self._add_end_of_list(block)
        elif opens_a_list(block.text):
            self._add_opening(block)
        elif self._is_heading(block, following):
            self._add_heading(block)
        else:
            self._add_text(block)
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
        start = None
        for piece in reversed(self.pieces):
            if piece.kind is not Kind.text or not (piece.is_item or start is None):
                break
            start = piece.number
        return start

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
            by_number[introduction.number].opens
            and not by_number[introduction.number].only_gives_a_time
            for introduction in introductions
        )
        for sentence in [block.text] if changes_its_meaning else split_sentences(block.text):
            piece = self._add_piece(sentence, Kind.text, introductions, block.is_item)
        if block.is_item:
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
            heading=self._heading.number if self._heading else None,
            is_item=is_item,
            is_next_step=is_next_step(text),
        )
        self.pieces.append(piece)
        return piece

    def _introductions_for(self, block: Block) -> tuple[Introduction, ...]:
        """What introduces a block. An introduction whose list has ended is dropped for good."""
        introductions = []
        still_open = []
        for scope in self._scopes:
            certainty = _certainty(scope, block)
            if certainty is None:
                break
            is_apart = certainty in (Certainty.unlikely, Certainty.no)
            scope.is_in_doubt |= is_apart and not block.may_be_page_header
            scope.followers.append(block)
            still_open.append(scope)
            if certainty is not Certainty.no:
                introductions.append(Introduction(scope.piece.number, certainty))
        self._scopes = still_open
        return tuple(introductions)

    def _needed(self, introductions: tuple[Introduction, ...], text: str) -> Iterator[Introduction]:
        """Without those that the words after them make superfluous.

        "Restrictions" adds nothing to "No driving", unless it is "Restrictions for 2 weeks".
        """
        words = [self.pieces[introduction.number - 1].text for introduction in introductions]
        for index, introduction in enumerate(introductions):
            is_repeated = any(map(says_what_to_do, words[index + 1 :])) or (
                is_a_ban(words[index]) and has_its_own_ban(text)
            )
            if gives_a_time(words[index]) or not is_repeated:
                yield introduction

    def _is_heading(self, block: Block, following: Optional[Block]) -> bool:
        if block.is_item:
            return False
        is_label_of_next = following is not None and is_label(block.text, following.text)
        if block.may_be_page_header and any(scope.opens for scope in self._scopes):
            return False
        lists = [scope for scope in self._scopes if scope.opens and not scope.only_gives_a_time]
        if not lists or is_section_name(block.text):
            return is_heading(block.text) or is_label_of_next
        return is_heading(block.text) and not _could_be_in(lists[-1], block, is_label_of_next)


def _could_be_in(scope: _Scope, block: Block, is_label_of_next: bool) -> bool:
    """Whether "Driving" is something to avoid, in a list without bullets, or a new heading."""
    if not scope.followers:
        return scope.piece.text.endswith(":") or not is_label_of_next
    is_new_style = block.text.isupper() and not scope.followers[-1].text.isupper()
    is_after_bullets = scope.followers[0].is_item
    return not (
        is_label_of_next or is_after_bullets or is_new_style or _leaves_a_new_gap(scope, block)
    )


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
    if scope.block.is_item:
        return _certainty_under_item(scope, block)
    if opens_a_list(block.text) and not block.is_item:
        return _certainty_for_opening(scope, block)
    if scope.piece.text.endswith("?") and scope.followers and not block.is_item:
        return None
    return _certainty_in_list(scope, block)


def _certainty_under_item(scope: _Scope, block: Block) -> Optional[Certainty]:
    if block.is_item and _is_nested(block, scope.block):
        stands_alone = scope.piece.text.endswith(".") and reads_like_a_sentence(block.text)
        return Certainty.sure if scope.opens or not stands_alone else Certainty.no
    has_nested_items = any(_is_nested(other, scope.block) for other in scope.followers)
    if not scope.opens or has_nested_items or opens_a_list(block.text):
        return None
    return _certainty_in_list(scope, block)  # the bullets of the inner list may be lost


def _is_nested(block: Block, parent: Block) -> bool:
    if not block.is_item or block.indent < parent.indent - 1:
        return False
    return block.indent > parent.indent + 1 or not block.is_marked_like(parent)


def _certainty_for_opening(scope: _Scope, block: Block) -> Optional[Certainty]:
    """ "FIRST WEEK" and then "Do not:". Both count for what comes next."""
    if scope.only_gives_a_time:
        return None if only_gives_a_time(block.text) else _certainty_in_list(scope, block)
    if not scope.followers:
        return Certainty.sure
    has_parts = opens_a_list(scope.followers[0].text)
    return Certainty.likely if has_parts and not says_what_to_do(block.text) else None


def _certainty_in_list(scope: _Scope, block: Block) -> Certainty:
    is_new_rule = not scope.only_gives_a_time and starts_a_new_rule(block.text, scope.piece.text)
    if is_new_rule and not (block.is_item and not scope.block.is_item):
        return Certainty.no
    if not scope.followers:
        return Certainty.sure
    members = [follower for follower in scope.followers if not follower.may_be_page_header]
    if not members:
        return Certainty.likely
    if scope.is_in_doubt or members[0].is_item != block.is_item:
        return Certainty.likely if block.text[0].islower() else Certainty.unlikely
    if _leaves_a_new_gap(scope, block):
        return Certainty.likely if block.is_item else Certainty.unlikely
    if is_a_ban(scope.piece.text) and all(has_its_own_ban(each.text) for each in members):
        return Certainty.unlikely  # "Restrictions" was only a heading over "No driving"
    is_uninterrupted = len(members) == len(scope.followers)
    is_bullet_of_this_list = block.is_item and not scope.block.is_item and is_uninterrupted
    is_sure = is_bullet_of_this_list or scope.only_gives_a_time
    return Certainty.sure if is_sure else Certainty.likely


def _leaves_a_new_gap(scope: _Scope, block: Block) -> bool:
    """An empty line, in a list that had none between its items."""
    first, *others = scope.followers
    return block.follows_gap and not any(other.follows_gap for other in others or [first])
