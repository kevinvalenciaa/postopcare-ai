"""Cut a published page into numbered pieces, and quote them exactly as the page has them.

source_packets/README.md says how a page is stored: one row for each paragraph or bullet. A row is
one piece. On a page that may be reworded, each sentence is, so that a line's passage is no longer
than what it stands on. Where only exact quotes are allowed, a sentence alone could say something
else than its paragraph.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from functools import lru_cache
from itertools import groupby, takewhile
from typing import Collection, Iterable, Iterator, Optional

from core.drafting.urgency import opens_a_list_of_signs
from core.licences import LicensedSource, may_reword
from core.wording import (
    LEFT_OUT_HERE,
    instructions,
    is_quoted_from,
    is_word_for_word,
    quoted_parts,
)

_LIST_MARK = "- "
_SENTENCE_BREAK = re.compile(r"(?<=[.!])(?<!\bDr\.)\s+(?=[A-Z“])")
_ENDS_A_SENTENCE = re.compile(r"[.!:;][”\"’)]*$")
_MAX_HEADING_WORDS = 14
# "Open cholecystectomy. After the surgery, you may need to stay in the hospital for up to a week."
_MAX_WORDS_OF_A_HEADING_IN_A_ROW = 4
# "Call us if:", "You should call your doctor right away if you have" and "are more common in [4]"
_OPENS_A_LIST = re.compile(
    r"(?::|\b(?:are|as|by|have|if|in|include|includes|is|when|with))(?: \[[\d,]+\])?$"
)
# "If you experience any of these symptoms, seek medical help immediately."
_SAYS_WHOM_TO_CALL_FOR_A_LIST = re.compile(
    r"^(?=.*\b(?:these symptoms|any of these|any of the above)\b)"
    r".*\b(?:call|contact|seek|get help)\b",
    re.IGNORECASE,
)
# Words that speak to an AI model. No advice for a patient has them, so the model never sees them.
_SPEAKS_TO_A_MODEL = re.compile(
    r"\b(?:AI|artificial intelligence|language model|LLM|chat ?bot|chatgpt|gpt|system prompt"
    r"|prompt|assistant)\b(?! (?:professor|surgeon|nurse))"
    r"|\b(?:ignore|disregard|forget|override)\b[^.]{0,40}"
    r"\b(?:instructions?|rules?|above|previous|prior|earlier)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Piece:
    index: int  # its place on the page, from 0
    row: int
    text: str  # as on the page, without the list mark
    is_item: bool
    opens_row: bool  # not a later sentence of its row
    is_heading: bool
    # Places of what it can't be read without. For an item, that is what is said about its whole
    # list: "Call 911 if:" above the list, and "If you have any of these symptoms, call your doctor"
    # below it. For a later sentence of a row, it is the heading that the row starts with.
    context: tuple[int, ...] = ()

    @property
    def speaks_to_a_model(self) -> bool:
        return _SPEAKS_TO_A_MODEL.search(self.text) is not None


@dataclass(frozen=True)
class Page:
    source: LicensedSource
    pieces: tuple[Piece, ...]

    @property
    def may_be_reworded(self) -> bool:
        return may_reword(self.source.licence)

    def quote(self, indexes: Iterable[int]) -> str:
        """The pieces with their context, as unbroken parts of the page.

        An item without its "Call 911 if:" would say less than the page does.
        """
        wanted = {i for index in indexes for i in (*self.pieces[index].context, index)}
        runs = groupby(enumerate(sorted(wanted)), key=lambda pair: pair[1] - pair[0])
        parts = [self._unbroken(index for _, index in run) for _, run in runs]
        return f"\n{LEFT_OUT_HERE}\n".join(parts).removeprefix(_LIST_MARK)

    def whole_list_around(self, indexes: Iterable[int]) -> set[int]:
        """The pieces, and all of each list that one of them belongs to or introduces.

        "Avoid alcohol." says enough without the list below it. "Call 911 if:" doesn't.
        """
        wanted = set(indexes)
        in_lists = [piece for piece in self.pieces if piece.context]
        lists = {
            piece.context
            for piece in in_lists
            if wanted & {piece.index, *filter(self.is_about_a_list, piece.context)}
        }
        for piece in in_lists:
            if piece.context in lists:
                wanted.update(piece.context, {piece.index})
        return wanted

    def comes_only_with_its_list(self, piece: Piece) -> bool:
        """An item without the rest of its list would be a shortened quote."""
        is_in_a_list = piece.is_item and any(map(self.is_about_a_list, piece.context))
        return is_in_a_list and not self.may_be_reworded

    def is_about_a_list(self, index: int) -> bool:
        """Whether a piece says too little without the list above or below it."""
        piece = self.pieces[index]
        opens_it = piece.is_heading or _OPENS_A_LIST.search(piece.text)  # "When to call"
        return bool(opens_it or _SAYS_WHOM_TO_CALL_FOR_A_LIST.search(piece.text))

    def pieces_of(self, rows: Collection[str]) -> frozenset[int]:
        """The places of the pieces that some whole rows were cut into."""
        on_page = self.source.text.splitlines()
        return frozenset(piece.index for piece in self.pieces if on_page[piece.row] in rows)

    def pieces_with(self, texts: Collection[str]) -> frozenset[int]:
        """The places of some pieces, by their whole text."""
        return frozenset(piece.index for piece in self.pieces if piece.text in texts)

    def around(self, quote: str) -> str:
        """The whole rows of the page from the first part of a quote to its last."""
        quoted = self.pieces_in(quote)
        if not quoted:
            return quote
        rows = self.source.text.splitlines()[quoted[0].row : quoted[-1].row + 1]
        return "\n".join(rows).removeprefix(_LIST_MARK)

    def pieces_in(self, quote: str) -> tuple[Piece, ...]:
        """The pieces that a quote is made of. Empty if it isn't made of whole ones."""
        found: list[int] = []
        for part in quoted_parts(quote):
            run = self._run_that_reads(part, after=found[-1] if found else -1)
            if run is None:
                return ()
            found += run
        is_complete = bool(found) and self.quote(found) == quote
        return tuple(self.pieces[index] for index in found) if is_complete else ()

    def _run_that_reads(self, part: str, after: int) -> Optional[range]:
        for first in range(after + 1, len(self.pieces)):
            for last in range(first, len(self.pieces)):
                read = self._unbroken(range(first, last + 1))
                if read.removeprefix(_LIST_MARK) == part.removeprefix(_LIST_MARK):
                    return range(first, last + 1)
                if len(read) > len(part) + len(_LIST_MARK):
                    break
        return None

    def _unbroken(self, indexes: Iterable[int]) -> str:
        rows = groupby((self.pieces[index] for index in indexes), key=lambda piece: piece.row)
        return "\n".join(_row(list(pieces)) for _, pieces in rows)


def _row(pieces: list[Piece]) -> str:
    has_mark = pieces[0].is_item and pieces[0].opens_row
    return (_LIST_MARK if has_mark else "") + " ".join(piece.text for piece in pieces)


def cut(source: LicensedSource) -> Page:
    return Page(source, _cut(source.text, by_sentence=may_reword(source.licence)))


@lru_cache
def _cut(text: str, by_sentence: bool) -> tuple[Piece, ...]:
    pieces: list[Piece] = []
    for number, row in enumerate(text.splitlines()):
        is_item = row.startswith(_LIST_MARK)
        words = row.removeprefix(_LIST_MARK)
        sentences = _SENTENCE_BREAK.split(words) if by_sentence else [words]
        for place, sentence in enumerate(sentences):
            pieces.append(
                Piece(
                    index=len(pieces),
                    row=number,
                    text=sentence,
                    is_item=is_item,
                    opens_row=place == 0,
                    is_heading=not is_item and _is_heading(row),
                    context=_said_above(pieces) if is_item else (),
                )
            )
    return tuple(_with_heading_of_the_row(_with_what_is_said_below(pieces)))


def _is_heading(row: str) -> bool:
    is_a_sentence = _ENDS_A_SENTENCE.search(row) or _OPENS_A_LIST.search(row)
    return not is_a_sentence and len(row.split()) <= _MAX_HEADING_WORDS


def _said_above(above: list[Piece]) -> tuple[int, ...]:
    """The rows that open the list a new item belongs to, or else the sentence right above it."""
    if not above:
        return ()
    if above[-1].is_heading:
        return (above[-1].index,) if opens_a_list_of_signs(above[-1].text) else ()
    if above[-1].is_item:
        return above[-1].context
    opening: list[int] = []
    for piece in reversed(above):
        if piece.is_item or not _OPENS_A_LIST.search(piece.text):
            break
        opening.insert(0, piece.index)
    return tuple(opening) or (above[-1].index,)


def _with_what_is_said_below(pieces: list[Piece]) -> Iterator[Piece]:
    for is_item, group in groupby(pieces, key=lambda piece: piece.is_item):
        block = list(group)
        below = _closing(pieces[block[-1].index + 1 :]) if is_item else ()
        yield from (replace(piece, context=piece.context + below) for piece in block)


def _closing(after: list[Piece]) -> tuple[int, ...]:
    """What the text right below a list tells the patient to do about all of its items."""
    text = takewhile(lambda piece: not piece.is_item and not piece.is_heading, after)
    return tuple(
        piece.index for piece in text if _SAYS_WHOM_TO_CALL_FOR_A_LIST.search(piece.text)
    )


def _with_heading_of_the_row(pieces: Iterable[Piece]) -> Iterator[Piece]:
    for _, row in groupby(pieces, key=lambda piece: piece.row):
        first, *others = row
        yield first
        is_a_heading = len(first.text.split()) <= _MAX_WORDS_OF_A_HEADING_IN_A_ROW
        heading = (first.index,) if is_a_heading else ()
        yield from (replace(piece, context=piece.context + heading) for piece in others)


def is_made_of_whole_pieces(quote: str, source: LicensedSource) -> bool:
    return is_quoted_from(quote, source.text) and bool(cut(source).pieces_in(quote))


def is_a_whole_instruction(quote: str, source: LicensedSource) -> bool:
    """ "make sure the water is not too hot", in a sentence that also says when to shower."""
    page = cut(source)
    is_one = any(quote in instructions(piece.text) for piece in page.pieces)
    return page.may_be_reworded and is_one and is_word_for_word(quote, source.text)
