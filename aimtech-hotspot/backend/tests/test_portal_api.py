import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.models.package import Package
from app.db.models.router import Router
from app.db.models.payment import PaymentStatus
from app.db.models.voucher import Voucher, VoucherStatus

@pytest.mark.asyncio
async def test_portal_init(client: AsyncClient, db_session: AsyncSession, seed_test_db: dict):
    router = seed_test_db["router"]
    res = await client.post("/api/v1/portal/init", json={
        "router_identifier": router.router_identifier,
        "mac_address": "AA:BB:CC:11:22:33",
        "ip_address": "10.5.50.2",
        "chap_id": "\x01",
        "chap_challenge": "\x02\x03"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["router_identifier"] == router.router_identifier
    assert len(data["packages"]) >= 1

@pytest.mark.asyncio
async def test_portal_list_packages(client: AsyncClient, db_session: AsyncSession, seed_test_db: dict):
    res = await client.get("/api/v1/portal/packages")
    assert res.status_code == 200
    pkgs = res.json()
    assert len(pkgs) >= 1
    assert "price" in pkgs[0]
    assert "currency" in pkgs[0]

@pytest.mark.asyncio
async def test_portal_payment_initiation_and_polling(client: AsyncClient, db_session: AsyncSession, seed_test_db: dict):
    package = seed_test_db["package"]
    router = seed_test_db["router"]

    # Initiate payment
    pay_res = await client.post("/api/v1/portal/pay", json={
        "phone_number": "0712345678",
        "package_id": str(package.id),
        "mac_address": "AA:BB:CC:11:22:33",
        "router_identifier": router.router_identifier
    })
    assert pay_res.status_code == 201
    pay_data = pay_res.json()
    assert pay_data["status"] == PaymentStatus.PENDING
    payment_id = pay_data["payment_id"]

    # Poll payment status
    poll_res = await client.get(f"/api/v1/portal/payments/{payment_id}")
    assert poll_res.status_code == 200
    poll_data = poll_res.json()
    assert poll_data["payment_status"] == PaymentStatus.PENDING

@pytest.mark.asyncio
async def test_portal_voucher_redemption(client: AsyncClient, db_session: AsyncSession, seed_test_db: dict):
    package = seed_test_db["package"]
    router = seed_test_db["router"]

    # Seed voucher
    voucher = Voucher(
        code="PORTAL-VOUCHER-001",
        package_id=package.id,
        status=VoucherStatus.ACTIVE
    )
    db_session.add(voucher)
    await db_session.commit()

    redeem_res = await client.post("/api/v1/portal/vouchers/redeem", json={
        "voucher_code": "PORTAL-VOUCHER-001",
        "phone_number": "0798765432",
        "mac_address": "DD:EE:FF:44:55:66",
        "router_identifier": router.router_identifier
    })
    assert redeem_res.status_code == 200
    redeem_data = redeem_res.json()
    assert redeem_data["success"] is True
    assert redeem_data["provisioning_status"] == "PROVISIONED"

@pytest.mark.asyncio
async def test_portal_status_query(client: AsyncClient, db_session: AsyncSession, seed_test_db: dict):
    res = await client.get("/api/v1/portal/status?mac_address=NON_EXISTENT_MAC")
    assert res.status_code == 200
    data = res.json()
    assert data["active"] is False
