import uuid
import pytest
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from unittest.mock import AsyncMock, patch

from app.db.models.package import Package
from app.db.models.router import Router
from app.db.models.subscription import Subscription, SubscriptionStatus
from app.db.models.payment import Payment, PaymentStatus
from app.db.models.customer import Customer
from app.db.models.device import Device
from app.services.billing import BillingService
from app.services.provisioning import ProvisioningEngine
from app.services.expiration_engine import ExpirationEngine

@pytest.mark.asyncio
async def test_end_to_end_customer_provisioning_flow(db_session: AsyncSession, seed_test_db: dict):
    package = seed_test_db["package"]
    router = seed_test_db["router"]
    billing_service = BillingService(db_session)

    # 1. Initiate STK Push Payment
    stk_res = await billing_service.initiate_payment(
        phone_number="0712345678",
        package_id=package.id,
        mac_address="AA:BB:CC:11:22:33",
        router_identifier=router.router_identifier
    )
    checkout_id = stk_res["checkout_request_id"]
    assert stk_res["status"] == PaymentStatus.PENDING

    # 2. Process M-Pesa Callback SUCCESS
    proc_res = await billing_service.process_payment_status(
        checkout_request_id=checkout_id,
        status=PaymentStatus.SUCCESS,
        transaction_reference="MPESA_TXN_PROV_001"
    )
    assert proc_res["status"] == PaymentStatus.SUCCESS

    # 3. Verify Subscription Created and Provisioned
    sub_res = await db_session.execute(
        select(Subscription).where(Subscription.payment_id == uuid.UUID(stk_res["payment_id"]))
    )
    sub = sub_res.scalar_one()
    assert sub.status == SubscriptionStatus.ACTIVE
    assert sub.provisioning_status == "PROVISIONED"


@pytest.mark.asyncio
async def test_router_failure_and_provisioning_retry(db_session: AsyncSession, seed_test_db: dict):
    package = seed_test_db["package"]
    router = seed_test_db["router"]
    billing_service = BillingService(db_session)

    # Mock activate_user to raise RouterOSException simulating router offline/timeout
    with patch.object(billing_service.router_service, "activate_user", new_callable=AsyncMock) as mock_act:
        mock_act.side_effect = Exception("Router connection timeout")

        stk_res = await billing_service.initiate_payment(
            phone_number="0798765432",
            package_id=package.id,
            mac_address="DD:EE:FF:44:55:66",
            router_identifier=router.router_identifier
        )
        checkout_id = stk_res["checkout_request_id"]

        # Payment processing completes SUCCESS, but provisioning fails
        proc_res = await billing_service.process_payment_status(
            checkout_request_id=checkout_id,
            status=PaymentStatus.SUCCESS,
            transaction_reference="MPESA_TXN_FAIL_001"
        )
        assert proc_res["status"] == PaymentStatus.SUCCESS

        sub_res = await db_session.execute(
            select(Subscription).where(Subscription.payment_id == uuid.UUID(stk_res["payment_id"]))
        )
        sub = sub_res.scalar_one()
        assert sub.status == SubscriptionStatus.ACTIVE
        assert sub.provisioning_status == "PROVISIONING_FAILED"

    # Router comes back online -> Background Retry
    provisioning_engine = ProvisioningEngine(db_session)
    retry_res = await provisioning_engine.retry_failed_provisioning()
    assert retry_res["total_retried"] >= 1
    assert retry_res["total_succeeded"] >= 1

    await db_session.refresh(sub)
    assert sub.provisioning_status == "PROVISIONED"


@pytest.mark.asyncio
async def test_subscription_expiration_deprovisioning(db_session: AsyncSession, seed_test_db: dict):
    package = seed_test_db["package"]
    router = seed_test_db["router"]

    customer = Customer(phone_number="254711223344", status="ACTIVE")
    device = Device(mac_address="11:22:33:44:55:66", customer=customer)
    db_session.add_all([customer, device])
    await db_session.flush()

    # Expired subscription
    expired_sub = Subscription(
        customer_id=customer.id,
        package_id=package.id,
        device_id=device.id,
        router_id=router.id,
        status=SubscriptionStatus.ACTIVE,
        provisioning_status="PROVISIONED",
        started_at=datetime.utcnow() - timedelta(hours=25),
        expires_at=datetime.utcnow() - timedelta(hours=1)
    )
    db_session.add(expired_sub)
    await db_session.commit()

    # Run ExpirationEngine
    exp_engine = ExpirationEngine(db_session)
    res = await exp_engine.process_expired_subscriptions()
    assert res["processed_count"] >= 1

    await db_session.refresh(expired_sub)
    assert expired_sub.status == SubscriptionStatus.EXPIRED


@pytest.mark.asyncio
async def test_reconcile_router_state_orphan_disconnection(db_session: AsyncSession, seed_test_db: dict):
    router = seed_test_db["router"]
    package = seed_test_db["package"]
    prov_engine = ProvisioningEngine(db_session)

    # Seed active DB customer & subscription for 254712345678 / AA:BB:CC:11:22:33
    cust = Customer(phone_number="254712345678", status="ACTIVE")
    dev = Device(mac_address="AA:BB:CC:11:22:33", customer=cust)
    db_session.add_all([cust, dev])
    await db_session.flush()

    active_sub = Subscription(
        customer_id=cust.id,
        package_id=package.id,
        device_id=dev.id,
        router_id=router.id,
        status=SubscriptionStatus.ACTIVE,
        provisioning_status="PROVISIONED",
        started_at=datetime.utcnow(),
        expires_at=datetime.utcnow() + timedelta(hours=24)
    )
    db_session.add(active_sub)
    await db_session.commit()

    # Mock get_active_users to return 1 legitimate session and 1 orphan session
    mock_sessions = [
        {"username": "254712345678", "mac_address": "AA:BB:CC:11:22:33"}, # Active customer
        {"username": "254799999999", "mac_address": "FF:FF:FF:99:99:99"}  # Orphan session
    ]

    with patch.object(prov_engine.router_service, "get_active_users", new_callable=AsyncMock) as mock_get_users, \
         patch.object(prov_engine.router_service, "disconnect_user", new_callable=AsyncMock) as mock_disconnect:
        mock_get_users.return_value = mock_sessions
        mock_disconnect.return_value = True

        res = await prov_engine.reconcile_router_state(router.id)
        assert res["router_active_sessions"] == 2
        assert res["disconnected_orphan_sessions"] == 1
        mock_disconnect.assert_called_once()


