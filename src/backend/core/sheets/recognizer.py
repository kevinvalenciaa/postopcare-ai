"""Ask the model whether a pasted text is a recovery sheet at all, before it is sorted.

This is a request of its own, so that the sorter is asked for nothing but sorting.
"""

from __future__ import annotations

import logging
from enum import StrEnum, auto
from pathlib import Path

import openai
from pydantic import BaseModel, ConfigDict, ValidationError

from core.llm_client import ModelReply, UnusableReplyError, generate_json

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gpt-6-luna"
TIMEOUT_SECONDS = 10  # most answers take 1 to 2 seconds

_PROMPT = (Path(__file__).parents[2] / "prompts" / "recognize_sheet.txt").read_text(
    encoding="utf-8"
)


class TextKind(StrEnum):
    recovery_sheet = auto()
    something_else = auto()
    unclear = auto()


class RecognizedText(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: TextKind


def is_surely_something_else(text: str) -> bool:
    """False without a usable answer, because this check must never keep a sheet out."""
    try:
        return recognize(text) is TextKind.something_else
    except (UnusableReplyError, openai.OpenAIError) as error:
        # Only the kind of error, because its text can quote the request.
        logger.warning("The model did not recognize a text: %s", type(error).__name__)
        return False


def recognize(text: str) -> TextKind:
    """
    Raises:
        UnusableReplyError: The model refused, or its answer was empty, cut off or not usable.
        openai.OpenAIError: The request failed or took too long.
    """
    return kind_in(ask_what_it_is(text))


def ask_what_it_is(text: str) -> ModelReply:
    return generate_json(
        prompt=text,
        system=_PROMPT,
        schema_name="recognized_text",
        schema=RecognizedText.model_json_schema(),
        timeout_seconds=TIMEOUT_SECONDS,
        default_model=DEFAULT_MODEL,
    )


def kind_in(reply: ModelReply) -> TextKind:
    try:
        return RecognizedText.model_validate_json(reply.text).kind
    except ValidationError:
        # Not chained: the error quotes the answer, and it would end up in a log.
        raise UnusableReplyError("The model's answer did not have the right form.") from None
