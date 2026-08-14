import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class SubscriptionResponse(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    package_id: uuid.UUID
    payment_id: Optional[uuid.UUID] = None
    device_id: Optional[uuid.UUID] = None
    router_id: Optional[uuid.UUID] = None
    status: str
    provisioning_status: str
    started_at: datetime
    expires_at: datetime
    data_limit: int
    data_used: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
