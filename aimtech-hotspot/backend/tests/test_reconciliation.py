import pytest
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.payment import Payment, PaymentStatus
from app.services.reconciliation import ReconciliationService

@pytest.mark.asyncio
async def test_reconciliation_service(db_session: AsyncSession, seed_test_db: dict):
    package = seed_test_db["package"]

    # 1. Create a stuck payment
    stuck_payment = Payment(
        package_id=package.id,
        amount=package.price,
        phone_number="254712345678",
        status=PaymentStatus.PENDING,
        checkout_request_id="ws_CO_STUCK_001",
        created_at=datetime.utcnow() - timedelta(seconds=300)
    )
    db_session.add(stuck_payment)
    await db_session.commit()

    reconcile_service = ReconciliationService(db_session)
    result = await reconcile_service.reconcile_stuck_payments(max_age_seconds=120)

    assert result["scanned_count"] >= 1
    assert result["reconciled_count"] >= 1
