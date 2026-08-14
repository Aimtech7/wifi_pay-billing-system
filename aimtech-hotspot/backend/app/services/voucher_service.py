import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.voucher import Voucher, VoucherStatus
from app.db.models.package import Package
from app.db.models.customer import Customer
from app.db.models.device import Device
from app.db.models.subscription import Subscription, SubscriptionStatus
from app.db.models.router import Router
from app.services.router_service import MockRouterService

class VoucherException(Exception):
    def __init__(self, message: str, code: str = "VOUCHER_ERROR"):
        super().__init__(message)
        self.message = message
        self.code = code

class VoucherService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.router_service = MockRouterService()

    async def generate_batch(
        self,
        package_id: str,
        quantity: int,
        created_by_admin_id: Optional[str] = None,
        custom_batch_prefix: str = "AIM"
    ) -> Dict[str, Any]:
        """Generates a batch of prepaid vouchers with unique cryptographic codes."""
        p_res = await self.db.execute(select(Package).where(Package.id == package_id))
        package = p_res.scalar_one_or_none()
        if not package:
            raise VoucherException("Package not found", code="PACKAGE_NOT_FOUND")

        batch_id = f"BATCH-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        generated_vouchers: List[Voucher] = []
        codes: List[str] = []

        for _ in range(quantity):
            raw_code = f"{custom_batch_prefix}-{uuid.uuid4().hex[:4].upper()}-{uuid.uuid4().hex[:4].upper()}"
            voucher = Voucher(
                code=raw_code,
                package_id=package.id,
                batch_id=batch_id,
                status=VoucherStatus.GENERATED,
                created_by_admin_id=created_by_admin_id if isinstance(created_by_admin_id, uuid.UUID) else (uuid.UUID(str(created_by_admin_id)) if created_by_admin_id else None),
                expires_at=datetime.utcnow() + timedelta(days=90)
            )
            self.db.add(voucher)
            generated_vouchers.append(voucher)
            codes.append(raw_code)

        await self.db.commit()

        return {
            "batch_id": batch_id,
            "quantity": quantity,
            "package_id": str(package.id),
            "package_name": package.name,
            "vouchers": codes,
            "created_at": datetime.utcnow().isoformat()
        }

    async def redeem_voucher(
        self,
        code: str,
        mac_address: str,
        router_identifier: str = "TEST-ROUTER-001",
        phone_number: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Redeems a prepaid voucher code with pessimistic row locking (with_for_update)
        on databases supporting SELECT FOR UPDATE (PostgreSQL).
        """
        code_clean = code.strip().upper()
        mac_clean = mac_address.strip().upper()

        stmt = select(Voucher).where(Voucher.code == code_clean)
        if self.db.bind and self.db.bind.dialect.name != "sqlite":
            stmt = stmt.with_for_update()

        res = await self.db.execute(stmt)
        voucher = res.scalar_one_or_none()

        if not voucher:
            raise VoucherException("Invalid voucher code", code="VOUCHER_NOT_FOUND")

        if voucher.status != VoucherStatus.ACTIVE and voucher.status != VoucherStatus.GENERATED:
            raise VoucherException(f"Voucher code has already been {voucher.status.lower()}", code="VOUCHER_UNAVAILABLE")

        if voucher.expires_at and voucher.expires_at < datetime.utcnow():
            voucher.status = VoucherStatus.EXPIRED
            await self.db.commit()
            raise VoucherException("Voucher code has expired", code="VOUCHER_EXPIRED")

        r_res = await self.db.execute(select(Router).where(Router.router_identifier == router_identifier))
        router = r_res.scalar_one_or_none()

        # Customer & Device setup
        v_phone = phone_number or f"254700{uuid.uuid4().hex[:6]}"
        c_res = await self.db.execute(select(Customer).where(Customer.phone_number == v_phone))
        customer = c_res.scalar_one_or_none()
        if not customer:
            customer = Customer(
                phone_number=v_phone,
                name=f"Voucher User ({code_clean})",
                status="ACTIVE"
            )
            self.db.add(customer)
            await self.db.flush()

        d_res = await self.db.execute(select(Device).where(Device.mac_address == mac_clean))
        device = d_res.scalar_one_or_none()
        if not device:
            device = Device(
                mac_address=mac_clean,
                customer_id=customer.id
            )
            self.db.add(device)
            await self.db.flush()

        # Package duration
        p_res = await self.db.execute(select(Package).where(Package.id == voucher.package_id))
        package = p_res.scalar_one_or_none()

        if package:
            unit = package.duration_unit.upper()
            if unit == "MINUTES":
                duration = timedelta(minutes=package.duration)
            elif unit == "DAYS":
                duration = timedelta(days=package.duration)
            else:
                duration = timedelta(hours=package.duration)
        else:
            duration = timedelta(hours=1)
        now_utc = datetime.utcnow()
        expires_at = now_utc + duration

        subscription = Subscription(
            customer_id=customer.id,
            package_id=voucher.package_id,
            device_id=device.id,
            router_id=router.id if router else None,
            status=SubscriptionStatus.ACTIVE,
            started_at=now_utc,
            expires_at=expires_at
        )
        self.db.add(subscription)

        # Mark voucher used
        voucher.status = VoucherStatus.USED
        voucher.used_at = now_utc
        voucher.used_by_mac = mac_clean

        # Router Provisioning
        if router and package:
            await self.router_service.activate_user(
                router_id=router.router_identifier,
                mac_address=mac_clean,
                profile=package.name
            )

        await self.db.commit()

        return {
            "success": True,
            "voucher_code": voucher.code,
            "status": "ACTIVE",
            "subscription_id": str(subscription.id),
            "expires_at": expires_at.isoformat(),
            "mac_address": mac_clean,
            "package_name": package.name if package else "Standard Voucher Plan",
            "duration": package.duration if package else 1,
            "duration_unit": package.duration_unit if package else "HOURS"
        }
