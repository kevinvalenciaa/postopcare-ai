"""Hands a request on once all of it has arrived. Until then it keeps nobody else waiting."""

from __future__ import annotations

from fastapi import status
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

TOO_LARGE = "This is more text than the app can read. Make it shorter, then try again."


class _TooLarge(Exception):
    pass


class _VisitorLeft(Exception):
    pass


class WholeRequests:
    """Belongs in front of everything that only a few requests can have at once.

    A phone that loses its connection while it sends would otherwise keep its share for good.
    """

    def __init__(self, app: ASGIApp, most_bytes: int) -> None:
        self._app = app
        self._most_bytes = most_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        try:
            body = await self._whole_body(receive)
        except _VisitorLeft:
            return
        except _TooLarge:
            await _too_large()(scope, receive, send)
            return
        await self._app(scope, _in_one_piece(body, receive), send)

    async def _whole_body(self, receive: Receive) -> bytes:
        body = bytearray()
        has_more = True
        while has_more:
            message = await receive()
            if message["type"] == "http.disconnect":
                raise _VisitorLeft
            body += message.get("body", b"")
            if len(body) > self._most_bytes:
                raise _TooLarge
            has_more = message.get("more_body", False)
        return bytes(body)


def _in_one_piece(body: bytes, receive: Receive) -> Receive:
    """The whole request, and after it what the server still has to tell."""
    unread: list[Message] = [{"type": "http.request", "body": body, "more_body": False}]

    async def receive_next() -> Message:
        return unread.pop() if unread else await receive()

    return receive_next


def _too_large() -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
        content={"detail": TOO_LARGE},
        headers={"Connection": "close"},  # or the rest would still be sent
    )
