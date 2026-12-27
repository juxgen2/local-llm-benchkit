"""Health probe: version, database availability and worker state."""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

router = APIRouter(tags=["health"])


def _database_ok(request: Request) -> bool:
    engine = getattr(request.app.state, "engine", None)
    if engine is None:
        return False
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def _health_payload(request: Request) -> tuple[int, dict]:
    database_ok = _database_ok(request)
    return (
        200 if database_ok else 503,
        {
            "status": "ok" if database_ok else "degraded",
            "version": request.app.version,
            "database": "ok" if database_ok else "unavailable",
            # No campaign worker exists yet; it is introduced in lot 05.
            "worker": "not_started",
        },
    )


@router.get("/health", summary="Health probe")
async def health(request: Request) -> JSONResponse:
    status_code, payload = _health_payload(request)
    return JSONResponse(status_code=status_code, content=payload)


@router.get("/api/health", summary="Health probe (API prefix)")
async def api_health(request: Request) -> JSONResponse:
    status_code, payload = _health_payload(request)
    return JSONResponse(status_code=status_code, content=payload)
