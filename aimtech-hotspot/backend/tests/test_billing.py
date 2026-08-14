import pytest
from app.services.billing import BillingService

@pytest.mark.asyncio
async def test_server_side_price_lookup_and_stk_initiation(client, db_session, seed_test_db):
    package = seed_test_db["package"]
    
    # 1. Initiate STK Push via Billing Service
    res = await BillingService.initiate_payment(
        db=db_session,
        package_id=package.id,
        phone_number="0712345678",
        mac_address="AA:BB:CC:DD:EE:FF",
        router_identifier="TEST-ROUTER-001"
    )

    assert res["status"] == "PENDING"
    assert "checkout_request_id" in res
    checkout_req_id = res["checkout_request_id"]

    # 2. Process Payment Status (Simulate Mock Success)
    payment = await BillingService.process_payment_status(db_session, checkout_req_id)
    assert payment.status == "SUCCESS"
    assert payment.amount == 50.00  # Verified derived strictly from Package in DB!
    assert payment.transaction_reference is not None

    # 3. Verify Idempotency on Duplicate Call
    payment_dup = await BillingService.process_payment_status(db_session, checkout_req_id)
    assert payment_dup.status == "SUCCESS"
    assert payment_dup.id == payment.id
