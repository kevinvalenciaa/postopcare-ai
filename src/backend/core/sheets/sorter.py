"""Ask the model which pieces of a sheet make up each line."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from core.llm_client import ModelReply, UnusableReplyError, generate_json
from core.sheets.assembly import SortedSheet, assemble
from core.sheets.pieces import Certainty, Kind, Piece, split_into_pieces
from core.sheets.reply import SortReply

DEFAULT_MODEL = "gpt-6-luna"
TIMEOUT_SECONDS = 120

_PROMPT = (Path(__file__).parents[2] / "prompts" / "sort_sheet.txt").read_text(encoding="utf-8")
_SCHEMA = SortReply.model_json_schema()
_FINGERPRINT = hashlib.sha256((_PROMPT + json.dumps(_SCHEMA)).encode()).hexdigest()
PROMPT_VERSION = f"sort_sheet@{_FINGERPRINT[:12]}"


@dataclass(frozen=True)
class SortResult:
    sheet: SortedSheet
    model_version: str
    prompt_version: str


def sort_sheet(text: str) -> SortResult:
    """Sort a sheet with one request to the model.

    Raises:
        UnusableReplyError: The model refused, or its answer was empty, cut off or not usable.
        openai.OpenAIError: The request failed or took too long.
    """
    pieces = split_into_pieces(text)
    return sorted_by(ask_to_sort(pieces), pieces)


def ask_to_sort(pieces: list[Piece]) -> ModelReply:
    return generate_json(
        prompt="\n".join(map(_numbered, _to_sort(pieces))),
        system=_PROMPT,
        schema_name="sorted_sheet",
        schema=_SCHEMA,
        timeout_seconds=TIMEOUT_SECONDS,
        default_model=DEFAULT_MODEL,
    )


def sorted_by(reply: ModelReply, pieces: list[Piece]) -> SortResult:
    answer = _read(reply.text, _to_sort(pieces))
    return SortResult(assemble(pieces, answer), reply.model, PROMPT_VERSION)


def _to_sort(pieces: list[Piece]) -> list[Piece]:
    return [piece for piece in pieces if piece.kind is not Kind.page_furniture]


def _numbered(piece: Piece) -> str:
    notes = []
    if piece.kind is Kind.introduction:
        notes.append("introduces a list")
    if piece.kind is Kind.heading:
        notes.append("heading")
    for introduction in piece.introductions:
        is_sure = introduction.certainty is Certainty.sure
        notes.append(f"{'under' if is_sure else 'maybe under'} {introduction.number}")
    note = f" ({', '.join(notes)})" if notes else ""
    text = " ".join(piece.text.split("\n"))  # a table kept whole has more rows
    return f"[{piece.number}]{note} {text}"


def _read(answer: str, pieces: list[Piece]) -> SortReply:
    try:
        reply = SortReply.model_validate_json(answer)
    except ValidationError:
        # Not chained: the error quotes the answer, and it would end up in a log.
        raise UnusableReplyError("The model's answer did not have the right form.") from None
    known = {piece.number for piece in pieces}
    if not any(known.intersection(line.pieces) for line in reply.lines):
        raise UnusableReplyError("The model's answer held no lines.")
    return reply
