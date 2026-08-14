import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class UserSessionResponse(BaseModel):
    id: uuid.UUID
    customer_id: Optional[uuid.UUID] = None
    device_id: Optional[uuid.UUID] = None
    router_id: Optional[uuid.UUID] = None
    subscription_id: Optional[uuid.UUID] = None
    ip_address: Optional[str] = None
    mac_address: str
    username: Optional[str] = None
    login_at: datetime
    logout_at: Optional[datetime] = None
    bytes_uploaded: int
    bytes_downloaded: int
    status: str

    model_config = ConfigDict(from_attributes=True)
