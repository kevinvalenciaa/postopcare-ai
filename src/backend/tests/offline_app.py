"""The real API wired to a fake model and a throwaway database.

Backend tests use `offline_app()`. Browser tests run this file as a server:
    python -m tests.offline_app
"""

import os
from contextlib import contextmanager
from tempfile import TemporaryDirectory
from typing import Iterator

import uvicorn
from fastapi import FastAPI, Request, Response

from tests.fake_openai import running_fake_openai

# e2e/patient-guide.spec.ts uses both paths.
PUBLISH_PATH = "/test/patient-links"
FAILING_LINK = "/api/patient-guides/api-failure"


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


def add_browser_test_helpers(app: FastAPI) -> None:
    """Let a browser test publish a guide, and open a link that makes the API fail."""
    # Imported here because the app must load its test settings first.
    from db.models import get_session
    from tests.patient_links import approved_guide, demo_guide, withdraw

    @app.post(PUBLISH_PATH)
    def publish_guide(content: dict, approved: bool = False, withdrawn: bool = False) -> str:
        publish = approved_guide if approved else demo_guide
        with get_session() as session:
            version = publish(session, content)
            if withdrawn:
                withdraw(session, version)
            session.commit()
            return f"/h/{version.patient_slug}"

    @app.middleware("http")
    async def fail_on_request(request: Request, call_next) -> Response:
        if request.url.path == FAILING_LINK:
            return Response(status_code=500)
        return await call_next(request)


if __name__ == "__main__":
    with offline_app() as app:
        add_browser_test_helpers(app)
        uvicorn.run(app, port=8000)
