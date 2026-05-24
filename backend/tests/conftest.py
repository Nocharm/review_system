"""테스트 공용 fixture — FastAPI TestClient."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(name="client")
def client_fixture() -> TestClient:
    return TestClient(app)
