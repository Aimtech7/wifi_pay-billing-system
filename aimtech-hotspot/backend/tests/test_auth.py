import pytest

@pytest.mark.asyncio
async def test_admin_login_success(client, seed_test_db):
    response = await client.post(
        "/api/v1/auth/login",
        data={
            "username": "testadmin@aimtech.co",
            "password": "TestPassword123!"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "testadmin@aimtech.co"

@pytest.mark.asyncio
async def test_admin_login_wrong_password(client, seed_test_db):
    response = await client.post(
        "/api/v1/auth/login",
        data={
            "username": "testadmin@aimtech.co",
            "password": "WrongPassword!"
        }
    )
    assert response.status_code == 401
    assert "Incorrect email or password" in response.json()["detail"]
