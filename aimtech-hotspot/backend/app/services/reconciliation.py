from typing import Dict, Any, List
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.payment import Payment, PaymentStatus
from app.services.billing import BillingService

class ReconciliationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.billing_service = BillingService(db)

    async def reconcile_stuck_payments(self, max_age_seconds: int = 120) -> Dict[str, Any]:
        """
        Scans for payments remaining in PENDING or PROCESSING status longer than
        max_age_seconds, queries M-Pesa status (or Mock status), and reconciles their states.
        """
        threshold_time = datetime.utcnow() - timedelta(seconds=max_age_seconds)

        stmt = select(Payment).where(
            Payment.status.in_([PaymentStatus.PENDING, PaymentStatus.PROCESSING]),
            Payment.created_at <= threshold_time
        )
        if self.db.bind and self.db.bind.dialect.name != "sqlite":
            stmt = stmt.with_for_update()

        res = await self.db.execute(stmt)
        stuck_payments = res.scalars().all()

        scanned_count = len(stuck_payments)
        reconciled_count = 0

        for payment in stuck_payments:
            if not payment.checkout_request_id:
                payment.status = PaymentStatus.EXPIRED
                reconciled_count += 1
                continue

            query_result = await self.billing_service.payment_provider.query_stk_status(payment.checkout_request_id)
            status_code = str(query_result.get("ResultCode", query_result.get("status_code", "1")))

            if status_code == "0" or query_result.get("status") == "SUCCESS":
                await self.billing_service.process_payment_status(
                    checkout_request_id=payment.checkout_request_id,
                    status="SUCCESS",
                    transaction_reference=query_result.get("MpesaReceiptNumber", f"REC_{payment.id}")
                )
                reconciled_count += 1
            else:
                payment.status = PaymentStatus.EXPIRED
                reconciled_count += 1

        await self.db.commit()

        return {
            "scanned_count": scanned_count,
            "reconciled_count": reconciled_count,
            "reconciled_at": datetime.utcnow().isoformat()
        }
