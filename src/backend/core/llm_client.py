"""POC-002: OpenAI client wrapper.

Single import surface for text generation and embeddings used by every
downstream module (vector_store, rag_pipeline, handout_generator,
citation_verifier).
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Optional

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletion

load_dotenv()
logger = logging.getLogger(__name__)

DEFAULT_TEXT_MODEL = "gpt-6-luna"

# Covers the model's hidden reasoning as well as its reply. A tighter limit can be
# used up by reasoning alone, which leaves an empty or cut-off reply. OpenAI
# recommends at least 25,000: https://developers.openai.com/api/docs/guides/reasoning
MAX_COMPLETION_TOKENS = 25_000


class UnusableReplyError(Exception):
    """The model's reply was a refusal, empty or unfinished.

    Extends Exception directly because callers catch ValueError and RuntimeError
    and carry on, which would save a handout with a section missing.
    """


class RefusedError(UnusableReplyError):
    """The model declined to answer. Its reason isn't kept, because it can quote the request."""


@dataclass(frozen=True)
class ModelReply:
    text: str
    model: str  # The model that answered, which can be a dated version of the one requested.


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


def text_model() -> str:
    """The model that writes text: OPENAI_MODEL, or the default when it is blank."""
    return os.getenv("OPENAI_MODEL") or DEFAULT_TEXT_MODEL


def generate_text(prompt: str, system: Optional[str] = None) -> ModelReply:
    """Generate a chat completion.

    Args:
        prompt: User message.
        system: Optional system message setting the model's role.

    Returns:
        The finished reply and the model that wrote it.

    Raises:
        UnusableReplyError: The reply was a refusal, empty or unfinished.
    """
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    completion = _client().chat.completions.create(
        model=text_model(),
        messages=messages,
        max_completion_tokens=MAX_COMPLETION_TOKENS,
    )
    return _reply_from(completion, caller="generate_text")


def generate_json(
    prompt: str, system: str, schema_name: str, schema: dict[str, Any], timeout_seconds: float
) -> ModelReply:
    """Generate a reply that follows a JSON schema, in one attempt.

    OpenAI is asked not to keep the request or the reply.

    Raises:
        UnusableReplyError: The reply was a refusal, empty or unfinished.
        openai.OpenAIError: The request failed or took too long.
    """
    client = _client().with_options(timeout=timeout_seconds, max_retries=0)
    completion = client.chat.completions.create(
        model=text_model(),
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": schema_name, "strict": True, "schema": schema},
        },
        max_completion_tokens=MAX_COMPLETION_TOKENS,
        store=False,
    )
    return _reply_from(completion, caller="generate_json")


def _reply_from(completion: ChatCompletion, caller: str) -> ModelReply:
    logger.info(
        "%s model=%s tokens_in=%d tokens_out=%d",
        caller,
        completion.model,
        completion.usage.prompt_tokens if completion.usage else -1,
        completion.usage.completion_tokens if completion.usage else -1,
    )
    return ModelReply(text=_finished_text(completion), model=completion.model)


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


def embed_text(text: str, model: str = "text-embedding-3-small") -> list[float]:
    """Embed a single string. 1536-dim by default (matches Pinecone index).

    Args:
        text: Input string. Must be non-empty.
        model: Embedding model. Default matches POC-005's Pinecone index.

    Returns:
        Float vector.
    """
    if not text or not text.strip():
        raise ValueError("embed_text requires a non-empty string")
    response = _client().embeddings.create(model=model, input=text)
    return response.data[0].embedding


def embed_batch(texts: list[str], model: str = "text-embedding-3-small") -> list[list[float]]:
    """Embed many strings in one call (cheaper than embed_text per item)."""
    cleaned = [t for t in texts if t and t.strip()]
    if not cleaned:
        return []
    response = _client().embeddings.create(model=model, input=cleaned)
    return [d.embedding for d in response.data]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(generate_text("Say 'hello' in one word.", system="You are terse.").text)
    vec = embed_text("knee replacement post-operative pain")
    print(f"embedding dim={len(vec)} first5={vec[:5]}")
