"""The real API wired to a fake model and a throwaway database.

Backend tests use `offline_app()`. Browser tests run this file as a server:
    python -m tests.offline_app
"""

import os
from contextlib import contextmanager
from datetime import datetime, timezone
from tempfile import TemporaryDirectory
from typing import Iterator

import uvicorn
from fastapi import FastAPI, Request, Response

from tests.fake_openai import running_fake_openai

# The browser tests use these paths.
PUBLISH_PATH = "/test/patient-links"
MODEL_REQUESTS_PATH = "/test/model-requests"
FAILING_LINK = "/api/patient-guides/api-failure"
# As if these addresses were visitors' guides in a public demo.
ENDED_GUIDE = "has-ended"
ENDING_GUIDE = "ends-soon"  # a copy of the knee example
ENDING_AT = datetime(2027, 1, 1, 18, 20, tzinfo=timezone.utc)


@contextmanager
def offline_app() -> Iterator[FastAPI]:
    with running_fake_openai() as model_url, TemporaryDirectory() as folder:
        # Set every value, even the empty one: a variable left unset would be
        # filled from a developer's .env, which may hold real keys.
        os.environ.update(
            OPENAI_BASE_URL=model_url,
            OPENAI_API_KEY="fake-key",
            OPENAI_MODEL="",
            DATABASE_URL=f"sqlite:///{folder}/test.db",
            PUBLIC_BASE_URL="http://localhost:3000",
            PUBLIC_DEMO="",
            VISITOR_ADDRESS_HEADER="",
        )
        # Imported here because the app reads its settings on import.
        from api.main import app

        yield app


def add_browser_test_helpers(app: FastAPI) -> None:
    """Let a browser test publish a guide, count what a model was asked, and get rare answers."""
    # Imported here because the app must load its test settings first.
    from api.patient_copies import show_copy
    from api.shared import report_guide_has_ended
    from db.ended_guides import GuideHasEnded
    from db.guides import latest_version
    from db.models import get_session
    from tests import fake_openai
    from tests.patient_links import approved_guide, demo_guide, withdraw

    @app.post(PUBLISH_PATH)
    def publish_guide(
        content: dict, approved: bool = False, withdrawn: bool = False
    ) -> dict[str, str]:
        publish = approved_guide if approved else demo_guide
        with get_session() as session:
            version = publish(session, content)
            if withdrawn:
                withdraw(session, version)
            session.commit()
            return {
                "guideId": version.guide.public_id,
                "patientPath": f"/h/{version.patient_slug}",
            }

    @app.get(MODEL_REQUESTS_PATH)
    def count_model_requests(about: str) -> int:
        """Only those with a text of the test's own, since other tests run at the same time."""
        return sum(about in str(request["messages"]) for request in fake_openai.model.requests)

    @app.middleware("http")
    async def answer_as_asked_for(request: Request, call_next) -> Response:
        if request.url.path == FAILING_LINK:
            return Response(status_code=500)
        if ENDED_GUIDE in request.url.path.split("/"):
            return report_guide_has_ended(request, GuideHasEnded())
        if request.url.path == f"/api/guides/{ENDING_GUIDE}/copy":
            with get_session() as session:
                copy = show_copy(latest_version(session, "knee-demo"))
            ending = copy.model_copy(update={"ends_at": ENDING_AT})
            return Response(ending.model_dump_json(by_alias=True), media_type="application/json")
        return await call_next(request)


if __name__ == "__main__":
    with offline_app() as app:
        add_browser_test_helpers(app)
        uvicorn.run(app, port=8000)
