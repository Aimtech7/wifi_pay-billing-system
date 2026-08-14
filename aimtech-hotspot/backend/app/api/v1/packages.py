from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models.package import Package
from app.schemas.package import PackageResponse, PackageCreate
from app.api.v1.auth import get_current_admin
from app.db.models.admin_user import AdminUser

router = APIRouter()

@router.get("/", response_model=List[PackageResponse])
async def list_packages(db: AsyncSession = Depends(get_db)):
    """Public endpoint to list active hotspot plans for captive portal."""
    stmt = select(Package).where(Package.is_active == True).order_by(Package.sort_order.asc(), Package.price.asc())
    result = await db.execute(stmt)
    return result.scalars().all()

@router.post("/", response_model=PackageResponse, status_code=status.HTTP_201_CREATED)
async def create_package(
    package_in: PackageCreate,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to create a new hotspot billing package."""
    package = Package(**package_in.model_dump())
    db.add(package)
    await db.commit()
    await db.refresh(package)
    return package
