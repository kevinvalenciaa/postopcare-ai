"""Who can reach the API when it is started with `python -m api.main`."""

from typing import Any

import pytest
import uvicorn
from fastapi.testclient import TestClient

EVERY_ADDRESS = "0.0.0.0"


@pytest.fixture
def listens_on(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    """Start the API with the setting, without opening a port."""
    # Imported here because the app must load its test settings first.
    from api.main import serve

    started_with: dict[str, Any] = {}
    monkeypatch.setattr(uvicorn, "run", lambda _app, **options: started_with.update(options))

    def start(api_host: str) -> str:
        monkeypatch.setenv("API_HOST", api_host)
        serve()
        return started_with["host"]

    return start


def test_only_this_computer_can_reach_the_api(listens_on):
    assert listens_on("") == "127.0.0.1"


def test_the_setting_lets_others_reach_it(listens_on):
    assert listens_on(EVERY_ADDRESS) == EVERY_ADDRESS
