"""Is the service alive, and can it work? No API key, so a monitor can ask."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from bookshelf.api.deps import SessionDep

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    """Liveness: the process answers. It deliberately does not touch the database."""
    return {"status": "ok"}


@router.get("/ready")
def ready(session: SessionDep) -> dict[str, str]:
    """Readiness: the process can do real work, which needs the database."""
    try:
        session.execute(text("SELECT 1"))
    except OperationalError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, detail="The database does not answer"
        ) from exc
    return {"status": "ready"}
