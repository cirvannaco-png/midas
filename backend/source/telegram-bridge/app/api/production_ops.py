from fastapi import APIRouter, Depends, HTTPException

from app.config import APP_VERSION
from app.database import check_db_connection
from app.github_oidc import verify_github_oidc

router = APIRouter()


@router.get("/ops/health")
async def production_health(_claims: dict = Depends(verify_github_oidc)):
    """Read-only production probe protected by short-lived, one-use GitHub OIDC."""
    if not await check_db_connection():
        raise HTTPException(status_code=503, detail="Database health check failed")
    return {
        "status": "online",
        "service": "midas-execution-bridge",
        "version": APP_VERSION,
        "database": "connected",
    }
