import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.package import Package
from app.db.models.customer import Customer
from app.db.models.device import Device
from app.db.models.router import Router
from app.db.models.payment import Payment, PaymentStatus
from app.db.models.subscription import Subscription, SubscriptionStatus
from app.db.models.revenue_entry import RevenueEntry
from app.db.models.audit_log import AuditLog
from app.core.phone import normalize_kenyan_phone
from app.core.exceptions import AimtechException
from app.core.logging import logger
from app.services.payment import PaymentProvider, get_payment_provider
from app.services.router_service import RouterService, MockRouterService

class BillingException(AimtechException):
    def __init__(self, message: str, code: str = "BILLING_ERROR"):
        super().__init__(message=message, code=code)

class BillingService:
    def __init__(
        self,
        db: AsyncSession,
        payment_provider: Optional[PaymentProvider] = None,
        router_service: Optional[RouterService] = None
    ):
        self.db = db
        self.payment_provider = payment_provider or get_payment_provider()
        self.router_service = router_service or MockRouterService()

    async def _get_or_create_customer(self, phone_number: str) -> Customer:
        normalized_phone = normalize_kenyan_phone(phone_number)
        result = await self.db.execute(select(Customer).where(Customer.phone_number == normalized_phone))
        customer = result.scalar_one_or_none()

        if not customer:
            customer = Customer(
                phone_number=normalized_phone,
                status="ACTIVE"
            )
            self.db.add(customer)
            await self.db.flush()
            logger.info(f"Created new Customer record: {customer.id} ({normalized_phone})")

        return customer

    async def _get_or_create_device(self, mac_address: str, customer_id: uuid.UUID) -> Device:
        mac_clean = mac_address.upper().strip()
        result = await self.db.execute(select(Device).where(Device.mac_address == mac_clean))
        device = result.scalar_one_or_none()

        if not device:
            device = Device(
                mac_address=mac_clean,
                customer_id=customer_id
            )
            self.db.add(device)
            await self.db.flush()
        elif device.customer_id != customer_id:
            device.customer_id = customer_id
            await self.db.flush()

        return device

    async def initiate_payment(
        self,
        phone_number: str,
        package_id: str,
        mac_address: str,
        router_identifier: str = "TEST-ROUTER-001"
    ) -> Dict[str, Any]:
        """
        Initiates a payment for a WiFi package.
        Server-side price authority: Price is fetched strictly from database.
        """
        # 1. Phone number validation
        normalized_phone = normalize_kenyan_phone(phone_number)

        # 2. Package validation & price authority
        try:
            pkg_uuid = package_id if isinstance(package_id, uuid.UUID) else uuid.UUID(str(package_id))
        except (ValueError, TypeError, AttributeError):
            raise BillingException("Invalid package ID format", code="INVALID_PACKAGE_ID")

        result = await self.db.execute(select(Package).where(and_(Package.id == pkg_uuid, Package.is_active == True)))
        package = result.scalar_one_or_none()
        if not package:
            raise BillingException("Requested package does not exist or is inactive", code="PACKAGE_NOT_FOUND")

        # 3. Router resolution
        result = await self.db.execute(select(Router).where(Router.router_identifier == router_identifier))
        router = result.scalar_one_or_none()

        # 4. Resolve customer & device
        customer = await self._get_or_create_customer(normalized_phone)
        device = await self._get_or_create_device(mac_address, customer.id)

        # 5. Idempotency Key
        idempotency_key = f"IDEM_{uuid.uuid4().hex}"

        # 6. Initiate STK Push via active PaymentProvider
        provider_resp = await self.payment_provider.initiate_stk_push(
            phone_number=normalized_phone,
            amount=float(package.price),
            package_id=str(package.id),
            customer_id=str(customer.id)
        )

        if not provider_resp.success:
            raise BillingException(
                message=provider_resp.failure_reason or "Payment initiation failed",
                code="STK_INIT_FAILED"
            )

        # 7. Create Payment record (State: PENDING)
        payment = Payment(
            customer_id=customer.id,
            package_id=package.id,
            device_id=device.id,
            router_id=router.id if router else None,
            amount=package.price,
            currency=package.currency,
            phone_number=normalized_phone,
            status=PaymentStatus.PENDING,
            provider="MPESA" if self.payment_provider.__class__.__name__ == "MpesaDarajaProvider" else "MOCK",
            checkout_request_id=provider_resp.checkout_request_id,
            merchant_request_id=provider_resp.merchant_request_id,
            provider_reference=provider_resp.provider_reference,
            idempotency_key=idempotency_key,
            provisioning_status="NOT_PROVISIONED"
        )

        self.db.add(payment)
        await self.db.commit()
        await self.db.refresh(payment)

        logger.info(f"Payment initiated: ID={payment.id}, Amount=KES {payment.amount}, CheckoutID={payment.checkout_request_id}")

        return {
            "payment_id": str(payment.id),
            "checkout_request_id": payment.checkout_request_id,
            "amount": float(payment.amount),
            "currency": payment.currency,
            "status": payment.status,
            "package_name": package.name,
            "customer_phone": normalized_phone,
            "message": "STK push initiated. Please enter M-Pesa PIN on your phone."
        }

    async def process_payment_status(
        self,
        checkout_request_id: str,
        status: str,
        transaction_reference: Optional[str] = None,
        failure_reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Idempotent Payment Callback / Webhook Processor.
        Updates payment state, recognizes revenue, and provisions customer subscription.
        """
        result = await self.db.execute(select(Payment).where(Payment.checkout_request_id == checkout_request_id))
        payment = result.scalar_one_or_none()

        if not payment:
            raise BillingException(f"No payment record found for CheckoutRequestID '{checkout_request_id}'", code="PAYMENT_NOT_FOUND")

        # IDEMPOTENCY CHECK: If payment is already finalized SUCCESS, return immediately without duplicate processing
        if payment.status == PaymentStatus.SUCCESS:
            logger.warning(f"[IDEMPOTENCY] Payment '{payment.id}' is already finalized SUCCESS. Skipping duplicate processing.")
            return {
                "payment_id": str(payment.id),
                "status": payment.status,
                "already_processed": True
            }

        payment.updated_at = datetime.utcnow()

        if status == PaymentStatus.SUCCESS:
            payment.status = PaymentStatus.SUCCESS
            payment.transaction_reference = transaction_reference or payment.transaction_reference
            payment.completed_at = datetime.utcnow()

            if not payment.customer_id:
                customer = await self._get_or_create_customer(payment.phone_number)
                payment.customer_id = customer.id

            # 1. Create Revenue Entry inside same DB Transaction
            existing_rev = await self.db.execute(select(RevenueEntry).where(RevenueEntry.payment_id == payment.id))
            if not existing_rev.scalar_one_or_none():
                revenue_entry = RevenueEntry(
                    payment_id=payment.id,
                    customer_id=payment.customer_id,
                    package_id=payment.package_id,
                    router_id=payment.router_id,
                    amount=payment.amount,
                    currency=payment.currency,
                    source="HOTSPOT_PACKAGE",
                    recognized_at=datetime.utcnow()
                )
                self.db.add(revenue_entry)

            # 2. Activate Subscription
            subscription = await self.activate_subscription(
                customer_id=payment.customer_id,
                package_id=payment.package_id,
                payment_id=payment.id,
                device_id=payment.device_id,
                router_id=payment.router_id
            )

            payment.provisioning_status = subscription.provisioning_status
            logger.info(f"Payment SUCCESS for CheckoutID '{checkout_request_id}'. Subscription ID: {subscription.id}")

        else:
            payment.status = status
            payment.failure_reason = failure_reason or f"Payment marked as {status}"
            logger.info(f"Payment {status} for CheckoutID '{checkout_request_id}'")

        await self.db.commit()
        await self.db.refresh(payment)

        return {
            "payment_id": str(payment.id),
            "status": payment.status,
            "already_processed": False
        }

    async def activate_subscription(
        self,
        customer_id: uuid.UUID,
        package_id: uuid.UUID,
        payment_id: Optional[uuid.UUID] = None,
        device_id: Optional[uuid.UUID] = None,
        router_id: Optional[uuid.UUID] = None
    ) -> Subscription:
        """
        Creates and provisions a subscription with PACKAGE STACKING policy support.
        If customer has an existing ACTIVE subscription, extends expires_at from existing expiration.
        """
        # Fetch package details
        pkg_res = await self.db.execute(select(Package).where(Package.id == package_id))
        package = pkg_res.scalar_one_or_none()
        if not package:
            raise BillingException("Package not found for subscription activation", code="PACKAGE_NOT_FOUND")

        # Calculate duration timedelta
        unit = package.duration_unit.upper()
        if unit == "MINUTES":
            duration_delta = timedelta(minutes=package.duration)
        elif unit == "DAYS":
            duration_delta = timedelta(days=package.duration)
        else:  # HOURS default
            duration_delta = timedelta(hours=package.duration)

        # PACKAGE STACKING CHECK: Look for active existing subscription for this customer
        active_sub_res = await self.db.execute(
            select(Subscription).where(
                and_(
                    Subscription.customer_id == customer_id,
                    Subscription.status == SubscriptionStatus.ACTIVE,
                    Subscription.expires_at > datetime.utcnow()
                )
            ).order_by(Subscription.expires_at.desc())
        )
        existing_active_sub = active_sub_res.scalars().first()

        now_utc = datetime.utcnow()
        if existing_active_sub:
            # Queue/Extend after existing expiration
            started_at = existing_active_sub.expires_at
            expires_at = started_at + duration_delta
            logger.info(f"[PACKAGE STACKING] Customer {customer_id} has active subscription ending at {started_at}. Extended to {expires_at}")
        else:
            started_at = now_utc
            expires_at = started_at + duration_delta

        subscription = Subscription(
            customer_id=customer_id,
            package_id=package_id,
            payment_id=payment_id,
            device_id=device_id,
            router_id=router_id,
            status=SubscriptionStatus.ACTIVE,
            started_at=started_at,
            expires_at=expires_at,
            data_limit=package.data_limit,
            data_used=0,
            provisioning_status="PROVISIONING_PENDING"
        )
        self.db.add(subscription)
        await self.db.flush()

        # Provision User Access via RouterService
        device_mac = "AA:BB:CC:DD:EE:FF"
        router_identifier = "TEST-ROUTER-001"

        if device_id:
            dev_res = await self.db.execute(select(Device).where(Device.id == device_id))
            dev = dev_res.scalar_one_or_none()
            if dev:
                device_mac = dev.mac_address

        if router_id:
            r_res = await self.db.execute(select(Router).where(Router.id == router_id))
            r = r_res.scalar_one_or_none()
            if r:
                router_identifier = r.router_identifier

        try:
            target_router = r if r else router_identifier
            provision_ok = await self.router_service.activate_user(
                router=target_router,
                mac_address=device_mac,
                profile=package.name
            )
            if provision_ok:
                subscription.provisioning_status = "PROVISIONED"
            else:
                subscription.provisioning_status = "PROVISIONING_FAILED"
        except Exception as e:
            logger.error(f"Router provisioning exception: {str(e)}")
            subscription.provisioning_status = "PROVISIONING_FAILED"

        return subscription
