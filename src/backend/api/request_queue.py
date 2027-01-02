"""Works on as many requests at once as there are database connections. The rest wait their turn."""

from __future__ import annotations

import asyncio
from typing import Container

from fastapi import status
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

TOO_BUSY = "Too many people are using the app right now. Wait a few seconds, then try again."
TRY_AGAIN_AFTER_SECONDS = 5


class RequestQueue:
    """Keeps requests from waiting for each other's connection until they fail.

    A request keeps its connection while it waits for a thread to go on in. Let in without a limit,
    others take every thread and wait there for a connection, so neither gets what it waits for.
    """

    def __init__(
        self,
        app: ASGIApp,
        at_once: int,
        longest_wait_seconds: float,
        never_waiting: Container[str] = (),
    ) -> None:
        """The addresses that never wait need no connection and no thread."""
        self._app = app
        self._never_waiting = never_waiting
        self._places = asyncio.Semaphore(at_once)
        self._longest_wait_seconds = longest_wait_seconds

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in self._never_waiting:
            await self._app(scope, receive, send)
        elif await self._gets_a_place():
            try:
                await self._app(scope, receive, send)
            finally:
                self._places.release()
        else:
            await _too_busy()(scope, receive, send)

    async def _gets_a_place(self) -> bool:
        try:
            async with asyncio.timeout(self._longest_wait_seconds):
                return await self._places.acquire()
        except TimeoutError:
            return False


def _too_busy() -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": TOO_BUSY},
        headers={"Retry-After": str(TRY_AGAIN_AFTER_SECONDS)},
    )
