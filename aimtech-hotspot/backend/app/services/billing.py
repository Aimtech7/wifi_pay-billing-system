import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.models.customer import Customer
from app.db.models.device import Device
from app.db.models.package import Package
from app.db.models.router import Router
from app.db.models.payment import Payment
from app.db.models.subscription import Subscription
from app.db.models.session import UserSession
from app.db.models.voucher import Voucher
from app.core.exceptions import PackageNotFoundException, RouterNotFoundException, PaymentProcessingException, InvalidVoucherException
from app.services.payment import payment_provider
from app.services.router_service import router_service
from app.core.logging import logger

class BillingService:
    """Authoritative Billing Engine Service handling subscriptions, payment initiation, and activation."""

    @staticmethod
    async def get_or_create_customer(db: AsyncSession, phone_number: str) -> Customer:
        """Resolve or create customer by phone number."""
        stmt = select(Customer).where(Customer.phone_number == phone_number)
        result = await db.execute(stmt)
        customer = result.scalar_one_or_none()

        if not customer:
            customer = Customer(phone_number=phone_number)
            db.add(customer)
            await db.flush()
        return customer

    @staticmethod
    async def get_or_create_device(db: AsyncSession, mac_address: str, customer_id: Optional[uuid.UUID] = None) -> Device:
        """Resolve or create device record by MAC address."""
        stmt = select(Device).where(Device.mac_address == mac_address)
        result = await db.execute(stmt)
        device = result.scalar_one_or_none()

        if not device:
            device = Device(mac_address=mac_address, customer_id=customer_id)
            db.add(device)
            await db.flush()
        elif customer_id and not device.customer_id:
            device.customer_id = customer_id
            device.last_seen = datetime.utcnow()
            await db.flush()
        return device

    @staticmethod
    async def initiate_payment(
        db: AsyncSession,
        package_id: uuid.UUID,
        phone_number: str,
        mac_address: str,
        router_identifier: str = "TEST-ROUTER-001"
    ) -> Dict[str, Any]:
        """
        Initiates an M-Pesa payment STK push.
        CRITICAL SECURITY RULE: The package price and duration are strictly retrieved from DB.
        """
        # 1. Server-side Package Price Lookup
        stmt_pkg = select(Package).where(Package.id == package_id, Package.is_active == True)
        res_pkg = await db.execute(stmt_pkg)
        package = res_pkg.scalar_one_or_none()
        if not package:
            raise PackageNotFoundException()

        # 2. Router Lookup
        stmt_rtr = select(Router).where(Router.router_identifier == router_identifier)
        res_rtr = await db.execute(stmt_rtr)
        router = res_rtr.scalar_one_or_none()
        if not router:
            # Fallback for dev/testing mock router
            router = Router(name="Default Test Router", router_identifier=router_identifier)
            db.add(router)
            await db.flush()

        # 3. Customer & Device Resolution
        customer = await BillingService.get_or_create_customer(db, phone_number)
        device = await BillingService.get_or_create_device(db, mac_address, customer.id)

        # 4. Initiate STK Push via Payment Provider Abstraction
        stk_res = await payment_provider.initiate_stk_push(
            phone_number=phone_number,
            amount=float(package.price),
            account_reference=f"WIFI-{mac_address[-4:]}",
            transaction_desc=f"Payment for {package.name}"
        )

        checkout_request_id = stk_res.get("CheckoutRequestID")

        # 5. Persist Payment Record in Database (State = PENDING)
        payment = Payment(
            customer_id=customer.id,
            package_id=package.id,
            device_id=device.id,
            router_id=router.id,
            amount=package.price,
            currency=package.currency,
            phone_number=phone_number,
            status="PENDING",
            provider="MOCK",
            checkout_request_id=checkout_request_id
        )
        db.add(payment)
        await db.commit()

        logger.info(f"[BILLING] Payment initiated ID={payment.id}, Amount={package.price} KES for Phone={phone_number}")

        return {
            "payment_id": payment.id,
            "checkout_request_id": checkout_request_id,
            "status": "PENDING",
            "message": "STK Push initiated successfully."
        }

    @staticmethod
    async def process_payment_status(db: AsyncSession, checkout_request_id: str) -> Payment:
        """Poll and update payment status, triggering subscription activation upon success."""
        stmt = select(Payment).where(Payment.checkout_request_id == checkout_request_id)
        result = await db.execute(stmt)
        payment = result.scalar_one_or_none()
        if not payment:
            raise PaymentProcessingException("Payment record not found")

        # Idempotency check: if already completed, return existing record
        if payment.status == "SUCCESS":
            return payment

        # Query Provider Status
        query_res = await payment_provider.query_stk_status(checkout_request_id)
        result_code = str(query_res.get("ResultCode", "1"))

        if result_code == "0":
            payment.status = "SUCCESS"
            payment.transaction_reference = query_res.get("MpesaReceiptNumber", f"REF-{uuid.uuid4().hex[:8]}")
            payment.completed_at = datetime.utcnow()

            # Activate Subscription
            await BillingService._activate_subscription(db, payment)
            await db.commit()
            logger.info(f"[BILLING] Payment SUCCESS for PaymentID={payment.id}, Ref={payment.transaction_reference}")

        elif result_code != "4002": # 4002 = pending
            payment.status = "FAILED"
            payment.failure_reason = query_res.get("ResultDesc", "Payment Failed")
            await db.commit()

        return payment

    @staticmethod
    async def _activate_subscription(db: AsyncSession, payment: Payment) -> Subscription:
        """Internal helper: Provision entitlement subscription and activate router access."""
        # Calculate Expiration Time
        package = await db.get(Package, payment.package_id)
        
        duration_minutes = package.duration
        if package.duration_unit == "HOURS":
            duration_minutes = package.duration * 60
        elif package.duration_unit == "DAYS":
            duration_minutes = package.duration * 60 * 24

        started_at = datetime.utcnow()
        expires_at = started_at + timedelta(minutes=duration_minutes)

        # Create Subscription Record
        subscription = Subscription(
            customer_id=payment.customer_id,
            package_id=payment.package_id,
            payment_id=payment.id,
            device_id=payment.device_id,
            router_id=payment.router_id,
            status="ACTIVE",
            started_at=started_at,
            expires_at=expires_at,
            data_limit=package.data_limit
        )
        db.add(subscription)
        await db.flush()

        # Resolve Device & Router for Mock/Physical Activation
        device = await db.get(Device, payment.device_id) if payment.device_id else None
        router = await db.get(Router, payment.router_id) if payment.router_id else None
        
        mac_addr = device.mac_address if device else "00:00:00:00:00:00"
        rtr_id = router.router_identifier if router else "TEST-ROUTER-001"

        # Trigger Router Activation Abstraction
        await router_service.activate_user(
            router_id=rtr_id,
            mac_address=mac_addr,
            profile=package.name
        )

        return subscription

    @staticmethod
    async def redeem_voucher(db: AsyncSession, code: str, mac_address: str, router_identifier: str) -> Subscription:
        """Validate and redeem a prepaid voucher code."""
        stmt = select(Voucher).where(Voucher.code == code, Voucher.status == "AVAILABLE")
        result = await db.execute(stmt)
        voucher = result.scalar_one_or_none()

        if not voucher:
            raise InvalidVoucherException("Voucher code is invalid or has already been used.")

        # Update Voucher Record
        voucher.status = "USED"
        voucher.used_by_mac = mac_address
        voucher.used_at = datetime.utcnow()

        # Create Customer & Device
        customer = await BillingService.get_or_create_customer(db, f"VOUCHER-{code}")
        device = await BillingService.get_or_create_device(db, mac_address, customer.id)
        
        # Package Lookup
        package = await db.get(Package, voucher.package_id)

        # Create Payment Audit Record for Voucher Redemption
        payment = Payment(
            customer_id=customer.id,
            package_id=package.id,
            device_id=device.id,
            amount=0.00,
            currency=package.currency,
            phone_number=customer.phone_number,
            status="SUCCESS",
            provider="VOUCHER",
            transaction_reference=f"VOUCHER-{code}",
            completed_at=datetime.utcnow()
        )
        db.add(payment)
        await db.flush()

        # Activate Subscription
        subscription = await BillingService._activate_subscription(db, payment)
        await db.commit()

        return subscription
