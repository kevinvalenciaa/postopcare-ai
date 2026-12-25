"""The real API wired to a fake model and a throwaway database.

Backend tests use `offline_app()`. Browser tests run this file as a server:
    python -m tests.offline_app
"""

import os
from contextlib import contextmanager
from tempfile import TemporaryDirectory
from typing import Iterator

import uvicorn
from fastapi import FastAPI

from tests.fake_openai import running_fake_openai


@contextmanager
def offline_app() -> Iterator[FastAPI]:
    with running_fake_openai() as model_url, TemporaryDirectory() as folder:
        # Set every value, even the empty one: a variable left unset would be
        # filled from a developer's .env, which may hold real keys.
        os.environ.update(
            OPENAI_BASE_URL=model_url,
            OPENAI_API_KEY="fake-key",
            OPENAI_MODEL="",
            PINECONE_API_KEY="",
            DATABASE_URL=f"sqlite:///{folder}/test.db",
            PUBLIC_BASE_URL="http://localhost:3000",
        )
        # Imported here because the app reads its settings on import.
        from api.main import app
        from db.seed_procedures import seed

        seed()
        yield app


if __name__ == "__main__":
    with offline_app() as app:
        uvicorn.run(app, port=8000)
