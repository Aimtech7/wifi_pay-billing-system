import pytest

@pytest.mark.asyncio
async def test_payment_stk_push_endpoint(client, seed_test_db):
    package = seed_test_db["package"]

    # Post STK Push Request
    payload = {
        "package_id": str(package.id),
        "phone_number": "0711223344",
        "mac_address": "11:22:33:44:55:66",
        "router_identifier": "TEST-ROUTER-001"
    }

    response = await client.post("/api/v1/payments/stk-push", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PENDING"
    assert "checkout_request_id" in data

    # Poll status
    checkout_id = data["checkout_request_id"]
    status_response = await client.get(f"/api/v1/payments/status/{checkout_id}")
    assert status_response.status_code == 200
    status_data = status_response.json()
    assert status_data["status"] == "SUCCESS"
    assert status_data["amount"] == 50.0
