import uuid
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field

class RouterBase(BaseModel):
    name: str
    router_identifier: str
    location: Optional[str] = None
    host: Optional[str] = None
    port: int = 8728
    management_ip: Optional[str] = None
    management_port: int = 8728
    api_protocol: str = Field("REST", description="REST or NATIVE")
    api_username: Optional[str] = None
    wireguard_ip: Optional[str] = None
    status: str = "OFFLINE"
    is_active: bool = True

class RouterCreate(RouterBase):
    api_password: Optional[str] = None
    api_secret: Optional[str] = None

class RouterUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    host: Optional[str] = None
    port: Optional[int] = None
    management_ip: Optional[str] = None
    management_port: Optional[int] = None
    api_protocol: Optional[str] = None
    api_username: Optional[str] = None
    api_password: Optional[str] = None
    wireguard_ip: Optional[str] = None
    api_secret: Optional[str] = None
    is_active: Optional[bool] = None

class RouterResponse(RouterBase):
    id: uuid.UUID
    last_seen: Optional[datetime] = None
    ros_version: Optional[str] = None
    cpu_load: Optional[int] = None
    memory_usage: Optional[int] = None
    uptime: Optional[str] = None
    total_hotspot_users: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class RouterHealthResponse(BaseModel):
    router_id: str
    name: str
    router_identifier: str
    status: str
    last_seen: Optional[str] = None
    ros_version: Optional[str] = None
    cpu_load: Optional[int] = None
    memory_usage: Optional[int] = None
    uptime: Optional[str] = None
    active_hotspot_users: int = 0

class RouterHeartbeatRequest(BaseModel):
    router_identifier: str
    api_secret: str
    ros_version: Optional[str] = None
    cpu_load: Optional[int] = None
    memory_usage: Optional[int] = None
    uptime: Optional[str] = None
    active_hotspot_users: Optional[int] = None

class RouterSessionResponse(BaseModel):
    id: Optional[str] = None
    username: Optional[str] = None
    mac_address: Optional[str] = None
    ip_address: Optional[str] = None
    uptime: Optional[str] = None
    bytes_in: int = 0
    bytes_out: int = 0
    status: str = "ACTIVE"
