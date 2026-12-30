"""The app used to let an AI model write whole handouts. Nothing may offer that again."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize("path", ["/api/generate-handout", "/api/generate-section"])
def test_old_generator_is_gone(client: TestClient, path: str):
    request = {
        "procedure_id": "total-hip-replacement",
        "section": "overview",
        "top_k": 5,
    }
    assert client.post(path, json=request).status_code == 404
