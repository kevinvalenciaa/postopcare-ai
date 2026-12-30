"""Ask the model which lines a guide needs, and which pieces of the pages each one stands on."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from pydantic import ValidationError

from core.drafting.assembly import (
    FIRST_EXACT_NUMBER,
    Draft,
    NumberedPages,
    Proposal,
    assemble,
)
from core.drafting.fixed_lines import FIXED_LINES
from core.drafting.pieces import Page
from core.drafting.reply import DraftReply
from core.licences import Licence
from core.llm_client import UnusableReplyError, generate_json
from ingestion.source_importer import Packet, PacketSource, SurgeryPacket

# Its lines say something else than their passage less often than those of the sorter's model.
# It also misses fewer warning signs. It costs nine times as much, but a surgery is drafted once.
DEFAULT_MODEL = "gpt-6.1-terra"
TIMEOUT_SECONDS = 120

_PROMPT = (Path(__file__).parents[2] / "prompts" / "draft_guide.txt").read_text(encoding="utf-8")
_SCHEMA = DraftReply.model_json_schema()
_FINGERPRINT = hashlib.sha256((_PROMPT + json.dumps(_SCHEMA)).encode()).hexdigest()
PROMPT_VERSION = f"draft_guide@{_FINGERPRINT[:12]}"


_EXACT_WORDS = "word for word"
# Said again after the pages, where a small model is least likely to forget it.
_REMINDER = (
    f"For pieces numbered {FIRST_EXACT_NUMBER} and up, the wording is null. "
    "For all others, you write it."
)


@dataclass(frozen=True)
class DraftResult:
    draft: Draft
    model_version: str
    prompt_version: str


def draft_guide(packet: SurgeryPacket) -> DraftResult:
    """Draft a guide from a surgery's pages with one request to the model.

    Raises:
        UnusableReplyError: The model refused, or its answer was empty, cut off or not usable.
        openai.OpenAIError: The request failed or took too long.
    """
    numbered = NumberedPages(pages_to_draft_from(packet))
    reply = generate_json(
        prompt=as_shown_to_the_model(packet.name, numbered),
        system=_PROMPT,
        schema_name="drafted_guide",
        schema=_SCHEMA,
        timeout_seconds=TIMEOUT_SECONDS,
        default_model=DEFAULT_MODEL,
    )
    draft = assemble(numbered, _read(reply.text))
    if not any(line.source for line in draft.lines):
        raise UnusableReplyError("The model's answer held no line that its passages support.")
    return DraftResult(draft, reply.model, PROMPT_VERSION)


def pages_to_draft_from(packet: Packet) -> list[PacketSource]:
    """The drug labels stay out: they are about medicines, which the model may not write about."""
    return [source for source in packet.sources if source.licence is not Licence.openfda]


def as_shown_to_the_model(surgery: str, numbered: NumberedPages) -> str:
    already_there = "\n".join(f"- {line.text}" for line in FIXED_LINES)
    pages = "\n\n".join(_page(page, numbered) for page in numbered.pages)
    return "\n\n".join(
        [
            f"The surgery that every reader of the guide had: {surgery}",
            f"Lines that are already in the guide:\n{already_there}",
            pages,
            _REMINDER,
        ]
    )


def _page(page: Page, numbered: NumberedPages) -> str:
    terms = "may be reworded" if page.may_be_reworded else _EXACT_WORDS
    return "\n".join([f"PAGE “{page.source.title}” ({terms})", *_rows(page, numbered)])


def _rows(page: Page, numbered: NumberedPages) -> Iterable[str]:
    for piece in page.pieces:
        if not numbered.is_shown(page, piece):
            continue
        if page.comes_only_with_its_list(piece):
            # With a number for each item, the model repeated one list in up to 8 of its 20 lines.
            yield f"- {piece.text}"
            continue
        notes = ["heading"] if piece.is_heading else []
        notes += [f"with {numbered.number_of(page, index)}" for index in piece.context]
        note = f" ({', '.join(notes)})" if notes else ""
        yield f"[{numbered.number_of(page, piece.index)}]{note} {piece.text}"


def _read(answer: str) -> list[Proposal]:
    try:
        reply = DraftReply.model_validate_json(answer)
    except ValidationError:
        # Not chained: the error quotes the answer, and it would end up in a log.
        raise UnusableReplyError("The model's answer did not have the right form.") from None
    return [
        Proposal(tuple(line.pieces), line.topic, line.action_level, line.wording)
        for line in reply.lines
    ]
