import abc
from typing import Dict, Any, List, Optional

class RouterOSException(Exception):
    """Base exception for RouterOS API interaction failures."""
    def __init__(self, message: str, code: str = "ROUTEROS_ERROR", details: Optional[Any] = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details

class RouterOSClient(abc.ABC):
    """Abstract driver interface for interacting with RouterOS hardware."""

    def __init__(self, host: str, port: int, username: str, password: str, use_ssl: bool = False, timeout: int = 10):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.use_ssl = use_ssl
        self.timeout = timeout

    @abc.abstractmethod
    async def connect(self) -> bool:
        """Establish API session with router."""
        pass

    @abc.abstractmethod
    async def close(self) -> None:
        """Close API session."""
        pass

    @abc.abstractmethod
    async def get_system_resource(self) -> Dict[str, Any]:
        """Fetch system CPU, memory, version, and uptime."""
        pass

    @abc.abstractmethod
    async def get_system_identity(self) -> Dict[str, Any]:
        """Fetch router identity name."""
        pass

    @abc.abstractmethod
    async def get_hotspot_users(self) -> List[Dict[str, Any]]:
        """Fetch configured hotspot user records."""
        pass

    @abc.abstractmethod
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
        """Create or provision a HotSpot User record."""
        pass

    @abc.abstractmethod
    async def update_hotspot_user(self, user_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update existing HotSpot User record."""
        pass

    @abc.abstractmethod
    async def remove_hotspot_user(self, user_id: str) -> bool:
        """Remove HotSpot User record."""
        pass

    @abc.abstractmethod
    async def get_hotspot_user_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Lookup HotSpot User record by username."""
        pass

    @abc.abstractmethod
    async def get_hotspot_profiles(self) -> List[Dict[str, Any]]:
        """Fetch HotSpot User Profiles."""
        pass

    @abc.abstractmethod
    async def ensure_hotspot_profile(
        self,
        name: str,
        rate_limit: Optional[str] = None,
        shared_users: int = 1
    ) -> Dict[str, Any]:
        """Create or update HotSpot User Profile (e.g. rate-limit='10M/10M')."""
        pass

    @abc.abstractmethod
    async def get_active_sessions(self) -> List[Dict[str, Any]]:
        """Fetch active connected HotSpot sessions."""
        pass

    @abc.abstractmethod
    async def remove_active_session(self, session_id: str) -> bool:
        """Disconnect active connected session."""
        pass
