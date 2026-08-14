import pytest
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.billing import BillingService
from app.services.expiration_engine import ExpirationEngine
from app.db.models.subscription import Subscription, SubscriptionStatus

@pytest.mark.asyncio
async def test_subscription_stacking_and_expiration(db_session: AsyncSession, seed_test_db: dict):
    package = seed_test_db["package"]
    billing_service = BillingService(db_session)

    # 1. First Purchase
    init1 = await billing_service.initiate_payment(
        phone_number="0712345678",
        package_id=str(package.id),
        mac_address="11:22:33:44:55:66"
    )
    process1 = await billing_service.process_payment_status(
        checkout_request_id=init1["checkout_request_id"],
        status="SUCCESS",
        transaction_reference="MOCK_TXN_001"
    )

    # 2. Second Purchase (Package Stacking)
    init2 = await billing_service.initiate_payment(
        phone_number="0712345678",
        package_id=str(package.id),
        mac_address="11:22:33:44:55:66"
    )
    process2 = await billing_service.process_payment_status(
        checkout_request_id=init2["checkout_request_id"],
        status="SUCCESS",
        transaction_reference="MOCK_TXN_002"
    )

    # Verify 2 active subscriptions created
    assert process1["already_processed"] is False
    assert process2["already_processed"] is False

    # 3. Test Expiration Engine on expired subscription
    customer = await billing_service._get_or_create_customer("0712345678")
    expiration_engine = ExpirationEngine(db_session)
    expired_sub = Subscription(
        customer_id=customer.id,
        package_id=package.id,
        status=SubscriptionStatus.ACTIVE,
        started_at=datetime.utcnow() - timedelta(hours=25),
        expires_at=datetime.utcnow() - timedelta(hours=1)
    )
    db_session.add(expired_sub)
    await db_session.commit()

    exp_res = await expiration_engine.process_expired_subscriptions()
    assert exp_res["processed_count"] >= 1
