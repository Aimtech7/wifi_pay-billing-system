from typing import Dict, Any, List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models.admin_user import AdminUser
from app.services.revenue_service import RevenueService
from app.api.v1.auth import get_current_admin

router = APIRouter(prefix="/reports", tags=["Reports & Revenue Ledger"])

@router.get("/summary")
async def get_reports_summary(
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin)
):
    """Calculates overall financial revenue summary (Admin)."""
    rev_service = RevenueService(db)
    return await rev_service.get_summary()

@router.get("/revenue/daily")
async def get_daily_revenue(
    days: int = 30,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin)
):
    """Returns daily aggregated gross revenue (Admin)."""
    rev_service = RevenueService(db)
    return await rev_service.get_daily_revenue(days=days)

@router.get("/revenue/weekly")
async def get_weekly_revenue(
    weeks: int = 12,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin)
):
    """Returns weekly aggregated gross revenue (Admin)."""
    rev_service = RevenueService(db)
    return await rev_service.get_weekly_revenue(weeks=weeks)

@router.get("/revenue/monthly")
async def get_monthly_revenue(
    months: int = 12,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin)
):
    """Returns monthly aggregated gross revenue (Admin)."""
    rev_service = RevenueService(db)
    return await rev_service.get_monthly_revenue(months=months)
