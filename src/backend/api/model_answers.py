"""Ask the model for something, and say in plain words why there is no answer."""

from __future__ import annotations

import logging
from typing import Callable, TypeVar

import openai
from fastapi import HTTPException

from core.llm_client import RefusedError, RequestTooLongError, UnusableReplyError

logger = logging.getLogger(__name__)
Answer = TypeVar("Answer")

# The first match counts, so a kind of error comes before the kinds it belongs to.
_FAILURES: tuple[tuple[type[Exception], int, str], ...] = (
    (RequestTooLongError, 422, "This guide is too long for the AI in this public demo."),
    (RefusedError, 502, "The AI model refused to do this."),
    (UnusableReplyError, 502, "The AI model’s answer was empty, cut off or not usable."),
    (openai.APITimeoutError, 504, "The AI model took too long, so we stopped."),
    (openai.APIConnectionError, 503, "The app couldn’t reach the AI model."),
    (openai.RateLimitError, 503, "The AI service is busy, or the account is out of credit."),
    (openai.AuthenticationError, 503, "The AI service didn’t accept the app’s key."),
    (openai.PermissionDeniedError, 503, "The AI service didn’t accept the app’s key."),
    (openai.OpenAIError, 502, "The AI service had a problem."),
)


def answer_from_the_model(task: str, ask: Callable[[], Answer]) -> Answer:
    try:
        return ask()
    except (UnusableReplyError, openai.OpenAIError) as error:
        logger.warning("The model did not %s: %s", task, type(error).__name__)
        status_code, reason = next(
            (status_code, reason)
            for kind, status_code, reason in _FAILURES
            if isinstance(error, kind)
        )
        # Not chained: an error can quote the request.
        raise HTTPException(status_code=status_code, detail=reason) from None
