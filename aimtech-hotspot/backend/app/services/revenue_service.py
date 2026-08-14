from datetime import datetime, timedelta
from typing import Dict, Any, List
from sqlalchemy import select, func, cast, Date
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.revenue_entry import RevenueEntry

class RevenueService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_summary(self) -> Dict[str, Any]:
        """Calculates total gross revenue, transaction count, and average value."""
        total_res = await self.db.execute(select(func.sum(RevenueEntry.amount)))
        total_revenue = float(total_res.scalar() or 0.0)

        count_res = await self.db.execute(select(func.count(RevenueEntry.id)))
        total_transactions = int(count_res.scalar() or 0)

        avg_value = round(total_revenue / total_transactions, 2) if total_transactions > 0 else 0.0

        return {
            "total_revenue": total_revenue,
            "total_transactions": total_transactions,
            "average_transaction_value": avg_value,
            "currency": "KES"
        }

    async def get_daily_revenue(self, days: int = 30) -> List[Dict[str, Any]]:
        """Returns daily aggregated gross revenue for the past N days."""
        start_date = datetime.utcnow() - timedelta(days=days)
        
        query = (
            select(
                cast(RevenueEntry.recognized_at, Date).label("revenue_date"),
                func.sum(RevenueEntry.amount).label("daily_total"),
                func.count(RevenueEntry.id).label("transaction_count")
            )
            .where(RevenueEntry.recognized_at >= start_date)
            .group_by(cast(RevenueEntry.recognized_at, Date))
            .order_by(cast(RevenueEntry.recognized_at, Date))
        )

        res = await self.db.execute(query)
        rows = res.all()

        return [
            {
                "date": str(row.revenue_date),
                "total_revenue": float(row.daily_total or 0.0),
                "transaction_count": int(row.transaction_count or 0),
                "currency": "KES"
            }
            for row in rows
        ]

    async def get_weekly_revenue(self, weeks: int = 12) -> List[Dict[str, Any]]:
        """Returns weekly aggregated gross revenue."""
        start_date = datetime.utcnow() - timedelta(weeks=weeks)
        res = await self.db.execute(
            select(RevenueEntry).where(RevenueEntry.recognized_at >= start_date)
        )
        entries = res.scalars().all()

        weekly_data: Dict[str, Dict[str, Any]] = {}
        for entry in entries:
            week_str = entry.recognized_at.strftime("%Y-W%U")
            if week_str not in weekly_data:
                weekly_data[week_str] = {"total_revenue": 0.0, "transaction_count": 0}
            weekly_data[week_str]["total_revenue"] += float(entry.amount)
            weekly_data[week_str]["transaction_count"] += 1

        return [
            {
                "period": week_str,
                "total_revenue": data["total_revenue"],
                "transaction_count": data["transaction_count"],
                "currency": "KES"
            }
            for week_str, data in sorted(weekly_data.items())
        ]

    async def get_monthly_revenue(self, months: int = 12) -> List[Dict[str, Any]]:
        """Returns monthly aggregated gross revenue."""
        start_date = datetime.utcnow() - timedelta(days=months * 30)
        res = await self.db.execute(
            select(RevenueEntry).where(RevenueEntry.recognized_at >= start_date)
        )
        entries = res.scalars().all()

        monthly_data: Dict[str, Dict[str, Any]] = {}
        for entry in entries:
            month_str = entry.recognized_at.strftime("%Y-%m")
            if month_str not in monthly_data:
                monthly_data[month_str] = {"total_revenue": 0.0, "transaction_count": 0}
            monthly_data[month_str]["total_revenue"] += float(entry.amount)
            monthly_data[month_str]["transaction_count"] += 1

        return [
            {
                "period": month_str,
                "total_revenue": data["total_revenue"],
                "transaction_count": data["transaction_count"],
                "currency": "KES"
            }
            for month_str, data in sorted(monthly_data.items())
        ]
