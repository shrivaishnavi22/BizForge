"""Health-check routes."""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.db.manager import db_manager

router = APIRouter()


@router.get("/health")
async def health_check() -> JSONResponse:
    """Simple liveness probe — always returns 200 when the server is up."""
    return JSONResponse(
        content={
            "status": "success",
            "message": "BizForge AI backend is running",
        }
    )


@router.get("/health/db")
async def database_health_check() -> JSONResponse:
    """Returns real connection and adapter health for BizForge AI persistence."""
    health_data = db_manager.get_health()
    return JSONResponse(
        content={
            "status": "success",
            "data": health_data,
        }
    )

