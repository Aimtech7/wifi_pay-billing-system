import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.models.router import Router
from app.utils.crypto import decrypt_secret
from app.core.security import create_access_token

@pytest.mark.asyncio
async def test_router_registration_and_secret_encryption(client: AsyncClient, db_session: AsyncSession, seed_test_db: dict):
    admin = seed_test_db["admin"]
    token = create_access_token(subject=admin.id)
    auth_headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "name": "Kitale Main hAP lite",
        "router_identifier": "RTR-KITALE-001",
        "location": "Kitale Branch 1",
        "host": "192.168.88.1",
        "port": 8728,
        "management_ip": "10.5.50.1",
        "management_port": 443,
        "api_protocol": "REST",
        "api_username": "aimtech_admin",
        "api_password": "super_secret_router_password_123",
        "api_secret": "heartbeat_secret_token_abc"
    }
    res = await client.post("/api/v1/routers/", json=payload, headers=auth_headers)
    assert res.status_code == 201
    data = res.json()
    assert data["router_identifier"] == "RTR-KITALE-001"
    assert "api_password" not in data  # Never expose plaintext password in response schema
    assert "encrypted_api_password" not in data

    # Verify DB encryption
    stmt = select(Router).where(Router.router_identifier == "RTR-KITALE-001")
    r_db = (await db_session.execute(stmt)).scalar_one()

    assert r_db.encrypted_api_password is not None
    assert r_db.encrypted_api_password != "super_secret_router_password_123"
    assert r_db.api_password == "super_secret_router_password_123"
    assert decrypt_secret(r_db.encrypted_api_password) == "super_secret_router_password_123"


@pytest.mark.asyncio
async def test_router_heartbeat_flow(client: AsyncClient, db_session: AsyncSession):
    # Create router record
    router = Router(
        name="Heartbeat Test Router",
        router_identifier="RTR-HEARTBEAT-001",
        api_secret="valid_secret_123",
        status="OFFLINE"
    )
    db_session.add(router)
    await db_session.commit()

    # Invalid secret
    res_invalid = await client.post("/api/v1/routers/heartbeat", json={
        "router_identifier": "RTR-HEARTBEAT-001",
        "api_secret": "invalid_secret"
    })
    assert res_invalid.status_code == 401

    # Valid heartbeat
    res_valid = await client.post("/api/v1/routers/heartbeat", json={
        "router_identifier": "RTR-HEARTBEAT-001",
        "api_secret": "valid_secret_123",
        "ros_version": "7.15.2",
        "cpu_load": 12,
        "memory_usage": 45,
        "uptime": "2d 04:00:00",
        "active_hotspot_users": 18
    })
    assert res_valid.status_code == 200
    assert res_valid.json()["status"] == "ONLINE"

    await db_session.refresh(router)
    assert router.status == "ONLINE"
    assert router.cpu_load == 12
    assert router.total_hotspot_users == 18


@pytest.mark.asyncio
async def test_router_health_endpoint(client: AsyncClient, db_session: AsyncSession, seed_test_db: dict):
    admin = seed_test_db["admin"]
    token = create_access_token(subject=admin.id)
    auth_headers = {"Authorization": f"Bearer {token}"}

    router = Router(
        name="Health Test Router",
        router_identifier="RTR-HEALTH-001",
        status="ONLINE",
        cpu_load=8,
        ros_version="7.15.2"
    )
    db_session.add(router)
    await db_session.commit()

    res = await client.get(f"/api/v1/routers/{router.id}/health", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["router_identifier"] == "RTR-HEALTH-001"
    assert data["status"] == "ONLINE"


@pytest.mark.asyncio
async def test_router_password_rotation(client: AsyncClient, db_session: AsyncSession, seed_test_db: dict):
    admin = seed_test_db["admin"]
    token = create_access_token(subject=admin.id)
    auth_headers = {"Authorization": f"Bearer {token}"}

    router = Router(
        name="Rotation Router",
        router_identifier="RTR-ROTATE-001",
        api_password="old_password_123"
    )
    db_session.add(router)
    await db_session.commit()

    # Update password via PATCH
    update_res = await client.patch(
        f"/api/v1/routers/{router.id}",
        json={"api_password": "new_rotated_password_999"},
        headers=auth_headers
    )
    assert update_res.status_code == 200

    await db_session.refresh(router)
    assert router.api_password == "new_rotated_password_999"
    assert decrypt_secret(router.encrypted_api_password) == "new_rotated_password_999"

