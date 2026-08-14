from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models.customer import Customer
from app.schemas.customer import CustomerResponse
from app.api.v1.auth import get_current_admin
from app.db.models.admin_user import AdminUser

router = APIRouter()

@router.get("/", response_model=List[CustomerResponse])
async def list_customers(
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to list all registered customer accounts."""
    stmt = select(Customer).order_by(Customer.created_at.desc()).limit(100)
    result = await db.execute(stmt)
    return result.scalars().all()
