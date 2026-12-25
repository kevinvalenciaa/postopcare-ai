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
from threading import Thread
from typing import Iterator

import uvicorn
from fastapi import FastAPI, HTTPException

FAKE_REPLY = "This is a test reply from the fake model."
EMBEDDING_SIZE = 1536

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
    """Gives the queued replies in order. After that it sorts a sheet, or says FAKE_REPLY."""

    def __init__(self) -> None:
        self.requests: list[dict] = []
        self._queued_replies: deque[Reply] = deque()

    def queue(self, *replies: Reply) -> None:
        self._queued_replies.extend(replies)

    def answer(self, request: dict) -> Reply:
        self.requests.append(request)
        if self._queued_replies:
            return self._queued_replies.popleft()
        if "response_format" in request:
            return Reply(content=json.dumps(_sorted_by_layout(request["messages"][-1]["content"])))
        return Reply()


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


@app.post("/v1/embeddings")
def create_embedding(request: dict) -> dict:
    return {
        "object": "list",
        "model": request["model"],
        "data": [{"object": "embedding", "index": 0, "embedding": [1.0] * EMBEDDING_SIZE}],
        "usage": {"prompt_tokens": 1, "total_tokens": 1},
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
