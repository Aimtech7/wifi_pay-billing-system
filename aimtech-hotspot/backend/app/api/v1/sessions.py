from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models.session import UserSession
from app.schemas.session import UserSessionResponse
from app.api.v1.auth import get_current_admin
from app.db.models.admin_user import AdminUser

router = APIRouter()

@router.get("/active", response_model=List[UserSessionResponse])
async def list_active_sessions(
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to list active hotspot sessions."""
    stmt = select(UserSession).where(UserSession.status == "ACTIVE").order_by(UserSession.login_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()
