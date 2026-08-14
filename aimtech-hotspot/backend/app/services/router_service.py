import abc
from typing import Dict, Any, List, Optional
from app.core.logging import logger

class RouterService(abc.ABC):
    """Abstract Base Class for MikroTik Router Orchestration."""

    @abc.abstractmethod
    async def create_user(
        self,
        router_id: str,
        username: str,
        profile: str,
        uptime_limit: Optional[str] = None
    ) -> bool:
        """Create or provision user on hotspot router."""
        pass

    @abc.abstractmethod
    async def activate_user(self, router_id: str, mac_address: str, profile: str) -> bool:
        """Activate device access or MAC bypass."""
        pass

    @abc.abstractmethod
    async def deactivate_user(self, router_id: str, mac_address: str) -> bool:
        """Deactivate or remove user access."""
        pass

    @abc.abstractmethod
    async def disconnect_user(self, router_id: str, mac_address: str) -> bool:
        """Disconnect active session from router."""
        pass

    @abc.abstractmethod
    async def get_active_users(self, router_id: str) -> List[Dict[str, Any]]:
        """Retrieve active connected hotspot sessions."""
        pass

class MockRouterService(RouterService):
    """Mock Router Service for local testing without physical MikroTik hardware."""

    def __init__(self):
        self._active_sessions: Dict[str, Dict[str, Any]] = {}

    async def create_user(
        self,
        router_id: str,
        username: str,
        profile: str,
        uptime_limit: Optional[str] = None
    ) -> bool:
        logger.info(f"[MOCK ROUTER] Provisioned user {username} on router {router_id} with profile {profile}")
        return True

    async def activate_user(self, router_id: str, mac_address: str, profile: str) -> bool:
        logger.info(f"[MOCK ROUTER] Activated MAC bypass for {mac_address} on router {router_id} (Profile: {profile})")
        self._active_sessions[mac_address] = {
            "router_id": router_id,
            "mac_address": mac_address,
            "profile": profile,
            "status": "ACTIVE"
        }
        return True

    async def deactivate_user(self, router_id: str, mac_address: str) -> bool:
        logger.info(f"[MOCK ROUTER] Deactivated MAC {mac_address} on router {router_id}")
        self._active_sessions.pop(mac_address, None)
        return True

    async def disconnect_user(self, router_id: str, mac_address: str) -> bool:
        logger.info(f"[MOCK ROUTER] Disconnected session for MAC {mac_address} on router {router_id}")
        self._active_sessions.pop(mac_address, None)
        return True

    async def get_active_users(self, router_id: str) -> List[Dict[str, Any]]:
        return [sess for sess in self._active_sessions.values() if sess["router_id"] == router_id]

# Global Router Service Instance (Swap with MikroTikRouterService in Phase 4)
router_service: RouterService = MockRouterService()
