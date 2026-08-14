import uuid
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models.voucher import Voucher, VoucherStatus
from app.db.models.admin_user import AdminUser
from app.schemas.voucher import (
    VoucherRedeemRequest,
    VoucherBatchCreateRequest,
    VoucherBatchResponse,
    VoucherResponse
)
from app.services.voucher_service import VoucherService
from app.api.v1.auth import get_current_admin

router = APIRouter(prefix="/vouchers", tags=["Vouchers"])

@router.post("/activate")
async def activate_voucher(
    payload: VoucherRedeemRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Redeems a prepaid voucher code.
    Pessimistic row locking prevents concurrent double-redemption.
    """
    service = VoucherService(db)
    return await service.redeem_voucher(
        code=payload.code,
        mac_address=payload.mac_address,
        router_identifier=payload.router_identifier or "TEST-ROUTER-001"
    )

@router.post("/batch", response_model=VoucherBatchResponse)
async def generate_voucher_batch(
    payload: VoucherBatchCreateRequest,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin)
):
    """Generates a batch of prepaid vouchers (Admin)."""
    service = VoucherService(db)
    return await service.generate_batch(
        package_id=payload.package_id,
        quantity=payload.quantity,
        created_by_admin_id=admin.id,
        expires_at=payload.expires_at
    )

@router.get("/", response_model=List[VoucherResponse])
async def list_vouchers(
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin)
):
    """List recent vouchers (Admin)."""
    res = await db.execute(select(Voucher).order_by(Voucher.created_at.desc()).limit(100))
    return res.scalars().all()

@router.post("/{voucher_id}/disable")
async def disable_voucher(
    voucher_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin)
):
    """Disables an active voucher (Admin)."""
    res = await db.execute(select(Voucher).where(Voucher.id == voucher_id))
    voucher = res.scalar_one_or_none()
    if not voucher:
        raise HTTPException(status_code=404, detail="Voucher not found")

    voucher.status = VoucherStatus.DISABLED
    await db.commit()
    return {"message": "Voucher disabled successfully", "id": str(voucher_id)}
