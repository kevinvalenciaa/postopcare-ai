"""What happens when more people need the app at the same moment than it can work for at once."""

from __future__ import annotations

import asyncio
from collections import Counter
from contextlib import suppress
from typing import AsyncIterator, Callable

import httpx
import pytest
from fastapi.testclient import TestClient
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from api.request_queue import TOO_BUSY, RequestQueue

PLACES = 2
NO_TIME = 0
LONG_ENOUGH_SECONDS = 5
# Without a queue, that is enough for 40 threads and the usual 15 connections to block each other.
MANY = 60
OUR_PAGES = "http://localhost:3000"
NEEDS_A_PLACE = "/api/surgeries"
TAKES_A_TEXT = "/api/guides"


class SlowApp:
    """Answers when it is told to, and counts how many it works for."""

    def __init__(self) -> None:
        self.working_for = 0
        self.may_answer = asyncio.Event()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        self.working_for += 1
        try:
            await self.may_answer.wait()
            await PlainTextResponse("done")(scope, receive, send)
        finally:
            self.working_for -= 1


class BrokenApp:
    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        raise RuntimeError("broken")


def visitor(app: ASGIApp) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test")


async def until_everyone_has_come() -> None:
    for _ in range(50):
        await asyncio.sleep(0)


def test_works_for_no_more_than_there_are_places():
    async def scenario() -> int:
        app = SlowApp()
        async with visitor(RequestQueue(app, PLACES, LONG_ENOUGH_SECONDS)) as client:
            visits = [asyncio.create_task(client.get("/")) for _ in range(PLACES + 1)]
            await until_everyone_has_come()
            working_for = app.working_for
            app.may_answer.set()
            await asyncio.gather(*visits)
        return working_for

    assert asyncio.run(scenario()) == PLACES


def test_the_next_in_line_gets_the_first_free_place():
    async def scenario() -> list[int]:
        app = SlowApp()
        async with visitor(RequestQueue(app, PLACES, LONG_ENOUGH_SECONDS)) as client:
            visits = [asyncio.create_task(client.get("/")) for _ in range(PLACES + 1)]
            await until_everyone_has_come()
            app.may_answer.set()
            return [answer.status_code for answer in await asyncio.gather(*visits)]

    assert asyncio.run(scenario()) == [200] * (PLACES + 1)


def test_whoever_waits_too_long_is_asked_to_try_again():
    async def scenario() -> httpx.Response:
        async with visitor(RequestQueue(SlowApp(), NO_TIME, NO_TIME)) as client:
            return await client.get("/")

    answer = asyncio.run(scenario())
    assert (answer.status_code, answer.json()) == (503, {"detail": TOO_BUSY})


def test_an_error_gives_the_place_back():
    async def scenario() -> None:
        async with visitor(RequestQueue(BrokenApp(), 1, NO_TIME)) as client:
            with suppress(RuntimeError):
                await client.get("/")
            await client.get("/")

    with pytest.raises(RuntimeError, match="broken"):
        asyncio.run(scenario())


@pytest.fixture
def app_with_places(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> Callable[[int], ASGIApp]:
    """The whole app, where nobody waits for a place."""

    def with_places(at_once: int) -> ASGIApp:
        [queue] = [each for each in client.app.user_middleware if each.cls is RequestQueue]
        monkeypatch.setitem(queue.kwargs, "at_once", at_once)
        monkeypatch.setitem(queue.kwargs, "longest_wait_seconds", NO_TIME)
        return client.app.build_middleware_stack()

    return with_places


def test_our_pages_can_read_that_the_queue_is_full(app_with_places: Callable[[int], ASGIApp]):
    """A browser hides an answer from a page unless the answer names the page's address."""
    full = TestClient(app_with_places(0))

    answer = full.get(NEEDS_A_PLACE, headers={"Origin": OUR_PAGES})

    assert answer.status_code == 503
    assert answer.headers["Access-Control-Allow-Origin"] == OUR_PAGES


def test_a_full_queue_is_no_reason_to_call_the_app_unhealthy(
    app_with_places: Callable[[int], ASGIApp],
):
    full = TestClient(app_with_places(0))

    assert full.get("/api/health").status_code == 200


def test_whoever_is_still_sending_takes_no_place(app_with_places: Callable[[int], ASGIApp]):
    async def never_ends() -> AsyncIterator[bytes]:
        yield b"{"
        await asyncio.Event().wait()

    async def scenario() -> int:
        async with visitor(app_with_places(1)) as client:
            sending = asyncio.create_task(client.post(TAKES_A_TEXT, content=never_ends()))
            await until_everyone_has_come()
            answer = await client.get(NEEDS_A_PLACE)
            sending.cancel()
        return answer.status_code

    assert asyncio.run(scenario()) == 200


def test_every_patient_gets_their_guide_when_many_open_one_at_the_same_moment(client: TestClient):
    async def scenario() -> Counter[int]:
        async with visitor(client.app.build_middleware_stack()) as patients:
            visits = (patients.get("/api/patient-guides/knee-demo") for _ in range(MANY))
            return Counter(answer.status_code for answer in await asyncio.gather(*visits))

    assert asyncio.run(scenario()) == {200: MANY}
