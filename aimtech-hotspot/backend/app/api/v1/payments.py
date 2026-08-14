import uuid
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.payment import STKPushRequest, STKPushResponse, PaymentResponse
from app.services.billing import BillingService
from app.core.exceptions import AimtechException

router = APIRouter()

@router.post("/stk-push", response_model=STKPushResponse)
async def initiate_stk_push(
    req: STKPushRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Initiates M-Pesa STK Push payment request.
    SECURITY GUARANTEE: Price and plan terms are strictly retrieved from DB using req.package_id.
    """
    try:
        result = await BillingService.initiate_payment(
            db=db,
            package_id=req.package_id,
            phone_number=req.phone_number,
            mac_address=req.mac_address,
            router_identifier=req.router_identifier or "TEST-ROUTER-001"
        )
        return result
    except AimtechException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)

@router.get("/status/{checkout_request_id}", response_model=PaymentResponse)
async def query_payment_status(
    checkout_request_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Query payment status by checkout_request_id."""
    try:
        payment = await BillingService.process_payment_status(db, checkout_request_id)
        return payment
    except AimtechException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)

@router.post("/webhook")
async def mpesa_payment_webhook(payload: Dict[str, Any], db: AsyncSession = Depends(get_db)):
    """Async M-Pesa Daraja payment callback webhook handler."""
    # In sandbox/mock mode, acknowledge webhook
    return {"ResultCode": 0, "ResultDesc": "Callback accepted"}
