import uuid
import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.package import Package
from app.db.models.router import Router
from app.db.models.subscription import Subscription, SubscriptionStatus
from app.db.models.payment import Payment, PaymentStatus
from app.db.models.customer import Customer
from app.db.models.device import Device
from app.services.billing import BillingService

@pytest.mark.asyncio
async def test_portal_security_gate_unauthorized_reconnect(client: AsyncClient, db_session: AsyncSession, seed_test_db: dict):
    package = seed_test_db["package"]
    router = seed_test_db["router"]
    
    mac_legit = "11:22:33:44:55:66"
    phone_legit = "0711111111"
    
    mac_attacker = "AA:BB:CC:DD:EE:FF"
    phone_attacker = "0722222222"

    # 1. Legit user buys plan
    pay_res = await client.post("/api/v1/portal/pay", json={
        "phone_number": phone_legit,
        "package_id": str(package.id),
        "mac_address": mac_legit,
        "router_identifier": router.router_identifier
    })
    assert pay_res.status_code == 201
    pay_data = pay_res.json()
    checkout_id = pay_data["checkout_request_id"]
    payment_id = pay_data["payment_id"]

    # Daraja callback succeeds for legit user
    billing_service = BillingService(db_session)
    await billing_service.process_payment_status(
        checkout_request_id=checkout_id,
        status=PaymentStatus.SUCCESS,
        transaction_reference="MPESA_SEC_GATE_001"
    )

    # Fetch receipt reference
    poll = await client.get(f"/api/v1/portal/payments/{payment_id}?mac_address={mac_legit}")
    assert poll.status_code == 200
    mpesa_receipt = poll.json()["mpesa_receipt"]

    # 2. Security Test: Attacker tries reconnecting with legit phone but attacker MAC
    recon_bad_mac = await client.post("/api/v1/portal/reconnect", json={
        "phone_number": phone_legit,
        "mac_address": mac_attacker,
        "router_identifier": router.router_identifier
    })
    assert recon_bad_mac.status_code == 200
    assert recon_bad_mac.json()["reconnected"] is False
    assert recon_bad_mac.json()["provisioning_status"] == "DEVICE_MISMATCH"

    # 3. Security Test: Attacker tries reconnecting with legit receipt but attacker MAC
    recon_bad_receipt = await client.post("/api/v1/portal/reconnect", json={
        "mpesa_receipt": mpesa_receipt,
        "mac_address": mac_attacker,
        "router_identifier": router.router_identifier
    })
    assert recon_bad_receipt.status_code == 200
    assert recon_bad_receipt.json()["reconnected"] is False
    assert recon_bad_receipt.json()["provisioning_status"] == "DEVICE_MISMATCH"

    # 4. Security Test: Attacker tries reconnecting with legit receipt AND attacker phone
    recon_mismatch = await client.post("/api/v1/portal/reconnect", json={
        "phone_number": phone_attacker,
        "mpesa_receipt": mpesa_receipt,
        "mac_address": mac_legit,
        "router_identifier": router.router_identifier
    })
    assert recon_mismatch.status_code == 200
    assert recon_mismatch.json()["reconnected"] is False
    assert recon_mismatch.json()["provisioning_status"] == "MISMATCH"

    # 5. Security Test: Attacker queries payment status of legit payment with attacker MAC
    poll_attacker = await client.get(f"/api/v1/portal/payments/{payment_id}?mac_address={mac_attacker}")
    assert poll_attacker.status_code == 403

    # 6. Security Test: Attacker queries status.html with legit subscription_id but attacker MAC
    sub_id = poll.json()["payment_id"]
    status_attacker = await client.get(f"/api/v1/portal/status?subscription_id={sub_id}&mac_address={mac_attacker}")
    assert status_attacker.status_code == 200
    assert status_attacker.json()["active"] is False

    # 7. Security Test: Reconnect without MAC address is rejected
    recon_no_mac = await client.post("/api/v1/portal/reconnect", json={
        "phone_number": phone_legit,
        "router_identifier": router.router_identifier
    })
    assert recon_no_mac.status_code == 400

    # 8. Verification: Legit user reconnects with legit MAC -> SUCCEEDS
    recon_legit = await client.post("/api/v1/portal/reconnect", json={
        "phone_number": phone_legit,
        "mac_address": mac_legit,
        "router_identifier": router.router_identifier
    })
    assert recon_legit.status_code == 200
    assert recon_legit.json()["reconnected"] is True
