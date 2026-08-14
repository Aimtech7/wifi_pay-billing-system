import asyncio
import json
from typing import Dict, Any, List, Optional

class SimulatedRouterOS:
    """In-memory RouterOS state simulator for REST & Native API client unit testing."""

    def __init__(self, name: str = "Simulated-hAP-lite"):
        self.name = name
        self.version = "7.15.2"
        self.cpu_load = 5
        self.free_memory = 33554432
        self.total_memory = 67108864
        self.uptime = "5d 08:12:00"

        # Collections
        self.users: Dict[str, Dict[str, Any]] = {}
        self.profiles: Dict[str, Dict[str, Any]] = {
            "default": {".id": "*0", "name": "default", "shared-users": "1"}
        }
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
        self._user_counter = 1
        self._profile_counter = 1
        self._session_counter = 1

        self.should_fail_auth = False
        self.should_timeout = False

    def reset(self):
        self.users.clear()
        self.active_sessions.clear()
        self.profiles = {"default": {".id": "*0", "name": "default", "shared-users": "1"}}
        self.should_fail_auth = False
        self.should_timeout = False

    def get_identity(self) -> Dict[str, Any]:
        return {"name": self.name}

    def get_resource(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "cpu-load": self.cpu_load,
            "free-memory": self.free_memory,
            "total-memory": self.total_memory,
            "uptime": self.uptime,
            "board-name": "hAP lite"
        }

    def add_user(self, name: str, password: str, profile: str, limit_uptime: str = None, limit_bytes_total: int = None, mac_address: str = None, comment: str = None) -> Dict[str, Any]:
        user_id = f"*{self._user_counter}"
        self._user_counter += 1
        record = {
            ".id": user_id,
            "name": name,
            "password": password,
            "profile": profile,
            "limit-uptime": limit_uptime or "",
            "limit-bytes-total": str(limit_bytes_total) if limit_bytes_total else "0",
            "mac-address": mac_address or "",
            "comment": comment or ""
        }
        self.users[name] = record
        return record

    def update_user(self, user_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        for k, v in self.users.items():
            if v.get(".id") == user_id:
                v.update(updates)
                return v
        return updates

    def remove_user(self, user_id: str) -> bool:
        to_delete = [k for k, v in self.users.items() if v.get(".id") == user_id]
        for k in to_delete:
            del self.users[k]
        return True

    def add_profile(self, name: str, rate_limit: str = None, shared_users: int = 1) -> Dict[str, Any]:
        p_id = f"*{self._profile_counter}"
        self._profile_counter += 1
        record = {
            ".id": p_id,
            "name": name,
            "rate-limit": rate_limit or "",
            "shared-users": str(shared_users)
        }
        self.profiles[name] = record
        return record

    def add_active_session(self, user: str, mac_address: str, ip_address: str = "192.168.88.100") -> Dict[str, Any]:
        s_id = f"*{self._session_counter}"
        self._session_counter += 1
        record = {
            ".id": s_id,
            "user": user,
            "mac-address": mac_address,
            "address": ip_address,
            "uptime": "00:15:30",
            "bytes-in": "1048576",
            "bytes-out": "5242880"
        }
        self.active_sessions[s_id] = record
        return record

    def remove_active_session(self, session_id: str) -> bool:
        self.active_sessions.pop(session_id, None)
        return True
