"""TC-1.2 / TC-1.3 — health route.

TC-1.2: `GET /api/health` -> 200 `{"status": "ok"}` (FastAPI TestClient).
TC-1.3: enumerating `app.routes` shows exactly `/api/health` plus
        framework-internal routes; no trade/watchlist/portfolio/chat/stream.
"""

from fastapi.testclient import TestClient

from app.main import app


def test_TC_1_2_health_returns_ok():
    with TestClient(app) as client:
        resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_TC_1_2_health_status_code_is_200():
    with TestClient(app) as client:
        resp = client.get("/api/health")
    assert resp.status_code == 200


def test_TC_1_3_only_health_route_registered():
    # app.openapi()["paths"] is the authoritative list of served routes and
    # does not include framework-internal doc routes (/openapi.json, /docs).
    paths = set(app.openapi()["paths"].keys())

    assert paths == {"/api/health"}

    forbidden = ("/api/portfolio", "/api/watchlist", "/api/chat", "/api/stream")
    for path in paths:
        assert not any(
            path == forbidden_path or path.startswith(forbidden_path + "/")
            for forbidden_path in forbidden
        ), f"unexpected route registered in Sprint 1: {path}"