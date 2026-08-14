from datetime import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.subscription import Subscription, SubscriptionStatus
from app.db.models.device import Device
from app.db.models.router import Router
from app.core.logging import logger
from app.services.router_service import RouterService, get_router_service

class ExpirationEngine:
    def __init__(self, db: AsyncSession, router_service: Optional[RouterService] = None):
        self.db = db
        self.router_service = router_service or get_router_service()

    async def process_expired_subscriptions(self) -> Dict[str, Any]:
        """
        Scans for ACTIVE subscriptions where expires_at <= current_time_utc,
        marks them EXPIRED, and invokes RouterService deactivation.
        """
        now_utc = datetime.utcnow()
        result = await self.db.execute(
            select(Subscription).where(
                and_(
                    Subscription.status == SubscriptionStatus.ACTIVE,
                    Subscription.expires_at <= now_utc
                )
            )
        )
        expired_subs: List[Subscription] = result.scalars().all()
        processed_count = 0

        for sub in expired_subs:
            sub.status = SubscriptionStatus.EXPIRED
            sub.updated_at = now_utc

            # Resolve device MAC & router ID
            device_mac = "AA:BB:CC:DD:EE:FF"
            router_identifier = "TEST-ROUTER-001"
            r = None

            if sub.device_id:
                dev_res = await self.db.execute(select(Device).where(Device.id == sub.device_id))
                dev = dev_res.scalar_one_or_none()
                if dev:
                    device_mac = dev.mac_address

            if sub.router_id:
                r_res = await self.db.execute(select(Router).where(Router.id == sub.router_id))
                r = r_res.scalar_one_or_none()
                if r:
                    router_identifier = r.router_identifier

            try:
                target_router = r if r else router_identifier
                await self.router_service.disconnect_user(router=target_router, mac_address=device_mac)
                logger.info(f"Deactivated expired subscription {sub.id} for MAC {device_mac} on Router {router_identifier}")
            except Exception as e:
                logger.error(f"Error deactivating expired subscription {sub.id} on router: {str(e)}")

            processed_count += 1

        if processed_count > 0:
            await self.db.commit()
            logger.info(f"Processed {processed_count} expired subscriptions.")

        return {
            "processed_count": processed_count,
            "timestamp": now_utc.isoformat()
        }
