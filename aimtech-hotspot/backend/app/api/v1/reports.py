from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.session import get_db
from app.db.models.payment import Payment
from app.db.models.customer import Customer
from app.db.models.session import UserSession
from app.api.v1.auth import get_current_admin
from app.db.models.admin_user import AdminUser

router = APIRouter()

@router.get("/summary")
async def get_dashboard_summary(
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
) -> Dict[str, Any]:
    """Admin dashboard revenue and session metrics summary."""
    # Total Revenue
    stmt_rev = select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status == "SUCCESS")
    res_rev = await db.execute(stmt_rev)
    total_revenue = float(res_rev.scalar())

    # Total Customers
    stmt_cust = select(func.count(Customer.id))
    res_cust = await db.execute(stmt_cust)
    total_customers = int(res_cust.scalar())

    # Active Sessions
    stmt_sess = select(func.count(UserSession.id)).where(UserSession.status == "ACTIVE")
    res_sess = await db.execute(stmt_sess)
    active_sessions = int(res_sess.scalar())

    return {
        "total_revenue": total_revenue,
        "currency": "KES",
        "total_customers": total_customers,
        "active_sessions": active_sessions
    }
