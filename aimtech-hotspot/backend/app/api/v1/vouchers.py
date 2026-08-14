from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.voucher import VoucherRedeemRequest
from app.schemas.subscription import SubscriptionResponse
from app.services.billing import BillingService
from app.core.exceptions import AimtechException

router = APIRouter()

@router.post("/activate", response_model=SubscriptionResponse)
async def redeem_voucher(
    req: VoucherRedeemRequest,
    db: AsyncSession = Depends(get_db)
):
    """Redeem a prepaid voucher PIN code for immediate hotspot access."""
    try:
        subscription = await BillingService.redeem_voucher(
            db=db,
            code=req.code,
            mac_address=req.mac_address,
            router_identifier=req.router_identifier or "TEST-ROUTER-001"
        )
        return subscription
    except AimtechException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)
