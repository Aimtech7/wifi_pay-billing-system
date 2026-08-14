import abc
from typing import Dict, Any, List, Optional, Union
from app.core.config import settings
from app.core.logging import logger
from app.db.models.router import Router
from app.services.routeros.base import RouterOSClient, RouterOSException
from app.services.routeros.rest_client import RouterOSRestClient
from app.services.routeros.native_client import RouterOSNativeClient

def resolve_router_target(router: Any = None, router_id: Any = None) -> Any:
    return router if router is not None else router_id

class RouterService(abc.ABC):
    """Abstract Base Class for MikroTik Router Orchestration."""

    @abc.abstractmethod
    async def create_user(
        self,
        router: Any = None,
        username: str = "",
        password: str = "",
        profile: str = "",
        uptime_limit: Optional[str] = None,
        bytes_limit: Optional[int] = None,
        mac_address: Optional[str] = None,
        comment: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        """Create or provision user on hotspot router."""
        pass

    @abc.abstractmethod
    async def activate_user(
        self,
        router: Any = None,
        mac_address: str = "",
        profile: str = "",
        username: Optional[str] = None,
        ip_address: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        """Activate device access or MAC bypass."""
        pass

    @abc.abstractmethod
    async def deactivate_user(
        self,
        router: Any = None,
        mac_address: Optional[str] = None,
        username: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        """Deactivate or remove user access."""
        pass

    @abc.abstractmethod
    async def disconnect_user(
        self,
        router: Any = None,
        mac_address: Optional[str] = None,
        username: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        """Disconnect active session from router."""
        pass

    @abc.abstractmethod
    async def get_active_users(self, router: Any = None, router_id: Any = None) -> List[Dict[str, Any]]:
        """Retrieve active connected hotspot sessions."""
        pass

    @abc.abstractmethod
    async def get_router_health(self, router: Any = None, router_id: Any = None) -> Dict[str, Any]:
        """Fetch router health status, CPU, memory, version, and uptime."""
        pass

    @abc.abstractmethod
    async def test_connection(self, router: Any = None, router_id: Any = None) -> Dict[str, Any]:
        """Test API connectivity and credentials."""
        pass

    @abc.abstractmethod
    async def ensure_profile(
        self,
        router: Any = None,
        profile_name: str = "",
        rate_limit: Optional[str] = None,
        shared_users: int = 1,
        router_id: Any = None
    ) -> Dict[str, Any]:
        """Create or update HotSpot User Profile on router."""
        pass


class MockRouterService(RouterService):
    """Mock Router Service for local testing without physical MikroTik hardware."""

    def __init__(self):
        self._active_sessions: Dict[str, Dict[str, Any]] = {}
        self._users: Dict[str, Dict[str, Any]] = {}
        self._profiles: Dict[str, Dict[str, Any]] = {}

    def _get_router_id(self, router: Any = None, router_id: Any = None) -> str:
        target = resolve_router_target(router, router_id)
        if isinstance(target, str):
            return target
        elif isinstance(target, dict):
            return str(target.get("id") or target.get("router_identifier") or "MOCK-ROUTER-001")
        elif hasattr(target, "router_identifier"):
            return str(target.router_identifier or getattr(target, "id", "MOCK-ROUTER-001"))
        return "MOCK-ROUTER-001"

    async def create_user(
        self,
        router: Any = None,
        username: str = "",
        password: str = "",
        profile: str = "",
        uptime_limit: Optional[str] = None,
        bytes_limit: Optional[int] = None,
        mac_address: Optional[str] = None,
        comment: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        r_id = self._get_router_id(router, router_id)
        self._users[username] = {
            "router_id": r_id,
            "username": username,
            "profile": profile,
            "uptime_limit": uptime_limit,
            "bytes_limit": bytes_limit,
            "mac_address": mac_address,
            "comment": comment
        }
        logger.info(f"[MOCK ROUTER] Provisioned user '{username}' on router {r_id} with profile '{profile}'")
        return True

    async def activate_user(
        self,
        router: Any = None,
        mac_address: str = "",
        profile: str = "",
        username: Optional[str] = None,
        ip_address: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        r_id = self._get_router_id(router, router_id)
        key = mac_address or username or "unknown"
        self._active_sessions[key] = {
            "router_id": r_id,
            "mac_address": mac_address,
            "username": username,
            "ip_address": ip_address,
            "profile": profile,
            "status": "ACTIVE"
        }
        logger.info(f"[MOCK ROUTER] Activated user access for MAC '{mac_address}' (User: {username}) on router {r_id}")
        return True

    async def deactivate_user(
        self,
        router: Any = None,
        mac_address: Optional[str] = None,
        username: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        r_id = self._get_router_id(router, router_id)
        if mac_address:
            self._active_sessions.pop(mac_address, None)
        if username:
            self._users.pop(username, None)
            self._active_sessions.pop(username, None)
        logger.info(f"[MOCK ROUTER] Deactivated user '{username or mac_address}' on router {r_id}")
        return True

    async def disconnect_user(
        self,
        router: Any = None,
        mac_address: Optional[str] = None,
        username: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        r_id = self._get_router_id(router, router_id)
        key = mac_address or username
        if key:
            self._active_sessions.pop(key, None)
        logger.info(f"[MOCK ROUTER] Disconnected session for '{key}' on router {r_id}")
        return True

    async def get_active_users(self, router: Any = None, router_id: Any = None) -> List[Dict[str, Any]]:
        r_id = self._get_router_id(router, router_id)
        return [sess for sess in self._active_sessions.values() if sess["router_id"] == r_id]

    async def get_router_health(self, router: Any = None, router_id: Any = None) -> Dict[str, Any]:
        r_id = self._get_router_id(router, router_id)
        active_list = await self.get_active_users(router, router_id)
        return {
            "router_id": r_id,
            "status": "ONLINE",
            "ros_version": "7.15.2",
            "cpu_load": 4,
            "memory_usage": 32,
            "uptime": "12d 04:32:10",
            "active_hotspot_users": len(active_list)
        }

    async def test_connection(self, router: Any = None, router_id: Any = None) -> Dict[str, Any]:
        r_id = self._get_router_id(router, router_id)
        return {
            "success": True,
            "router_id": r_id,
            "message": "Mock Router connection test passed successfully",
            "latency_ms": 1.2
        }

    async def ensure_profile(
        self,
        router: Any = None,
        profile_name: str = "",
        rate_limit: Optional[str] = None,
        shared_users: int = 1,
        router_id: Any = None
    ) -> Dict[str, Any]:
        r_id = self._get_router_id(router, router_id)
        self._profiles[profile_name] = {
            "name": profile_name,
            "rate_limit": rate_limit,
            "shared_users": shared_users,
            "router_id": r_id
        }
        logger.info(f"[MOCK ROUTER] Ensured profile '{profile_name}' (rate-limit: {rate_limit}) on router {r_id}")
        return self._profiles[profile_name]


class MikroTikRouterService(RouterService):
    """Production MikroTik RouterOS Integration Service delegating to REST/Native drivers."""

    def _create_client(self, router: Any = None, router_id: Any = None) -> RouterOSClient:
        target = resolve_router_target(router, router_id)
        if isinstance(target, str) or target is None:
            host = settings.MIKROTIK_HOST
            port = settings.MIKROTIK_PORT
            protocol = "REST"
            username = settings.MIKROTIK_USERNAME
            password = settings.MIKROTIK_PASSWORD
            use_ssl = settings.MIKROTIK_USE_SSL
        elif isinstance(target, dict):
            host = target.get("management_ip") or target.get("host") or settings.MIKROTIK_HOST
            port = target.get("management_port") or target.get("port") or settings.MIKROTIK_PORT
            protocol = target.get("api_protocol") or "REST"
            username = target.get("api_username") or settings.MIKROTIK_USERNAME
            password = target.get("api_password") or settings.MIKROTIK_PASSWORD
            use_ssl = target.get("use_ssl", settings.MIKROTIK_USE_SSL)
        else:
            host = getattr(target, "management_ip", None) or getattr(target, "host", None) or settings.MIKROTIK_HOST
            port = getattr(target, "management_port", None) or getattr(target, "port", None) or settings.MIKROTIK_PORT
            protocol = getattr(target, "api_protocol", "REST") or "REST"
            username = getattr(target, "api_username", None) or settings.MIKROTIK_USERNAME
            password = getattr(target, "api_password", None) or settings.MIKROTIK_PASSWORD
            use_ssl = getattr(target, "use_ssl", settings.MIKROTIK_USE_SSL)

        if str(protocol).upper() == "NATIVE":
            return RouterOSNativeClient(host=host, port=port, username=username, password=password, use_ssl=use_ssl)
        else:
            return RouterOSRestClient(host=host, port=port, username=username, password=password, use_ssl=use_ssl)

    async def create_user(
        self,
        router: Any = None,
        username: str = "",
        password: str = "",
        profile: str = "",
        uptime_limit: Optional[str] = None,
        bytes_limit: Optional[int] = None,
        mac_address: Optional[str] = None,
        comment: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        client = self._create_client(router, router_id)
        try:
            await client.create_hotspot_user(
                name=username,
                password=password,
                profile=profile,
                limit_uptime=uptime_limit,
                limit_bytes_total=bytes_limit,
                mac_address=mac_address,
                comment=comment
            )
            return True
        finally:
            await client.close()

    async def activate_user(
        self,
        router: Any = None,
        mac_address: str = "",
        profile: str = "",
        username: Optional[str] = None,
        ip_address: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        client = self._create_client(router, router_id)
        try:
            await client.ensure_hotspot_profile(name=profile)
            user_name = username or mac_address
            await client.create_hotspot_user(
                name=user_name,
                password=user_name,
                profile=profile,
                mac_address=mac_address
            )
            return True
        finally:
            await client.close()

    async def deactivate_user(
        self,
        router: Any = None,
        mac_address: Optional[str] = None,
        username: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        client = self._create_client(router, router_id)
        try:
            target_name = username or mac_address
            if target_name:
                user = await client.get_hotspot_user_by_name(target_name)
                if user:
                    u_id = user.get(".id") or user.get("id")
                    if u_id:
                        await client.remove_hotspot_user(u_id)
            await self.disconnect_user(router=router, router_id=router_id, mac_address=mac_address, username=username)
            return True
        finally:
            await client.close()

    async def disconnect_user(
        self,
        router: Any = None,
        mac_address: Optional[str] = None,
        username: Optional[str] = None,
        router_id: Any = None
    ) -> bool:
        client = self._create_client(router, router_id)
        try:
            active_sessions = await client.get_active_sessions()
            for sess in active_sessions:
                s_mac = sess.get("mac-address") or sess.get("mac")
                s_user = sess.get("user")
                if (mac_address and s_mac == mac_address) or (username and s_user == username):
                    sess_id = sess.get(".id") or sess.get("id")
                    if sess_id:
                        await client.remove_active_session(sess_id)
            return True
        finally:
            await client.close()

    async def get_active_users(self, router: Any = None, router_id: Any = None) -> List[Dict[str, Any]]:
        client = self._create_client(router, router_id)
        try:
            sessions = await client.get_active_sessions()
            normalized = []
            for s in sessions:
                normalized.append({
                    "id": s.get(".id") or s.get("id"),
                    "username": s.get("user"),
                    "mac_address": s.get("mac-address") or s.get("mac"),
                    "ip_address": s.get("address"),
                    "uptime": s.get("uptime"),
                    "bytes_in": int(s.get("bytes-in", 0)),
                    "bytes_out": int(s.get("bytes-out", 0)),
                    "status": "ACTIVE"
                })
            return normalized
        finally:
            await client.close()

    async def get_router_health(self, router: Any = None, router_id: Any = None) -> Dict[str, Any]:
        client = self._create_client(router, router_id)
        try:
            res = await client.get_system_resource()
            active_sessions = await client.get_active_sessions()
            return {
                "status": "ONLINE",
                "ros_version": res.get("version"),
                "cpu_load": int(res.get("cpu-load", 0)),
                "memory_usage": int(100 - (int(res.get("free-memory", 0)) / max(int(res.get("total-memory", 1)), 1) * 100)),
                "uptime": res.get("uptime"),
                "active_hotspot_users": len(active_sessions)
            }
        except Exception as e:
            logger.warning(f"[MIKROTIK SERVICE] Failed to fetch health: {str(e)}")
            return {
                "status": "OFFLINE",
                "error": str(e)
            }
        finally:
            await client.close()

    async def test_connection(self, router: Any = None, router_id: Any = None) -> Dict[str, Any]:
        client = self._create_client(router, router_id)
        try:
            res = await client.get_system_identity()
            return {
                "success": True,
                "message": f"Connected to MikroTik RouterOS identity '{res.get('name')}'",
                "identity": res.get("name")
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
        finally:
            await client.close()

    async def ensure_profile(
        self,
        router: Any = None,
        profile_name: str = "",
        rate_limit: Optional[str] = None,
        shared_users: int = 1,
        router_id: Any = None
    ) -> Dict[str, Any]:
        client = self._create_client(router, router_id)
        try:
            return await client.ensure_hotspot_profile(name=profile_name, rate_limit=rate_limit, shared_users=shared_users)
        finally:
            await client.close()


def get_router_service() -> RouterService:
    """Factory function returning active RouterService instance based on application settings."""
    provider = settings.ROUTER_PROVIDER.lower()
    if provider == "mikrotik":
        return MikroTikRouterService()
    return MockRouterService()

# Global router_service proxy
router_service: RouterService = get_router_service()
