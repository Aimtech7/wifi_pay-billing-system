import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.logging import logger
from app.db.models.router import Router
from app.services.router_service import get_router_service

class RouterHealthService:
    """Service for checking router connectivity, health metrics, and heartbeats."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.router_service = get_router_service()

    async def check_router_health(self, router_id: uuid.UUID) -> Dict[str, Any]:
        """Checks and updates health status for a specific router."""
        res = await self.db.execute(select(Router).where(Router.id == router_id))
        router = res.scalar_one_or_none()
        if not router:
            return {"error": "Router not found", "status": "UNKNOWN"}

        health = await self.router_service.get_router_health(router)
        status = health.get("status", "OFFLINE")

        now_utc = datetime.now(timezone.utc)
        router.status = status
        router.updated_at = now_utc
        if status == "ONLINE":
            router.last_seen = now_utc
            router.ros_version = health.get("ros_version", router.ros_version)
            router.cpu_load = health.get("cpu_load", router.cpu_load)
            router.memory_usage = health.get("memory_usage", router.memory_usage)
            router.uptime = health.get("uptime", router.uptime)
            router.total_hotspot_users = health.get("active_hotspot_users", 0)

        await self.db.commit()
        await self.db.refresh(router)

        return {
            "router_id": str(router.id),
            "name": router.name,
            "router_identifier": router.router_identifier,
            "status": router.status,
            "last_seen": router.last_seen.isoformat() if router.last_seen else None,
            "ros_version": router.ros_version,
            "cpu_load": router.cpu_load,
            "memory_usage": router.memory_usage,
            "uptime": router.uptime,
            "active_hotspot_users": router.total_hotspot_users
        }

    async def process_heartbeat(
        self,
        router_identifier: str,
        api_secret: str,
        ros_version: Optional[str] = None,
        cpu_load: Optional[int] = None,
        memory_usage: Optional[int] = None,
        uptime: Optional[str] = None,
        active_hotspot_users: Optional[int] = None
    ) -> Dict[str, Any]:
        """Authenticates router heartbeat request and updates health metrics."""
        res = await self.db.execute(select(Router).where(Router.router_identifier == router_identifier))
        router = res.scalar_one_or_none()

        if not router:
            logger.warning(f"[HEARTBEAT] Unknown router identifier '{router_identifier}'")
            return {"success": False, "message": "Unknown router identifier"}

        # Secret authentication
        if router.api_secret and router.api_secret != api_secret:
            logger.warning(f"[HEARTBEAT] Invalid API secret for router '{router_identifier}'")
            return {"success": False, "message": "Unauthorized router secret"}

        router.status = "ONLINE"
        router.last_seen = datetime.now(timezone.utc)
        if ros_version:
            router.ros_version = ros_version
        if cpu_load is not None:
            router.cpu_load = cpu_load
        if memory_usage is not None:
            router.memory_usage = memory_usage
        if uptime:
            router.uptime = uptime
        if active_hotspot_users is not None:
            router.total_hotspot_users = active_hotspot_users

        await self.db.commit()
        await self.db.refresh(router)

        logger.info(f"[HEARTBEAT] Router '{router_identifier}' successfully updated heartbeat.")
        return {
            "success": True,
            "router_id": str(router.id),
            "status": router.status,
            "last_seen": router.last_seen.isoformat()
        }
