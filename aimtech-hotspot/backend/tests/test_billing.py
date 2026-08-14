import pytest
from app.services.billing import BillingService

@pytest.mark.asyncio
async def test_server_side_price_lookup_and_stk_initiation(client, db_session, seed_test_db):
    package = seed_test_db["package"]
    billing_service = BillingService(db_session)
    
    # 1. Initiate STK Push via Billing Service
    res = await billing_service.initiate_payment(
        package_id=str(package.id),
        phone_number="0712345678",
        mac_address="AA:BB:CC:DD:EE:FF",
        router_identifier="TEST-ROUTER-001"
    )

    assert res["status"] == "PENDING"
    assert "checkout_request_id" in res
    checkout_req_id = res["checkout_request_id"]

    # 2. Process Payment Status (Simulate Success)
    payment_res = await billing_service.process_payment_status(
        checkout_request_id=checkout_req_id,
        status="SUCCESS",
        transaction_reference="MOCK_REC_001"
    )
    assert payment_res["status"] == "SUCCESS"
    assert payment_res["already_processed"] is False

    # 3. Verify Idempotency on Duplicate Call
    payment_dup = await billing_service.process_payment_status(
        checkout_request_id=checkout_req_id,
        status="SUCCESS",
        transaction_reference="MOCK_REC_001"
    )
    assert payment_dup["status"] == "SUCCESS"
    assert payment_dup["already_processed"] is True
