import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from app.db.session import get_db
from app.db.models.package import Package
from app.db.models.router import Router
from app.db.models.payment import Payment, PaymentStatus
from app.db.models.subscription import Subscription, SubscriptionStatus
from app.db.models.customer import Customer
from app.db.models.device import Device
from app.schemas.portal import (
    PortalInitRequest,
    PortalInitResponse,
    PackagePublicResponse,
    PortalPayRequest,
    PortalPayResponse,
    PortalPaymentStatusResponse,
    VoucherRedeemRequest,
    VoucherRedeemResponse,
    PortalReconnectRequest,
    PortalReconnectResponse,
    PortalStatusResponse
)
from app.services.billing import BillingService, BillingException
from app.services.voucher_service import VoucherService
from app.services.provisioning import ProvisioningEngine
from app.core.logging import logger

router = APIRouter()

@router.post("/init", response_model=PortalInitResponse)
async def initialize_portal(
    req: PortalInitRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Public portal initialization endpoint.
    Receives MikroTik CHAP variables, validates router identifier,
    and returns dynamic active packages.
    """
    router_id_str = req.router_identifier or "DEFAULT-ROUTER"
    router_name_str = "Aimtech WiFi Hotspot"

    if req.router_identifier:
        r_res = await db.execute(select(Router).where(Router.router_identifier == req.router_identifier))
        router_obj = r_res.scalar_one_or_none()
        if router_obj:
            router_name_str = router_obj.name or router_name_str

    p_res = await db.execute(select(Package).where(Package.is_active == True).order_by(Package.price.asc()))
    packages = p_res.scalars().all()

    pkg_list = [
        PackagePublicResponse(
            id=p.id,
            name=p.name,
            price=float(p.price),
            currency="KES",
            duration=p.duration,
            duration_unit=p.duration_unit,
            speed_limit=p.speed_limit,
            data_limit=p.data_limit,
            description=p.description
        ) for p in packages
    ]

    return PortalInitResponse(
        router_identifier=router_id_str,
        router_name=router_name_str,
        mac_address=req.mac_address,
        ip_address=req.ip_address,
        packages=pkg_list,
        chap_id=req.chap_id,
        chap_challenge=req.chap_challenge
    )

@router.get("/packages", response_model=List[PackagePublicResponse])
async def list_public_packages(
    db: AsyncSession = Depends(get_db)
):
    """Public endpoint to fetch active package catalog."""
    p_res = await db.execute(select(Package).where(Package.is_active == True).order_by(Package.price.asc()))
    packages = p_res.scalars().all()
    return [
        PackagePublicResponse(
            id=p.id,
            name=p.name,
            price=float(p.price),
            currency="KES",
            duration=p.duration,
            duration_unit=p.duration_unit,
            speed_limit=p.speed_limit,
            data_limit=p.data_limit,
            description=p.description
        ) for p in packages
    ]

@router.post("/pay", response_model=PortalPayResponse, status_code=status.HTTP_201_CREATED)
async def initiate_portal_payment(
    req: PortalPayRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Public customer payment endpoint.
    Validates package server-side, normalizes phone, and initiates M-Pesa STK Push.
    """
    billing_service = BillingService(db)
    try:
        stk_res = await billing_service.initiate_payment(
            phone_number=req.phone_number,
            package_id=req.package_id,
            mac_address=req.mac_address,
            router_identifier=req.router_identifier
        )
        payment_id_str = stk_res["payment_id"]
        return PortalPayResponse(
            payment_id=uuid.UUID(payment_id_str),
            checkout_request_id=stk_res["checkout_request_id"],
            status=stk_res["status"],
            amount=stk_res["amount"],
            package_name=stk_res["package_name"],
            customer_phone=stk_res["customer_phone"],
            polling_url=f"/api/v1/portal/payments/{payment_id_str}",
            message=stk_res["message"]
        )
    except (ValueError, BillingException) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"[PORTAL PAY] Payment initiation error: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Payment initiation failed")

@router.get("/payments/{payment_id}", response_model=PortalPaymentStatusResponse)
async def check_portal_payment_status(
    payment_id: uuid.UUID,
    mac_address: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Public payment polling endpoint.
    Returns safe payment and provisioning status for captive portal polling loop.
    If mac_address is provided, validates device ownership.
    """
    p_res = await db.execute(select(Payment).where(Payment.id == payment_id))
    payment = p_res.scalar_one_or_none()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment transaction not found")

    # If MAC address provided, verify device ownership
    if mac_address and payment.device_id:
        d_res = await db.execute(select(Device).where(Device.id == payment.device_id))
        dev = d_res.scalar_one_or_none()
        if not dev or dev.mac_address.upper() != mac_address.strip().upper():
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Payment does not belong to this device")

    sub_res = await db.execute(select(Subscription).where(Subscription.payment_id == payment_id))
    subscription = sub_res.scalar_one_or_none()

    sub_status = subscription.status if subscription else None
    prov_status = subscription.provisioning_status if subscription else None

    message = "Payment is pending. Please complete M-Pesa prompt on your phone."
    if payment.status == PaymentStatus.SUCCESS:
        if prov_status == "PROVISIONED":
            message = "Payment successful! Your internet access is active."
        else:
            message = "Payment received. Activating internet access..."
    elif payment.status == PaymentStatus.FAILED:
        message = payment.failure_reason or "Payment failed or was cancelled."

    return PortalPaymentStatusResponse(
        payment_id=payment.id,
        checkout_request_id=payment.checkout_request_id or "",
        payment_status=payment.status,
        subscription_status=sub_status,
        provisioning_status=prov_status,
        mpesa_receipt=payment.transaction_reference,
        completed_at=payment.completed_at,
        message=message
    )

@router.post("/vouchers/redeem", response_model=VoucherRedeemResponse)
async def redeem_portal_voucher(
    req: VoucherRedeemRequest,
    db: AsyncSession = Depends(get_db)
):
    """Public prepaid voucher PIN redemption endpoint."""
    voucher_service = VoucherService(db)
    res = await voucher_service.redeem_voucher(
        code=req.voucher_code,
        phone_number=req.phone_number,
        mac_address=req.mac_address,
        router_identifier=req.router_identifier
    )
    if not res.get("success"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=res.get("message", "Voucher redemption failed"))

    # Provision router
    sub_id = uuid.UUID(res["subscription_id"])
    prov_engine = ProvisioningEngine(db)
    prov_ok = await prov_engine.provision_subscription(sub_id)

    return VoucherRedeemResponse(
        success=True,
        voucher_code=res["voucher_code"],
        package_name=res["package_name"],
        duration=res["duration"],
        duration_unit=res["duration_unit"],
        subscription_id=sub_id,
        provisioning_status="PROVISIONED" if prov_ok else "PROVISIONING_FAILED",
        message="Voucher redeemed successfully! Internet access activated." if prov_ok else "Voucher redeemed. Provisioning pending."
    )

@router.post("/reconnect", response_model=PortalReconnectResponse)
async def reconnect_portal(
    req: PortalReconnectRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Public reconnect endpoint.
    Restores active subscription access bound strictly to phone number/receipt AND current MAC address/router.
    """
    if not req.phone_number and not req.mpesa_receipt:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Must provide phone_number or mpesa_receipt to reconnect")
    if not req.mac_address:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MAC address is required for device-bound reconnect")

    mac_clean = req.mac_address.strip().upper()

    # Find device for current request MAC
    d_res = await db.execute(select(Device).where(Device.mac_address == mac_clean))
    request_device = d_res.scalar_one_or_none()

    # Find customer if phone provided
    customer = None
    if req.phone_number:
        from app.core.phone import normalize_kenyan_phone
        norm_phone = normalize_kenyan_phone(req.phone_number)
        c_res = await db.execute(select(Customer).where(Customer.phone_number == norm_phone))
        customer = c_res.scalar_one_or_none()

    # Find router if router_identifier provided
    router_obj = None
    if req.router_identifier:
        r_res = await db.execute(select(Router).where(Router.router_identifier == req.router_identifier))
        router_obj = r_res.scalar_one_or_none()

    subscription = None
    now_naive = datetime.utcnow()

    # Strategy 1: Reconnect via M-Pesa Receipt
    if req.mpesa_receipt:
        p_res = await db.execute(select(Payment).where(Payment.transaction_reference == req.mpesa_receipt.strip().upper()))
        pymt = p_res.scalar_one_or_none()
        if pymt:
            # Validate phone number match if phone was also provided
            if req.phone_number:
                from app.core.phone import normalize_kenyan_phone
                norm_phone = normalize_kenyan_phone(req.phone_number)
                if pymt.phone_number != norm_phone:
                    return PortalReconnectResponse(
                        reconnected=False,
                        provisioning_status="MISMATCH",
                        message="Receipt reference does not match the provided phone number."
                    )
            s_res = await db.execute(select(Subscription).where(Subscription.payment_id == pymt.id))
            subscription = s_res.scalar_one_or_none()

    # Strategy 2: Reconnect via Customer Active Subscription
    if not subscription and customer:
        s_res = await db.execute(
            select(Subscription).where(
                Subscription.customer_id == customer.id,
                Subscription.status == SubscriptionStatus.ACTIVE,
                Subscription.expires_at > now_naive
            ).order_by(Subscription.expires_at.desc())
        )
        subscription = s_res.scalar_one_or_none()

    sub_exp = subscription.expires_at.replace(tzinfo=None) if (subscription and subscription.expires_at) else None
    if not subscription or subscription.status != SubscriptionStatus.ACTIVE or not sub_exp or sub_exp <= now_naive:
        return PortalReconnectResponse(
            reconnected=False,
            provisioning_status="NOT_ACTIVE",
            message="No active unexpired subscription found for this phone number or receipt."
        )

    # Validate MAC/Device ownership context
    if subscription.device_id:
        if not request_device or subscription.device_id != request_device.id:
            return PortalReconnectResponse(
                reconnected=False,
                provisioning_status="DEVICE_MISMATCH",
                message="Active subscription belongs to a different device MAC address."
            )
    elif request_device:
        # Bind device to subscription if previously missing
        subscription.device_id = request_device.id
        await db.commit()

    # Validate Router context if specified
    if router_obj and subscription.router_id and subscription.router_id != router_obj.id:
        return PortalReconnectResponse(
            reconnected=False,
            provisioning_status="ROUTER_MISMATCH",
            message="Active subscription belongs to a different hotspot router."
        )

    # Load package details
    pkg_res = await db.execute(select(Package).where(Package.id == subscription.package_id))
    pkg = pkg_res.scalar_one_or_none()

    # Re-provision router
    prov_engine = ProvisioningEngine(db)
    prov_ok = await prov_engine.provision_subscription(subscription.id)

    return PortalReconnectResponse(
        reconnected=True,
        subscription_id=subscription.id,
        package_name=pkg.name if pkg else "Active Package",
        expires_at=subscription.expires_at,
        provisioning_status="PROVISIONED" if prov_ok else "PROVISIONING_FAILED",
        message="Active subscription found. Access restored!"
    )

@router.get("/status", response_model=PortalStatusResponse)
async def get_portal_status(
    subscription_id: Optional[uuid.UUID] = Query(None),
    mac_address: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """Public connection and subscription status endpoint for status.html."""
    subscription = None
    now_naive = datetime.utcnow()

    request_device = None
    if mac_address:
        d_res = await db.execute(select(Device).where(Device.mac_address == mac_address.upper()))
        request_device = d_res.scalar_one_or_none()

    if subscription_id:
        s_res = await db.execute(select(Subscription).where(Subscription.id == subscription_id))
        subscription = s_res.scalar_one_or_none()
        # Verify MAC binding if mac_address was provided alongside subscription_id
        if subscription and request_device and subscription.device_id:
            if subscription.device_id != request_device.id:
                return PortalStatusResponse(active=False)
    elif request_device:
        s_res = await db.execute(
            select(Subscription).where(
                Subscription.device_id == request_device.id,
                Subscription.status == SubscriptionStatus.ACTIVE,
                Subscription.expires_at > now_naive
            ).order_by(Subscription.expires_at.desc())
        )
        subscription = s_res.scalar_one_or_none()

    if not subscription:
        return PortalStatusResponse(active=False)

    pkg_res = await db.execute(select(Package).where(Package.id == subscription.package_id))
    pkg = pkg_res.scalar_one_or_none()

    dev_res = await db.execute(select(Device).where(Device.id == subscription.device_id)) if subscription.device_id else None
    dev = dev_res.scalar_one_or_none() if dev_res else None

    sub_exp = subscription.expires_at.replace(tzinfo=None) if subscription.expires_at else None
    is_active = (subscription.status == SubscriptionStatus.ACTIVE and sub_exp and sub_exp > now_naive)

    # Anonymize phone for public status endpoint to prevent PII exposure
    cust_res = await db.execute(select(Customer).where(Customer.id == subscription.customer_id))
    cust = cust_res.scalar_one_or_none()
    masked_phone = None
    if cust and cust.phone_number:
        p = cust.phone_number
        masked_phone = p[:4] + "****" + p[-3:] if len(p) >= 7 else "****"

    return PortalStatusResponse(
        active=is_active,
        subscription_id=subscription.id,
        customer_phone=masked_phone,
        package_name=pkg.name if pkg else None,
        started_at=subscription.started_at,
        expires_at=subscription.expires_at,
        speed_limit=pkg.speed_limit if pkg else None,
        data_limit=subscription.data_limit,
        data_used=subscription.data_used,
        provisioning_status=subscription.provisioning_status,
        mac_address=dev.mac_address if dev else None
    )
