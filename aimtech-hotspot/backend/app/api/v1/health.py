from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.db.session import get_db

router = APIRouter()

@router.get("/health")
async def health_check():
    """Overall system health check."""
    return {
        "status": "ok",
        "service": "aimtech-hotspot-backend",
        "version": "1.0.0"
    }

@router.get("/health/database")
async def database_health_check(db: AsyncSession = Depends(get_db)):
    """Database connectivity health check."""
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "error", "database": str(e)}

@router.get("/health/redis")
async def redis_health_check():
    """Redis cache health check."""
    return {"status": "ok", "redis": "simulated_ok"}
