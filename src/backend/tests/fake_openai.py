"""A local stand-in for the OpenAI API, so tests need no key and cost nothing.

It answers OpenAI's HTTP requests instead of patching our own functions, so
tests keep working when the code that calls the model is rewritten.
"""

import socket
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass
from threading import Thread
from typing import Iterator

import uvicorn
from fastapi import FastAPI

# e2e/handout.spec.ts looks for this text too.
FAKE_REPLY = "This is a test reply from the fake model."
EMBEDDING_SIZE = 1536

# Differs from any requested name, as when OpenAI answers with a dated version.
ANSWERING_MODEL = "fake-model-2026-01-01"


@dataclass(frozen=True)
class Reply:
    content: str | None = FAKE_REPLY
    finish_reason: str = "stop"
    model: str = ANSWERING_MODEL


EMPTY_REPLY = Reply(content="")
CUT_OFF_REPLY = Reply(content="Call your surgeon if", finish_reason="length")


class FakeModel:
    """Gives the queued replies in order, then FAKE_REPLY for every later request."""

    def __init__(self) -> None:
        self.requests: list[dict] = []
        self._queued_replies: deque[Reply] = deque()

    def queue(self, *replies: Reply) -> None:
        self._queued_replies.extend(replies)

    def answer(self, request: dict) -> Reply:
        self.requests.append(request)
        return self._queued_replies.popleft() if self._queued_replies else Reply()


model = FakeModel()
app = FastAPI()


@app.post("/v1/chat/completions")
def create_chat_completion(request: dict) -> dict:
    reply = model.answer(request)
    return {
        "id": "chatcmpl-fake",
        "object": "chat.completion",
        "created": 0,
        "model": reply.model,
        "choices": [
            {
                "index": 0,
                "finish_reason": reply.finish_reason,
                "message": {"role": "assistant", "content": reply.content},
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
