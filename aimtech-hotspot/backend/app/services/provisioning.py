import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.logging import logger
from app.db.models.subscription import Subscription, SubscriptionStatus
from app.db.models.package import Package
from app.db.models.router import Router
from app.db.models.device import Device
from app.db.models.customer import Customer
from app.services.router_service import get_router_service

class ProvisioningEngine:
    """Orchestrates network enforcement, profile creation, and provisioning retry tasks."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.router_service = get_router_service()

    def generate_profile_name(self, package: Package) -> str:
        """Generates deterministic, safe RouterOS profile name (e.g. 'AIM-24H-10M')."""
        unit = package.duration_unit[0].upper() if package.duration_unit else "H"
        duration_str = f"{package.duration}{unit}"
        speed_str = (package.speed_limit or "UNLIMITED").replace("/", "M").replace(" ", "").upper()
        return f"AIM-{duration_str}-{speed_str}"[:30]

    async def provision_subscription(self, subscription_id: uuid.UUID) -> bool:
        """
        Provisions active subscription on target MikroTik router.
        If router communication fails, sets provisioning_status='PROVISIONING_FAILED' for retry.
        """
        stmt = (
            select(Subscription)
            .where(Subscription.id == subscription_id)
        )
        res = await self.db.execute(stmt)
        subscription = res.scalar_one_or_none()
        if not subscription or subscription.status != SubscriptionStatus.ACTIVE:
            logger.warning(f"[PROVISIONING] Subscription '{subscription_id}' is not ACTIVE. Skipping.")
            return False

        # Load relationships
        pkg_res = await self.db.execute(select(Package).where(Package.id == subscription.package_id))
        package = pkg_res.scalar_one_or_none()

        router = None
        if subscription.router_id:
            r_res = await self.db.execute(select(Router).where(Router.id == subscription.router_id))
            router = r_res.scalar_one_or_none()

        device = None
        if subscription.device_id:
            d_res = await self.db.execute(select(Device).where(Device.id == subscription.device_id))
            device = d_res.scalar_one_or_none()

        cust_res = await self.db.execute(select(Customer).where(Customer.id == subscription.customer_id))
        customer = cust_res.scalar_one_or_none()

        profile_name = self.generate_profile_name(package) if package else "AIM-DEFAULT"
        rate_limit = package.speed_limit if package else None

        target_router = router or "DEFAULT"
        mac_address = device.mac_address if device else None
        username = customer.phone_number if customer else f"user_{subscription.customer_id}"

        try:
            # 1. Ensure Hotspot User Profile exists on router with rate limit
            await self.router_service.ensure_profile(
                router=target_router,
                profile_name=profile_name,
                rate_limit=rate_limit
            )

            # 2. Activate user / MAC access
            if mac_address:
                await self.router_service.activate_user(
                    router=target_router,
                    mac_address=mac_address,
                    profile=profile_name,
                    username=username
                )
            else:
                await self.router_service.create_user(
                    router=target_router,
                    username=username,
                    password=username,
                    profile=profile_name
                )

            subscription.provisioning_status = "PROVISIONED"
            await self.db.commit()
            logger.info(f"[PROVISIONING] Successfully provisioned subscription '{subscription_id}' on router.")
            return True

        except Exception as e:
            subscription.provisioning_status = "PROVISIONING_FAILED"
            await self.db.commit()
            logger.error(f"[PROVISIONING] Failed to provision subscription '{subscription_id}': {str(e)}")
            return False

    async def deprovision_subscription(self, subscription_id: uuid.UUID) -> bool:
        """Deactivates and disconnects customer access when subscription expires or is cancelled."""
        res = await self.db.execute(select(Subscription).where(Subscription.id == subscription_id))
        subscription = res.scalar_one_or_none()
        if not subscription:
            return False

        router = None
        if subscription.router_id:
            r_res = await self.db.execute(select(Router).where(Router.id == subscription.router_id))
            router = r_res.scalar_one_or_none()

        device = None
        if subscription.device_id:
            d_res = await self.db.execute(select(Device).where(Device.id == subscription.device_id))
            device = d_res.scalar_one_or_none()

        cust_res = await self.db.execute(select(Customer).where(Customer.id == subscription.customer_id))
        customer = cust_res.scalar_one_or_none()

        target_router = router or "DEFAULT"
        mac_address = device.mac_address if device else None
        username = customer.phone_number if customer else None

        try:
            await self.router_service.deactivate_user(
                router=target_router,
                mac_address=mac_address,
                username=username
            )
            subscription.provisioning_status = "DEPROVISIONED"
            await self.db.commit()
            logger.info(f"[PROVISIONING] Successfully deprovisioned subscription '{subscription_id}'.")
            return True
        except Exception as e:
            logger.error(f"[PROVISIONING] Failed to deprovision subscription '{subscription_id}': {str(e)}")
            return False

    async def retry_failed_provisioning(self) -> Dict[str, Any]:
        """Retries provisioning for all active subscriptions with 'PROVISIONING_FAILED' or 'PROVISIONING_PENDING' status."""
        stmt = select(Subscription).where(
            Subscription.status == SubscriptionStatus.ACTIVE,
            Subscription.provisioning_status.in_(["PROVISIONING_FAILED", "PROVISIONING_PENDING"])
        )
        res = await self.db.execute(stmt)
        failed_subs = res.scalars().all()

        retried_count = 0
        succeeded_count = 0

        for sub in failed_subs:
            retried_count += 1
            if await self.provision_subscription(sub.id):
                succeeded_count += 1

        return {
            "total_retried": retried_count,
            "total_succeeded": succeeded_count,
            "total_remaining_failed": retried_count - succeeded_count
        }

    async def reconcile_router_state(self, router_id: uuid.UUID) -> Dict[str, Any]:
        """Reconciles database active subscriptions against active sessions on MikroTik router."""
        r_res = await self.db.execute(select(Router).where(Router.id == router_id))
        router = r_res.scalar_one_or_none()
        if not router:
            return {"error": "Router not found"}

        # Fetch active DB subscriptions for this router
        sub_res = await self.db.execute(
            select(Subscription).where(
                Subscription.router_id == router_id,
                Subscription.status == SubscriptionStatus.ACTIVE
            )
        )
        active_subs = sub_res.scalars().all()
        active_sub_ids = [str(s.id) for s in active_subs]

        # Collect active customer phones and MAC addresses
        active_phones = set()
        active_macs = set()
        for sub in active_subs:
            if sub.customer_id:
                c_res = await self.db.execute(select(Customer).where(Customer.id == sub.customer_id))
                cust = c_res.scalar_one_or_none()
                if cust and cust.phone_number:
                    active_phones.add(cust.phone_number)
            if sub.device_id:
                d_res = await self.db.execute(select(Device).where(Device.id == sub.device_id))
                dev = d_res.scalar_one_or_none()
                if dev and dev.mac_address:
                    active_macs.add(dev.mac_address.upper())

        # Query router active sessions
        router_sessions = await self.router_service.get_active_users(router)

        # 1. Re-provision failed DB subscriptions
        reconciled = 0
        for sub in active_subs:
            if sub.provisioning_status == "PROVISIONING_FAILED":
                if await self.provision_subscription(sub.id):
                    reconciled += 1

        # 2. Disconnect orphan router sessions not in active DB subscriptions
        orphan_disconnected = 0
        for sess in router_sessions:
            s_user = sess.get("username")
            s_mac = (sess.get("mac_address") or "").upper()
            is_valid_user = s_user and s_user in active_phones
            is_valid_mac = s_mac and s_mac in active_macs
            if not is_valid_user and not is_valid_mac:
                logger.info(f"[PROVISIONING RECONCILE] Disconnecting orphan router session user='{s_user}', mac='{s_mac}'")
                await self.router_service.disconnect_user(router, mac_address=s_mac or None, username=s_user or None)
                orphan_disconnected += 1

        return {
            "router_id": str(router_id),
            "db_active_subscriptions": len(active_subs),
            "router_active_sessions": len(router_sessions),
            "reconciled_subscriptions": reconciled,
            "disconnected_orphan_sessions": orphan_disconnected
        }
