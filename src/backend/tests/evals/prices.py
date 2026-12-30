"""What the answers of a model cost."""

from __future__ import annotations

from typing import Iterable, Optional

from core.llm_client import ModelReply

# Dollars per million tokens sent and received, read in December 2026. They change:
# https://developers.openai.com/api/docs/pricing
_PRICES = {
    "gpt-6-luna": (0.10, 0.50),
    "gpt-6.1-terra": (1.00, 5.00),
    "gpt-6.2-sol": (2.00, 10.00),
}


def dollars_for(model: str, replies: Iterable[ModelReply]) -> Optional[float]:
    """None for a model whose price isn't in the list."""
    price = _PRICES.get(model)
    if price is None:
        return None
    sent, received = price
    millionths = sum(reply.tokens_in * sent + reply.tokens_out * received for reply in replies)
    return millionths / 1_000_000
