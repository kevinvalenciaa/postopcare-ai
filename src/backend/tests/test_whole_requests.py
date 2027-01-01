"""What the app gets to see of a request, and when."""

from __future__ import annotations

import asyncio
from typing import AsyncIterator

import httpx
from fastapi.testclient import TestClient
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import Message, Receive, Scope, Send

from api.main import MOST_BYTES_IN_A_REQUEST
from api.whole_requests import TOO_LARGE, WholeRequests

MOST_BYTES = 11


class Echo:
    """Answers with what it was sent, and keeps it."""

    def __init__(self) -> None:
        self.bodies: list[bytes] = []

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        body = await Request(scope, receive).body()
        self.bodies.append(body)
        await Response(body)(scope, receive, send)


class Sender:
    """Sends its text in pieces, and counts how many were taken."""

    def __init__(self, *pieces: bytes) -> None:
        self._pieces = pieces
        self.taken = 0

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for piece in self._pieces:
            self.taken += 1
            yield piece


def answer_to(sender: Sender, app: Echo) -> httpx.Response:
    async def scenario() -> httpx.Response:
        transport = httpx.ASGITransport(WholeRequests(app, MOST_BYTES))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.post("/", content=sender)

    return asyncio.run(scenario())


def test_the_app_gets_all_pieces_of_a_text():
    assert answer_to(Sender(b"Do not ", b"lift"), Echo()).content == b"Do not lift"


def test_a_text_that_is_too_large_never_reaches_the_app():
    app = Echo()

    answer = answer_to(Sender(b"Do not ", b"lift", b"!"), app)

    assert (answer.status_code, answer.json(), app.bodies) == (413, {"detail": TOO_LARGE}, [])


def test_nothing_more_is_read_once_a_text_is_too_large():
    sender = Sender(*[b"lift"] * 100)

    answer_to(sender, Echo())

    assert sender.taken == 3


def test_a_request_that_breaks_off_never_reaches_the_app():
    app = Echo()
    told: list[Message] = [
        {"type": "http.disconnect"},
        {"type": "http.request", "body": b"Do not ", "more_body": True},
    ]

    async def receive() -> Message:
        return told.pop()

    async def send(message: Message) -> None:
        raise AssertionError("nobody is there to read an answer")

    asyncio.run(WholeRequests(app, MOST_BYTES)({"type": "http"}, receive, send))

    assert app.bodies == []


def test_our_api_refuses_a_text_far_larger_than_any_guide(client: TestClient):
    answer = client.post("/api/guides", content=b" " * (MOST_BYTES_IN_A_REQUEST + 1))

    assert answer.status_code == 413
