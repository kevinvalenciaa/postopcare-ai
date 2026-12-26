"""The sheets in fixtures/sheets, each with the lines a careful reader would sort it into."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from core.sheets.assembly import SheetLine
from core.sheets.pieces import Piece, split_into_pieces
from core.sheets.reply import SortedLine, SortReply

_FOLDER = Path(__file__).parent / "fixtures" / "sheets"


@dataclass(frozen=True)
class SampleSheet:
    name: str
    surgery: str
    text: str
    lines: tuple[SheetLine, ...]
    left_out: tuple[str, ...]

    def __str__(self) -> str:
        return self.name


def _read(path: Path) -> SampleSheet:
    expected = json.loads(path.read_text())
    return SampleSheet(
        name=path.stem,
        surgery=expected["surgery"],
        text=path.with_suffix(".txt").read_text(),
        lines=tuple(SheetLine(**line) for line in expected["lines"]),
        left_out=tuple(expected["left_out"]),
    )


SHEETS = [_read(path) for path in sorted(_FOLDER.glob("*.json"))]


def careful_reply(sheet: SampleSheet) -> SortReply:
    """What a model that reads the sheet well would answer."""
    pieces = split_into_pieces(sheet.text)
    return SortReply(
        lines=[
            SortedLine(
                pieces=[piece.number for piece in _pieces_of(line, pieces)],
                topic=line.topic,
                action_level=line.action_level,
            )
            for line in sheet.lines
        ],
        left_out=[piece.number for piece in pieces if piece.text in sheet.left_out],
    )


def _pieces_of(line: SheetLine, pieces: list[Piece]) -> list[Piece]:
    """The pieces that make up a line, last one first, since an introduction can come back."""
    found: list[Piece] = []
    rest = _plain(line.text)
    for piece in reversed(pieces):
        words = _plain(piece.text)
        if rest.endswith(words):
            rest = rest.removesuffix(words)
            found.append(piece)
    assert not rest, f"no pieces make up {line.text!r}"
    return found[::-1]


def _plain(text: str) -> str:
    """Without spaces, and without the colon that a line gets after its introduction."""
    return "".join(text.split()).replace(":", "")
