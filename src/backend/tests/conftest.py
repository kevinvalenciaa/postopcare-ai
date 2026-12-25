from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from tests.offline_app import offline_app


@pytest.fixture(scope="session")
def client() -> Iterator[TestClient]:
    with offline_app() as app, TestClient(app) as test_client:
        yield test_client
