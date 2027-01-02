"""The only place that talks to OpenAI, for core/sheets/, core/drafting/ and core/ai_check/."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletion

from core.public_demo import demo_rules

load_dotenv()
logger = logging.getLogger(__name__)

# Covers the model's hidden reasoning as well as its reply. A tighter limit can be
# used up by reasoning alone, which leaves an empty or cut-off reply. OpenAI
# recommends at least 25,000: https://developers.openai.com/api/docs/guides/reasoning
MAX_COMPLETION_TOKENS = 25_000

# Don't lower this to save time. On our test sheets, "low" kept every reason to get help and every
# don't, in less than half the time of the model's default. "none" lost warnings. For drafts,
# "medium" was no more faithful to the sources, and took more than three times as long.
REASONING_EFFORT = "low"


class UnusableReplyError(Exception):
    """The model's reply was a refusal, empty or unfinished."""


class RefusedError(UnusableReplyError):
    """The model declined to answer. Its reason isn't kept, because it can quote the request."""


class RequestTooLongError(UnusableReplyError):
    """The public demo didn't send the request, because it could cost too much."""


@dataclass(frozen=True)
class ModelReply:
    text: str
    model: str  # The model that answered, which can be a dated version of the one requested.
    tokens_in: int = 0
    tokens_out: int = 0


def has_api_key() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


@lru_cache(maxsize=1)
def _client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY not set. Copy src/backend/.env.example to .env and fill it in."
        )
    return OpenAI(api_key=api_key)


def _model_to_ask(default: str) -> str:
    """OPENAI_MODEL for every task, or the task's own default when it is blank."""
    return os.getenv("OPENAI_MODEL") or default


def generate_json(
    prompt: str,
    system: str,
    schema_name: str,
    schema: dict[str, Any],
    timeout_seconds: float,
    default_model: str,
) -> ModelReply:
    """Generate a reply that follows a JSON schema, in one attempt.

    OpenAI is asked not to keep the request or the reply.

    Raises:
        UnusableReplyError: The reply was a refusal, empty or unfinished.
        RequestTooLongError: The public demo sends nothing this long.
        openai.OpenAIError: The request failed or took too long.
    """
    _refuse_if_too_long(system + prompt)
    client = _client().with_options(timeout=timeout_seconds, max_retries=0)
    completion = client.chat.completions.create(
        model=_model_to_ask(default_model),
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": schema_name, "strict": True, "schema": schema},
        },
        max_completion_tokens=MAX_COMPLETION_TOKENS,
        reasoning_effort=REASONING_EFFORT,
        store=False,
    )
    return _reply_from(completion)


def _refuse_if_too_long(text: str) -> None:
    rules = demo_rules()
    if rules and len(text.encode(errors="surrogatepass")) > rules.longest_request_bytes:
        raise RequestTooLongError("The request is too long for the public demo.")


def _reply_from(completion: ChatCompletion) -> ModelReply:
    usage = completion.usage
    tokens_in, tokens_out = (usage.prompt_tokens, usage.completion_tokens) if usage else (0, 0)
    logger.info(
        "model=%s tokens_in=%d tokens_out=%d", completion.model, tokens_in, tokens_out
    )
    return ModelReply(_finished_text(completion), completion.model, tokens_in, tokens_out)


def _finished_text(completion: ChatCompletion) -> str:
    """Return the reply's text, or raise if it is a refusal, empty or unfinished."""
    choice = completion.choices[0]
    if choice.message.refusal:
        raise RefusedError(f"{completion.model} refused to answer.")
    if choice.finish_reason != "stop":
        raise UnusableReplyError(
            f"{completion.model} did not finish its reply (finish_reason: {choice.finish_reason})."
        )
    text = choice.message.content or ""
    if not text.strip():
        raise UnusableReplyError(f"{completion.model} returned an empty reply.")
    return text
