import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.billing import BillingService
from app.services.revenue_service import RevenueService

@pytest.mark.asyncio
async def test_revenue_ledger_recognition(db_session: AsyncSession, seed_test_db: dict):
    package = seed_test_db["package"]
    billing_service = BillingService(db_session)
    revenue_service = RevenueService(db_session)

    # 1. Successful payment -> Creates Revenue Entry
    init = await billing_service.initiate_payment(
        phone_number="0722000111",
        package_id=str(package.id),
        mac_address="AA:BB:CC:DD:EE:11"
    )
    await billing_service.process_payment_status(
        checkout_request_id=init["checkout_request_id"],
        status="SUCCESS",
        transaction_reference="REV_TXN_100"
    )

    # 2. Duplicate callback -> Must NOT double revenue
    await billing_service.process_payment_status(
        checkout_request_id=init["checkout_request_id"],
        status="SUCCESS",
        transaction_reference="REV_TXN_100"
    )

    summary = await revenue_service.get_summary()
    assert summary["total_revenue"] == float(package.price)
    assert summary["total_transactions"] == 1
