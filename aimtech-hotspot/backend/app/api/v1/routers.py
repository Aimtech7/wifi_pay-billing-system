from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models.router import Router
from app.schemas.router import RouterResponse, RouterCreate
from app.api.v1.auth import get_current_admin
from app.db.models.admin_user import AdminUser

router = APIRouter()

@router.get("/", response_model=List[RouterResponse])
async def list_routers(
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to list registered routers."""
    stmt = select(Router).order_by(Router.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()

@router.post("/", response_model=RouterResponse, status_code=status.HTTP_201_CREATED)
async def create_router(
    router_in: RouterCreate,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to register a new MikroTik router."""
    router_obj = Router(**router_in.model_dump())
    db.add(router_obj)
    await db.commit()
    await db.refresh(router_obj)
    return router_obj
