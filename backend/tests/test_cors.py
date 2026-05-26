"""CORS 미들웨어가 localhost:3000 frontend의 preflight를 허용한다."""

from fastapi.testclient import TestClient


def test_cors_preflight_allows_localhost_3000(client: TestClient) -> None:
    res = client.options(
        "/documents",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-role",
        },
    )
    assert res.status_code == 200
    assert res.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_preflight_disallows_unknown_origin(client: TestClient) -> None:
    res = client.options(
        "/documents",
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert res.headers.get("access-control-allow-origin") is None
