"""Build a draft from the numbers and wordings that the model answered with."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date
from itertools import count
from typing import Iterable, Optional

from core.checks.guide import CheckedGuide, Line
from core.checks.left_out_signs import is_a_sign, unsaid_of
from core.checks.warning_signs import URGENCY
from core.drafting.faults import Fault, fault_in
from core.drafting.fixed_lines import FIXED_LINES
from core.drafting.pieces import Page, Piece, cut
from core.drafting.same_meaning import share_of_words
from core.drafting.us_words import laparoscopic_for_keyhole
from core.guide_days import Days, days_in
from core.review.line_groups import group_for
from core.wording import same_words
from db.models import ActionLevel, GuideVersion, Origin, Statement, Topic
from ingestion.source_importer import PacketSource, to_row


# A line in plain words keeps at least this share of its passage's words.
_SAYS_SOME_OF_IT = 0.3
FIRST_EXACT_NUMBER = 1001  # for the pieces that have to stay word for word


@dataclass(frozen=True)
class DraftedLine:
    text: str
    topic: Topic
    action_level: ActionLevel
    source: Optional[PacketSource] = None  # empty: from the app's fixed list
    quote: Optional[str] = None

    @property
    def origin(self) -> Origin:
        return Origin.source if self.source else Origin.fixed_list

    @property
    def days(self) -> Days:
        return days_in(self.text, self.topic)


@dataclass(frozen=True)
class UnusedPieces:
    source: PacketSource
    texts: tuple[str, ...]


@dataclass(frozen=True)
class Draft:
    lines: tuple[DraftedLine, ...]
    dropped: Counter[Fault]
    unused: tuple[UnusedPieces, ...]  # by page, for every page the model was given


class NumberedPages:
    """The pages, with a number for each of their pieces.

    The number says what the page's terms allow, because a model has to look at it for every line.
    With only a mark beside the piece, the small model reworded most of the exact quotes.
    """

    def __init__(self, sources: Iterable[PacketSource]) -> None:
        self.pages = tuple(map(cut, sources))
        numbers = {True: count(1), False: count(FIRST_EXACT_NUMBER)}
        self._places = {
            next(numbers[page.may_be_reworded]): (page, piece)
            for page in self.pages
            for piece in page.pieces
        }
        self._for_others = {
            page.source.id: page.pieces_of(page.source.for_others) for page in self.pages
        }
        self._numbers = {
            (page.source.id, piece.index): number
            for number, (page, piece) in self._places.items()
        }

    def number_of(self, page: Page, index: int) -> int:
        return self._numbers[page.source.id, index]

    def place_of(self, number: int) -> Optional[tuple[Page, Piece]]:
        """None if the model was never shown a piece with this number."""
        page, piece = self._places.get(number, (None, None))
        return (page, piece) if piece and self.is_shown(page, piece) else None

    def is_shown(self, page: Page, piece: Piece) -> bool:
        return not piece.speaks_to_a_model and piece.index not in self._for_others[page.source.id]

    def whole_list_around(self, page: Page, indexes: Iterable[int]) -> set[int]:
        """The pieces and their whole lists, but not an item that is for other patients."""
        return page.whole_list_around(indexes) - self._for_others[page.source.id]


@dataclass(frozen=True)
class Proposal:
    """A line of the model's answer, as sent."""

    pieces: tuple[int, ...]
    topic: Topic
    action_level: ActionLevel
    wording: Optional[str]


def assemble(numbered: NumberedPages, proposals: Iterable[Proposal]) -> Draft:
    kept: list[DraftedLine] = [
        DraftedLine(line.text, line.topic, line.action_level) for line in FIXED_LINES
    ]
    dropped: Counter[Fault] = Counter()
    for proposal in proposals:
        line = _line_from(proposal, numbered)
        fault = line if isinstance(line, Fault) else _fault_of(line)
        if fault:
            dropped[fault] += 1
        elif not any(same_words(line.text, other.text) for other in kept):
            kept.append(line)
    return Draft(
        lines=tuple(sorted(kept, key=_reading_order)),
        dropped=dropped,
        unused=tuple(_unused(page, kept) for page in numbered.pages),
    )


def _line_from(proposal: Proposal, numbered: NumberedPages) -> DraftedLine | Fault:
    places = [numbered.place_of(number) for number in proposal.pieces]
    if not places or None in places:
        return Fault.no_such_piece
    page = places[0][0]
    if any(other is not page for other, _ in places):
        return Fault.several_pages
    indexes = {piece.index for _, piece in places}
    if page.may_be_reworded:
        quote = page.quote(indexes)
        text = laparoscopic_for_keyhole(proposal.wording or quote)
    else:
        quote = page.quote(numbered.whole_list_around(page, indexes))
        text = quote
        if proposal.wording and not same_words(proposal.wording, quote):
            return Fault.exact_words
        if len(page.pieces_in(quote)) != _span(page, quote):
            return Fault.exact_words
    text = text.strip()
    return DraftedLine(
        text=text,
        topic=proposal.topic,
        action_level=group_for(text, proposal.action_level),
        source=page.source,
        quote=quote,
    )


def _span(page: Page, quote: str) -> int:
    """How many pieces there are from the first quoted one to the last."""
    quoted = page.pieces_in(quote)
    return quoted[-1].index - quoted[0].index + 1 if quoted else 0


def _fault_of(line: DraftedLine) -> Optional[Fault]:
    statement = Statement(
        text=line.text,
        topic=line.topic,
        action_level=line.action_level,
        origin=line.origin,
        source=to_row(line.source),
        quote=line.quote,
    )
    alone = GuideVersion(statements=[statement], drafting={})
    return fault_in(Line(statement), CheckedGuide(alone, packet=None, today=date.today()))


_TOPICS = list(Topic)


def _reading_order(line: DraftedLine) -> tuple[int, int]:
    """What sends for help first, then by topic. The rest stays in order: fixed lines first."""
    return -URGENCY[line.action_level], _TOPICS.index(line.topic)


def _unused(page: Page, lines: list[DraftedLine]) -> UnusedPieces:
    said = [piece for piece in page.pieces if _is_quoted_and_said(piece, page, lines)]
    used = {index for piece in said for index in (piece.index, *piece.context)}
    return UnusedPieces(
        page.source, tuple(piece.text for piece in page.pieces if piece.index not in used)
    )


def _is_quoted_and_said(piece: Piece, page: Page, lines: list[DraftedLine]) -> bool:
    """A model can quote two passages for a line and say only one of them."""
    quoting = [
        line.text
        for line in lines
        if line.source is page.source and piece in page.pieces_in(line.quote)
    ]
    if quoting and is_a_sign(piece, page):
        asking_for_help = [line.text for line in lines if URGENCY[line.action_level]]
        return not unsaid_of(piece, page, asking_for_help)
    return any(share_of_words(piece.text, text) >= _SAYS_SOME_OF_IT for text in quoting)
