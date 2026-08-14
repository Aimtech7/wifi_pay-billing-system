import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.voucher_service import VoucherService, VoucherException

@pytest.mark.asyncio
async def test_voucher_batch_generation_and_redemption(db_session: AsyncSession, seed_test_db: dict):
    package = seed_test_db["package"]
    admin = seed_test_db["admin"]

    voucher_service = VoucherService(db_session)

    # 1. Generate Batch
    batch = await voucher_service.generate_batch(
        package_id=package.id,
        quantity=5,
        created_by_admin_id=admin.id
    )

    assert batch["quantity"] == 5
    assert len(batch["vouchers"]) == 5
    first_code = batch["vouchers"][0]
    assert first_code.startswith("AIM-")

    # 2. Redeem Voucher
    redemption = await voucher_service.redeem_voucher(
        code=first_code,
        mac_address="AA:BB:CC:11:22:33",
        router_identifier="TEST-ROUTER-001"
    )

    assert redemption["success"] is True
    assert redemption["voucher_code"] == first_code
    assert redemption["status"] == "ACTIVE"

    # 3. Attempt Double Redemption (Must Fail)
    with pytest.raises(VoucherException) as exc_info:
        await voucher_service.redeem_voucher(
            code=first_code,
            mac_address="AA:BB:CC:11:22:33"
        )
    assert exc_info.value.code == "VOUCHER_UNAVAILABLE"
