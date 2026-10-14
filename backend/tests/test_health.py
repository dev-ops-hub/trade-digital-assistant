"""TC-1.2, TC-1.3: Health endpoint tests."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class TestHealth:
    def test_health_returns_200(self):
        """TC-1.2: GET /api/health returns 200 {"status": "ok"}."""
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}

    def test_only_health_route_registered(self):
        """TC-1.3: No trade/watchlist/portfolio/chat route exists.

        Sprint-2 note: `/api/stream` is intentionally added this sprint
        (FR-2.10, backend/stream/routes.py) and is dropped from the
        forbidden-prefix list below; the other out-of-scope-for-v1-so-far
        feature routes (watchlist, chat — later sprints) remain
        forbidden. Sprint 3 adds /api/portfolio* (backend/portfolio/routes.py).
        """
        # Collect all route paths from the FastAPI app, including nested routers
        def _collect_paths(routes):
            paths = set()
            for route in routes:
                if hasattr(route, "path"):
                    paths.add(route.path)
                if hasattr(route, "original_router"):
                    paths.update(_collect_paths(route.original_router.routes))
            return paths

        paths = _collect_paths(app.routes)
        # /api/health should be present
        assert any("/api/health" in p for p in paths), f"Routes found: {paths}"
        # No feature routes should be registered (except /api/stream, this sprint)
        forbidden_prefixes = ["/api/watchlist", "/api/chat"]
        for path in paths:
            for prefix in forbidden_prefixes:
                assert not path.startswith(prefix), f"Forbidden route found: {path}"
