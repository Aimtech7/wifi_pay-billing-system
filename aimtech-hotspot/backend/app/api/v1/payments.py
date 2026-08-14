import uuid
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models.payment import Payment
from app.db.models.admin_user import AdminUser, AdminRole
from app.schemas.payment import STKPushRequest, STKPushResponse, PaymentResponse
from app.services.billing import BillingService
from app.services.reconciliation import ReconciliationService
from app.api.v1.auth import get_current_admin

router = APIRouter(prefix="/payments", tags=["Payments & Billing"])

@router.post("/stk-push", response_model=STKPushResponse)
async def initiate_stk_push(
    payload: STKPushRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Initiates an M-Pesa STK Push payment.
    Server-side price authority: Price is queried strictly from the database.
    """
    billing_service = BillingService(db)
    result = await billing_service.initiate_payment(
        phone_number=payload.phone_number,
        package_id=str(payload.package_id),
        mac_address=payload.mac_address,
        router_identifier=payload.router_identifier or "TEST-ROUTER-001"
    )
    return STKPushResponse(
        payment_id=uuid.UUID(result["payment_id"]),
        checkout_request_id=result["checkout_request_id"],
        amount=result["amount"],
        currency=result["currency"],
        status=result["status"],
        package_name=result["package_name"],
        message=result.get("message", "STK Push initiated successfully.")
    )

@router.get("/status/{checkout_request_id}")
async def get_payment_status(
    checkout_request_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Returns safe transaction status for client polling."""
    result = await db.execute(select(Payment).where(Payment.checkout_request_id == checkout_request_id))
    payment = result.scalar_one_or_none()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment request not found")
    
    return {
        "payment_id": str(payment.id),
        "status": payment.status,
        "amount": float(payment.amount),
        "currency": payment.currency,
        "completed_at": payment.completed_at.isoformat() if payment.completed_at else None
    }

@router.post("/webhook")
async def mpesa_daraja_webhook(
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db)
):
    """
    Asynchronous Callback Webhook Receiver for Safaricom M-Pesa Daraja.
    Enforces strict idempotency and triggers subscription & revenue recognition on SUCCESS.
    """
    body = payload.get("Body", {}).get("stkCallback", {})
    checkout_request_id = body.get("CheckoutRequestID")
    result_code = str(body.get("ResultCode", ""))
    result_desc = body.get("ResultDesc", "")

    if not checkout_request_id:
        return {"ResultCode": 1, "ResultDesc": "Rejected: Missing CheckoutRequestID"}

    # Extract M-Pesa Receipt Number from CallbackMetadata if success
    mpesa_receipt = None
    if result_code == "0":
        items = body.get("CallbackMetadata", {}).get("Item", [])
        for item in items:
            if item.get("Name") == "MpesaReceiptNumber":
                mpesa_receipt = str(item.get("Value"))
                break
        status_name = "SUCCESS"
    elif result_code in ("1032", "1037"):
        status_name = "CANCELLED"
    else:
        status_name = "FAILED"

    billing_service = BillingService(db)
    res = await billing_service.process_payment_status(
        checkout_request_id=checkout_request_id,
        status=status_name,
        transaction_reference=mpesa_receipt,
        failure_reason=result_desc
    )

    return {"ResultCode": 0, "ResultDesc": "Accepted", "data": res}

@router.post("/reconcile")
async def reconcile_stuck_payments(
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to reconcile stuck PENDING/PROCESSING payments."""
    reconciliation = ReconciliationService(db)
    return await reconciliation.reconcile_stuck_payments()

@router.get("/", response_model=List[PaymentResponse])
async def list_payments(
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin)
):
    """List recent payments (Admin)."""
    res = await db.execute(select(Payment).order_by(Payment.created_at.desc()).limit(100))
    return res.scalars().all()
