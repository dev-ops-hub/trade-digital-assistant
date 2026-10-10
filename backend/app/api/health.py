"""Health-check route.

`GET /api/health` is the only live route in Sprint 1 (PRD FR-33). It returns a
success status while the process is serving traffic normally.
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/api/health")
def health() -> dict[str, str]:
    """Return a success status.

    PRD FR-33 requires only "a success status" with no body schema specified;
    the `{"status": "ok"}` body is the pinned contract (spec §3.1, assumption A1).
    """
    return {"status": "ok"}