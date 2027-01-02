"""Write curly quotes as straight ones, since a sheet can have both."""

from __future__ import annotations

_STRAIGHT = {ord("’"): "'", ord("‘"): "'", ord("“"): '"', ord("”"): '"'}


def straight_quotes(text: str) -> str:
    return text.translate(_STRAIGHT)
