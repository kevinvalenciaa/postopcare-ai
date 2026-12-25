"""A local stand-in for the OpenAI API, so tests need no key and cost nothing.

It answers OpenAI's HTTP requests instead of patching our own functions, so
tests keep working when the code that calls the model is rewritten.
"""

import socket
from contextlib import contextmanager
from threading import Thread
from typing import Iterator

import uvicorn
from fastapi import FastAPI

# e2e/handout.spec.ts looks for this text too.
FAKE_REPLY = "This is a test reply from the fake model."
EMBEDDING_SIZE = 1536

app = FastAPI()


@app.post("/v1/chat/completions")
def create_chat_completion(request: dict) -> dict:
    return {
        "id": "chatcmpl-fake",
        "object": "chat.completion",
        "created": 0,
        "model": request["model"],
        "choices": [
            {
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": FAKE_REPLY},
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
