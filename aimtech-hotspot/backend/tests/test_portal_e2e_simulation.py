import uuid
import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.models.package import Package
from app.db.models.router import Router
from app.db.models.subscription import Subscription, SubscriptionStatus
from app.db.models.payment import Payment, PaymentStatus
from app.db.models.customer import Customer
from app.db.models.device import Device
from app.services.billing import BillingService
from app.services.expiration_engine import ExpirationEngine

@pytest.mark.asyncio
async def test_complete_captive_portal_customer_journey(client: AsyncClient, db_session: AsyncSession, seed_test_db: dict):
    package = seed_test_db["package"]
    router = seed_test_db["router"]
    test_mac = "AA:BB:CC:DD:EE:FF"
    test_phone = "0712345678"

    # Step 1: Captive Portal Init
    init_res = await client.post("/api/v1/portal/init", json={
        "router_identifier": router.router_identifier,
        "mac_address": test_mac,
        "ip_address": "10.5.50.10",
        "chap_id": "\x01",
        "chap_challenge": "\x05\x06"
    })
    assert init_res.status_code == 200
    init_data = init_res.json()
    assert init_data["router_identifier"] == router.router_identifier
    assert len(init_data["packages"]) >= 1

    # Step 2: Customer Selects Package and Initiates Payment
    pay_res = await client.post("/api/v1/portal/pay", json={
        "phone_number": test_phone,
        "package_id": str(package.id),
        "mac_address": test_mac,
        "router_identifier": router.router_identifier
    })
    assert pay_res.status_code == 201
    pay_data = pay_res.json()
    payment_id = pay_data["payment_id"]
    checkout_id = pay_data["checkout_request_id"]
    assert pay_data["status"] == PaymentStatus.PENDING

    # Step 3: Polling returns PENDING initially
    poll_1 = await client.get(f"/api/v1/portal/payments/{payment_id}")
    assert poll_1.status_code == 200
    assert poll_1.json()["payment_status"] == PaymentStatus.PENDING

    # Step 4: Daraja Callback processes payment SUCCESS
    billing_service = BillingService(db_session)
    proc_res = await billing_service.process_payment_status(
        checkout_request_id=checkout_id,
        status=PaymentStatus.SUCCESS,
        transaction_reference="MPESA_E2E_TXN_888"
    )
    assert proc_res["status"] == PaymentStatus.SUCCESS

    # Step 5: Portal Polling detects PAYMENT SUCCESS & PROVISIONED status
    poll_2 = await client.get(f"/api/v1/portal/payments/{payment_id}")
    assert poll_2.status_code == 200
    poll_data_2 = poll_2.json()
    assert poll_data_2["payment_status"] == PaymentStatus.SUCCESS
    assert poll_data_2["subscription_status"] == SubscriptionStatus.ACTIVE
    assert poll_data_2["provisioning_status"] == "PROVISIONED"

    # Step 6: Portal Status query for status.html returns Active
    sub_id = uuid.UUID(poll_data_2["payment_id"])
    status_res = await client.get(f"/api/v1/portal/status?mac_address={test_mac}")
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert status_data["active"] is True
    assert status_data["package_name"] == package.name

    # Step 7: Reconnect Flow verification
    reconnect_res = await client.post("/api/v1/portal/reconnect", json={
        "phone_number": test_phone,
        "mac_address": test_mac,
        "router_identifier": router.router_identifier
    })
    assert reconnect_res.status_code == 200
    assert reconnect_res.json()["reconnected"] is True

    # Step 8: Subscription Expiration & Deprovisioning
    payment_uuid = uuid.UUID(payment_id) if isinstance(payment_id, str) else payment_id
    sub_res = await db_session.execute(select(Subscription).where(Subscription.payment_id == payment_uuid))
    sub = sub_res.scalar_one()
    sub.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    await db_session.commit()

    exp_engine = ExpirationEngine(db_session)
    await exp_engine.process_expired_subscriptions()

    await db_session.refresh(sub)
    assert sub.status == SubscriptionStatus.EXPIRED

    # Step 9: Re-query Status returns Active False
    status_after_exp = await client.get(f"/api/v1/portal/status?mac_address={test_mac}")
    assert status_after_exp.status_code == 200
    assert status_after_exp.json()["active"] is False
