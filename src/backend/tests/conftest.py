from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from tests import fake_openai
from tests.offline_app import offline_app


@pytest.fixture(scope="session")
def client() -> Iterator[TestClient]:
    with offline_app() as app, TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def fake_model(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> fake_openai.FakeModel:
    """A fresh fake model, so queued replies and requests never leak between tests."""
    model = fake_openai.FakeModel()
    monkeypatch.setattr(fake_openai, "model", model)
    return model
