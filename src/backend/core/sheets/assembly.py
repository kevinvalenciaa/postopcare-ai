"""Build the lines from the pieces, with the sheet's own words in the sheet's order.

The model's answer decides which sentences form one line. It can't take an introduction away
from its list item, or put one where the layout rules it out. Where the two disagree on where
a list ends, the list stays in one line, as it is on the sheet: that can't say anything the
sheet doesn't.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import groupby
from typing import Iterable, Iterator, NamedTuple, Optional

from core.action_words import action_level_of
from core.cases import names_a_case
from core.cut_donts import stops_in_a_dont
from core.guide_days import Days, days_in
from core.list_headings import is_a_shouted_ban
from core.own_conditions import option_opening
from core.rows_below import may_belong_below
from core.sheets.pieces import Certainty, Introduction, Kind, Piece
from core.sheets.reply import SortedLine, SortReply
from core.sheets.wording import (
    ends_sentence,
    is_a_ban,
    joined,
    needs_its_heading,
    only_gives_a_time,
    only_names_a_subject,
    points_back,
    reads_like_advice,
)
from core.symptoms import only_names_a_symptom
from db.models import ActionLevel, Option, Topic


@dataclass(frozen=True)
class SheetLine:
    text: str
    topic: Topic
    action_level: ActionLevel
    option: Optional[Option] = None  # set when the line is for some patients only

    @property
    def days(self) -> Days:
        return days_in(self.text, self.topic)


@dataclass(frozen=True)
class SortedSheet:
    lines: tuple[SheetLine, ...]
    left_out: tuple[str, ...]


def assemble(pieces: list[Piece], reply: SortReply) -> SortedSheet:
    sheet = _Sheet(pieces, reply)
    parts = _without_overlaps([sheet.part_from(group) for group in sheet.groups()])
    parts += sheet.headings_the_model_calls_lines(besides=parts)
    parts.sort(key=lambda part: part.body[0])
    used = {number for part in parts for number in (*part.introductions, *part.body)}
    return SortedSheet(
        lines=tuple(map(sheet.line_from, parts)),
        left_out=tuple(piece.text for piece in pieces if piece.number not in used),
    )


class _Part(NamedTuple):
    """The pieces of one line, by number."""

    introductions: tuple[int, ...]
    body: tuple[int, ...]
    is_kept_whole: bool = False  # a list with an unclear end, from its introduction on


class _Sheet:
    def __init__(self, pieces: list[Piece], reply: SortReply) -> None:
        self._pieces = {piece.number: piece for piece in pieces}
        self._claims: dict[int, SortedLine] = {}
        for line in reply.lines:
            for number in line.pieces:
                self._claims.setdefault(number, line)
        self._not_wanted = set(reply.left_out) - self._claims.keys()

    def groups(self) -> Iterator[list[Piece]]:
        """The pieces of each line, without what introduces them."""
        group: list[Piece] = []
        for piece in self._pieces.values():
            if self._stays_out(piece):
                continue
            is_text = piece.kind is Kind.text
            if group and not (is_text and self._go_together(group[-1], piece)):
                yield group
                group = []
            if is_text:
                group.append(piece)
        if group:
            yield group

    def _stays_out(self, piece: Piece) -> bool:
        if piece.kind is Kind.page_furniture:
            return True
        if piece.kind is not Kind.text:
            return False
        if not any(map(str.isalnum, piece.text)):
            return True
        is_in_a_list = any(
            introduction.certainty is not Certainty.unlikely
            and not only_gives_a_time(self._text(introduction.number))
            for introduction in piece.introductions
        )
        needs_a_look = "\n" in piece.text or stops_in_a_dont(piece.text)
        is_a_symptom = only_names_a_symptom(piece.text)
        only_names_it = only_names_a_subject(piece.text) and not (is_a_symptom and piece.is_item)
        is_advice = (reads_like_advice(piece.text) or is_a_symptom) and not only_names_it
        has_to_stay = is_in_a_list or needs_a_look or is_advice
        return piece.number in self._not_wanted and not has_to_stay

    def _go_together(self, before: Piece, piece: Piece) -> bool:
        if piece.is_next_step or stops_in_a_dont(before.text):
            return True
        claim = self._claims.get(piece.number)
        is_one_line = claim is not None and claim is self._claims.get(before.number)
        is_in_a_list = any(
            (before.is_item, piece.is_item, before.introductions, piece.introductions)
        )
        if piece.block == before.block:
            return is_one_line
        return is_one_line and not is_in_a_list and may_belong_below(before.text, piece.text)

    def part_from(self, group: list[Piece]) -> _Part:
        first, last = group[0], group[-1]
        list_before = next(filter(None, (piece.list_before for piece in group)), None)
        if list_before:
            return self._list_kept_whole(list_before, last.number)
        claimed = self._claimed_with(group)
        applied = []
        for introduction in first.introductions:
            if introduction.number not in claimed and self._only_ends_a_ban(introduction, claimed):
                continue
            match self._verdict(introduction, introduction.number in claimed):
                case Certainty.sure:
                    applied.append(introduction.number)
                case Certainty.likely | Certainty.unclear:
                    return self._list_kept_whole(introduction.number, last.number)
        if first.heading and (first.heading in claimed or self._lacks_a_heading(group, applied)):
            applied.append(first.heading)
        return _Part(tuple(sorted(applied)), tuple(piece.number for piece in group))

    def _claimed_with(self, group: list[Piece]) -> set[int]:
        """The headings and introductions that the model puts in the same line."""
        claims = (self._claims.get(piece.number) for piece in group)
        return {number for claim in claims if claim for number in claim.pieces}

    def _only_ends_a_ban(self, introduction: Introduction, claimed: set[int]) -> bool:
        """Whether "Weeks 1 to 6" may be above "Do not:". Without it, the don't lasts longer."""
        is_in_doubt = introduction.certainty is Certainty.likely
        is_a_time = only_gives_a_time(self._text(introduction.number))
        return is_in_doubt and is_a_time and any(is_a_ban(self._text(n)) for n in claimed)

    def _verdict(self, introduction: Introduction, is_claimed: bool) -> Certainty:
        """Sure if the layout and the model agree, and only likely if they don't."""
        match introduction.certainty:
            case Certainty.likely if is_claimed:
                return Certainty.sure
            case Certainty.unlikely if is_claimed:
                if names_a_case(self._text(introduction.number)):
                    return Certainty.unlikely  # the clinician says whom it is for, not the model
                is_harmless = only_gives_a_time(self._text(introduction.number))
                return Certainty.sure if is_harmless else Certainty.likely
            case certainty:
                return certainty

    def _lacks_a_heading(self, group: list[Piece], introductions: list[int]) -> bool:
        text = self._run(piece.number for piece in group)
        return points_back(text) if introductions else needs_its_heading(text)

    def _list_kept_whole(self, first: int, last: int) -> _Part:
        opening = self._pieces[first]
        rows = [self._pieces[number] for number in range(first + 1, last + 1)]
        body = [opening, *(row for row in rows if _may_be_in_its_list(opening, row))]
        return _Part(
            introductions=tuple(
                each.number for each in opening.introductions if each.certainty is Certainty.sure
            ),
            body=tuple(piece.number for piece in body if not self._stays_out(piece)),
            is_kept_whole=True,
        )

    def headings_the_model_calls_lines(self, besides: list[_Part]) -> list[_Part]:
        """ "Clear Liquids Only" is set like a heading, and it may be advice."""
        used = {number for part in besides for number in (*part.introductions, *part.body)}
        return [
            _Part((), (number,))
            for number, claim in self._claims.items()
            if number in self._pieces
            and self._pieces[number].kind is Kind.heading
            and number not in used
            and claim.pieces == [number]
        ]

    def line_from(self, part: _Part) -> SheetLine:
        text = self._run(part.body)
        for number in reversed(part.introductions):
            text = joined(self._text(number), text)
        claims = filter(None, map(self._claims.get, part.body))
        claim = next(claims, None)
        return SheetLine(
            text=text,
            topic=claim.topic if claim else Topic.other,
            action_level=action_level_of(text, claim.action_level if claim else None),
            option=option_opening(text) if self._is_laid_out(part) else None,
        )

    def _is_laid_out(self, part: _Part) -> bool:
        """Whether the sheet itself puts the line below its introductions.

        If only the model says that "Walk every day" is below "If you have a drain:", the line
        stays for everyone.
        """
        introductions = self._pieces[part.body[0]].introductions
        sure = {each.number for each in introductions if each.certainty is Certainty.sure}
        return sure.issuperset(part.introductions)

    def _run(self, numbers: Iterable[int]) -> str:
        """The words of pieces that follow each other, row by row as they are on the sheet."""
        blocks = groupby(numbers, key=lambda number: self._pieces[number].block)
        rows = [" ".join(map(self._text, block)) for _, block in blocks]
        text = rows[0]
        for row in rows[1:]:
            goes_on = ends_sentence(text) and not is_a_shouted_ban(text)
            text += (" " if goes_on else "\n") + row
        return text

    def _text(self, number: int) -> str:
        return self._pieces[number].text


def _may_be_in_its_list(opening: Piece, row: Piece) -> bool:
    """Any other heading stays in, for the rows below it have no other line that could hold it."""
    return row.kind is not Kind.text or may_belong_below(opening.text, row.text)


def _without_overlaps(parts: list[_Part]) -> list[_Part]:
    """Without the lines that a list kept whole already holds, or that only introduce others."""
    whole: list[_Part] = []
    for part in parts:
        if not part.is_kept_whole:
            continue
        if whole and part.body[0] <= whole[-1].body[-1]:
            whole[-1] = min(whole[-1], part, key=lambda each: each.body[0])._replace(
                body=tuple(sorted({*whole[-1].body, *part.body}))
            )
        else:
            whole.append(part)
    taken = {number for part in whole for number in part.body}
    taken.update(number for part in parts for number in part.introductions)
    return whole + [
        part for part in parts if not part.is_kept_whole and not taken.issuperset(part.body)
    ]
