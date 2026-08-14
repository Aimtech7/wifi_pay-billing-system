import httpx
from typing import Dict, Any, List, Optional
from app.core.logging import logger
from app.services.routeros.base import RouterOSClient, RouterOSException

class RouterOSRestClient(RouterOSClient):
    """RouterOS v7 REST API Client implementation using HTTP Basic Authentication."""

    def __init__(self, host: str, port: int = 443, username: str = "admin", password: str = "", use_ssl: bool = False, timeout: int = 10):
        super().__init__(host, port, username, password, use_ssl, timeout)
        protocol = "https" if use_ssl else "http"
        self.base_url = f"{protocol}://{self.host}:{self.port}/rest"
        self._client: Optional[httpx.AsyncClient] = None

    async def connect(self) -> bool:
        """Initializes httpx client and verifies basic authentication with system identity."""
        try:
            if not self._client:
                self._client = httpx.AsyncClient(
                    auth=(self.username, self.password),
                    verify=False,  # Self-signed certs supported for router management
                    timeout=httpx.Timeout(self.timeout)
                )
            res = await self.get_system_identity()
            logger.info(f"[ROUTEROS REST] Connected to router '{res.get('name', self.host)}' at {self.host}")
            return True
        except Exception as e:
            logger.error(f"[ROUTEROS REST] Connection failed to {self.host}:{self.port}: {str(e)}")
            raise RouterOSException(f"Failed to connect to RouterOS REST API: {str(e)}", code="CONNECTION_FAILED") from e

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _request(self, method: str, endpoint: str, json_data: Optional[Dict[str, Any]] = None, params: Optional[Dict[str, Any]] = None) -> Any:
        if not self._client:
            await self.connect()
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            response = await self._client.request(method, url, json=json_data, params=params)
            if response.status_code in (200, 201):
                return response.json()
            elif response.status_code == 204:
                return {}
            elif response.status_code in (401, 403):
                raise RouterOSException("RouterOS Authentication failed (invalid username/password)", code="AUTH_FAILED")
            elif response.status_code == 404:
                return None
            else:
                error_msg = response.text or f"HTTP {response.status_code}"
                raise RouterOSException(f"RouterOS REST API error ({response.status_code}): {error_msg}", code="API_ERROR", details={"status_code": response.status_code})
        except httpx.TimeoutException as e:
            raise RouterOSException(f"RouterOS REST API request timed out ({self.timeout}s)", code="TIMEOUT") from e
        except httpx.RequestError as e:
            raise RouterOSException(f"RouterOS REST network error: {str(e)}", code="NETWORK_ERROR") from e

    async def get_system_resource(self) -> Dict[str, Any]:
        res = await self._request("GET", "system/resource")
        if isinstance(res, list) and len(res) > 0:
            return res[0]
        return res if isinstance(res, dict) else {}

    async def get_system_identity(self) -> Dict[str, Any]:
        res = await self._request("GET", "system/identity")
        if isinstance(res, list) and len(res) > 0:
            return res[0]
        return res if isinstance(res, dict) else {"name": "RouterOS"}

    async def get_hotspot_users(self) -> List[Dict[str, Any]]:
        res = await self._request("GET", "ip/hotspot/user")
        return res if isinstance(res, list) else []

    async def get_hotspot_user_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        users = await self.get_hotspot_users()
        for u in users:
            if u.get("name") == name:
                return u
        return None

    async def create_hotspot_user(
        self,
        name: str,
        password: str,
        profile: str,
        limit_uptime: Optional[str] = None,
        limit_bytes_total: Optional[int] = None,
        mac_address: Optional[str] = None,
        comment: Optional[str] = None
    ) -> Dict[str, Any]:
        # Idempotency check: if user already exists, update instead of erroring out
        existing = await self.get_hotspot_user_by_name(name)
        payload: Dict[str, Any] = {
            "name": name,
            "password": password,
            "profile": profile
        }
        if limit_uptime:
            payload["limit-uptime"] = limit_uptime
        if limit_bytes_total is not None and limit_bytes_total > 0:
            payload["limit-bytes-total"] = str(limit_bytes_total)
        if mac_address:
            payload["mac-address"] = mac_address
        if comment:
            payload["comment"] = comment

        if existing:
            user_id = existing.get(".id") or existing.get("id")
            logger.info(f"[ROUTEROS REST] HotSpot user '{name}' exists (.id={user_id}). Updating record.")
            return await self.update_hotspot_user(user_id, payload)

        res = await self._request("PUT", "ip/hotspot/user", json_data=payload)
        logger.info(f"[ROUTEROS REST] Created HotSpot user '{name}' with profile '{profile}'")
        return res if isinstance(res, dict) else {"name": name, "profile": profile}

    async def update_hotspot_user(self, user_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        res = await self._request("PATCH", f"ip/hotspot/user/{user_id.lstrip('*')}", json_data=updates)
        return res if isinstance(res, dict) else updates

    async def remove_hotspot_user(self, user_id: str) -> bool:
        await self._request("DELETE", f"ip/hotspot/user/{user_id.lstrip('*')}")
        logger.info(f"[ROUTEROS REST] Removed HotSpot user (.id={user_id})")
        return True

    async def get_hotspot_profiles(self) -> List[Dict[str, Any]]:
        res = await self._request("GET", "ip/hotspot/user/profile")
        return res if isinstance(res, list) else []

    async def ensure_hotspot_profile(
        self,
        name: str,
        rate_limit: Optional[str] = None,
        shared_users: int = 1
    ) -> Dict[str, Any]:
        profiles = await self.get_hotspot_profiles()
        existing = next((p for p in profiles if p.get("name") == name), None)

        payload: Dict[str, Any] = {
            "name": name,
            "shared-users": str(shared_users)
        }
        if rate_limit:
            payload["rate-limit"] = rate_limit

        if existing:
            p_id = existing.get(".id") or existing.get("id")
            await self._request("PATCH", f"ip/hotspot/user/profile/{p_id.lstrip('*')}", json_data=payload)
            logger.info(f"[ROUTEROS REST] Updated HotSpot profile '{name}' (rate-limit: {rate_limit})")
            return {**existing, **payload}

        res = await self._request("PUT", "ip/hotspot/user/profile", json_data=payload)
        logger.info(f"[ROUTEROS REST] Created HotSpot profile '{name}' (rate-limit: {rate_limit})")
        return res if isinstance(res, dict) else payload

    async def get_active_sessions(self) -> List[Dict[str, Any]]:
        res = await self._request("GET", "ip/hotspot/active")
        return res if isinstance(res, list) else []

    async def remove_active_session(self, session_id: str) -> bool:
        await self._request("DELETE", f"ip/hotspot/active/{session_id.lstrip('*')}")
        logger.info(f"[ROUTEROS REST] Disconnected active session (.id={session_id})")
        return True
