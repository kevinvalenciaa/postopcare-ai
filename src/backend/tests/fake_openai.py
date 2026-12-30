"""A local stand-in for the OpenAI API, so tests need no key and cost nothing.

It answers OpenAI's HTTP requests instead of patching our own functions, so
tests keep working when the code that calls the model is rewritten.
"""

import json
import re
import socket
import time
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import Thread
from typing import Iterator

import uvicorn
from fastapi import FastAPI, HTTPException

from core.ai_check.checker import ANSWERS_PER_CHECK
from core.sheets.recognizer import TextKind
from tests import ai_checks, drafts

# The one text that isn't taken for a recovery sheet. e2e/clinic-sheet.spec.ts pastes it too.
SOUP_RECIPE = (Path(__file__).parent / "fixtures" / "soup_recipe.txt").read_text(encoding="utf-8")

FAKE_REPLY = "This is a test reply from the fake model."

# Differs from any requested name, as when OpenAI answers with a dated version.
ANSWERING_MODEL = "fake-model-2026-01-01"


@dataclass(frozen=True)
class Reply:
    content: str | None = FAKE_REPLY
    finish_reason: str = "stop"
    model: str = ANSWERING_MODEL
    refusal: str | None = None
    status_code: int = 200
    seconds: float = 0


EMPTY_REPLY = Reply(content="")
CUT_OFF_REPLY = Reply(content="Call your surgeon if", finish_reason="length")
REFUSAL = Reply(content=None, refusal="I can't help with that.")


class FakeModel:
    """Gives the queued replies in order. After that it does what the request asks for."""

    def __init__(self) -> None:
        self.requests: list[dict] = []
        self._queued_replies: deque[Reply] = deque()
        self._queued_checks: deque[Reply] = deque()
        self._queued_text_kinds: deque[Reply] = deque()

    @property
    def tasks(self) -> list[str]:
        """What each request asked for, by the name of its schema."""
        return list(map(_task_of, self.requests))

    def queue(self, *replies: Reply) -> None:
        self._queued_replies.extend(replies)

    def queue_text_kind(self, reply: Reply) -> None:
        """For the question whether a text is a recovery sheet, which comes before the others."""
        self._queued_text_kinds.append(reply)

    def queue_checks(self, *replies: Reply) -> None:
        """One reply for each check of a guide, given to all of its requests."""
        for reply in replies:
            self.queue_answers_to_a_check(*[reply] * ANSWERS_PER_CHECK)

    def queue_answers_to_a_check(self, *replies: Reply) -> None:
        """One reply for each request of a check."""
        self._queued_checks.extend(replies)

    def answer(self, request: dict) -> Reply:
        self.requests.append(request)
        task = _task_of(request)
        sent = request["messages"][-1]["content"]
        if task == "recognized_text":
            queued = self._queued_text_kinds
            return queued.popleft() if queued else Reply(content=_recognized(sent))
        if task == "checked_guide" and self._queued_checks:
            return self._queued_checks.popleft()
        if self._queued_replies:
            return self._queued_replies.popleft()
        match task:
            case "drafted_guide":
                return Reply(content=drafts.answer_about(sent))
            case "checked_guide" if ai_checks.MAKES_IT_FAIL in sent:
                return Reply(status_code=500)
            case "checked_guide":
                return Reply(content=ai_checks.answer_about(sent))
        return Reply(content=json.dumps(_sorted_by_layout(sent)))


def _task_of(request: dict) -> str:
    return request["response_format"]["json_schema"]["name"]


def _recognized(text: str) -> str:
    is_soup = text.strip() == SOUP_RECIPE.strip()
    return json.dumps({"kind": TextKind.something_else if is_soup else TextKind.recovery_sheet})


_NUMBERED_PIECE = re.compile(
    r"\[(?P<number>\d+)\](?: \((?P<notes>[^)]*(?:list|heading|under)[^)]*)\))? "
)


def _sorted_by_layout(numbered_sheet: str) -> dict:
    """Every piece in its own line, with the introductions that the layout gives it."""
    lines, left_out = [], []
    for piece in filter(None, map(_NUMBERED_PIECE.match, numbered_sheet.split("\n"))):
        number, notes = int(piece["number"]), piece["notes"] or ""
        if "heading" in notes:
            left_out.append(number)
        elif "introduces" not in notes:
            introductions = [int(under) for under in re.findall(r"under (\d+)", notes)]
            lines.append(
                {"pieces": [*introductions, number], "topic": "other", "action_level": "none"}
            )
    return {"lines": lines, "left_out": left_out}


model = FakeModel()
app = FastAPI()


@app.post("/v1/chat/completions")
def create_chat_completion(request: dict) -> dict:
    reply = model.answer(request)
    time.sleep(reply.seconds)
    if reply.status_code != 200:
        raise HTTPException(reply.status_code, detail="Fake error")
    return {
        "id": "chatcmpl-fake",
        "object": "chat.completion",
        "created": 0,
        "model": reply.model,
        "choices": [
            {
                "index": 0,
                "finish_reason": reply.finish_reason,
                "message": {
                    "role": "assistant",
                    "content": reply.content,
                    "refusal": reply.refusal,
                },
            }
        ],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    }


@contextmanager
def running_fake_openai() -> Iterator[str]:
    """Serve the fake on a free port and yield its base URL."""
    listener = socket.create_server(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}/v1"
    finally:
        server.should_exit = True
        thread.join()
