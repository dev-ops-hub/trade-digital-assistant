from fastapi.testclient import TestClient

from app.main import app


def test_TC_1_2_health_returns_ok():
    with TestClient(app) as client:
        resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_TC_1_3_only_health_route_registered():
    # Route table as exposed by the OpenAPI schema; framework-internal routes
    # (/openapi.json, /docs, /redoc) are not part of it.
    paths = app.openapi()["paths"]
    assert list(paths) == ["/api/health"]
    assert list(paths["/api/health"]) == ["get"]
